from __future__ import annotations

from math import isclose
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (
    AAVE_ADDRESSES_PROVIDER,
    AAVE_ADDRESSES_PROVIDER_ABI,
    AAVE_DATA_PROVIDER,
    AAVE_DATA_PROVIDER_ABI,
    AAVE_ORACLE_ABI,
    AAVE_POOL,
    AAVE_POOL_ABI,
    KELP_ETH_ADAPTER,
    LENDING_DIR,
    RSETH_TOKEN,
    SCENARIO_NAMES,
    ensure_artifact_dirs,
    get_web3,
    write_csv,
    write_json,
)
from common.case import ETHEREUM


SNAPSHOT_BLOCK = 24_908_370
AAVE_ATTACKER_WALLETS = [
    "0x1F4C1c2e610f089D6914c4448E6F21Cb0db3adeF",
    "0x8d11AeAC74267DD5C56D371bf4AE1AFA174C2d49",
]
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"

SCENARIO_RECOVERY = {
    "native_mainnet_full": 1.00,
    "bridge_claim_full": 1.00,
    "bridge_claim_50pct": 0.50,
    "bridge_claim_zero": 0.00,
    "partial_recap": 0.75,
}

ERC20_BALANCE_ABI = [
    {
        "name": "balanceOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"type": "address"}],
        "outputs": [{"type": "uint256"}],
    }
]


def main() -> None:
    ensure_artifact_dirs()
    w3 = get_web3(ETHEREUM)

    pool = w3.eth.contract(address=w3.to_checksum_address(AAVE_POOL), abi=AAVE_POOL_ABI)
    data_provider = w3.eth.contract(
        address=w3.to_checksum_address(AAVE_DATA_PROVIDER),
        abi=AAVE_DATA_PROVIDER_ABI,
    )
    addresses_provider = w3.eth.contract(
        address=w3.to_checksum_address(AAVE_ADDRESSES_PROVIDER),
        abi=AAVE_ADDRESSES_PROVIDER_ABI,
    )
    oracle_address = addresses_provider.functions.getPriceOracle().call(block_identifier=SNAPSHOT_BLOCK)
    oracle = w3.eth.contract(address=oracle_address, abi=AAVE_ORACLE_ABI)

    rs_a_token, _, _ = data_provider.functions.getReserveTokensAddresses(
        w3.to_checksum_address(RSETH_TOKEN)
    ).call(block_identifier=SNAPSHOT_BLOCK)
    _, _, weth_variable_debt = data_provider.functions.getReserveTokensAddresses(
        w3.to_checksum_address(WETH)
    ).call(block_identifier=SNAPSHOT_BLOCK)
    rs_config = data_provider.functions.getReserveConfigurationData(
        w3.to_checksum_address(RSETH_TOKEN)
    ).call(block_identifier=SNAPSHOT_BLOCK)

    rs_a_token_contract = w3.eth.contract(address=rs_a_token, abi=ERC20_BALANCE_ABI)
    weth_variable_debt_contract = w3.eth.contract(address=weth_variable_debt, abi=ERC20_BALANCE_ABI)

    rs_price = oracle.functions.getAssetPrice(w3.to_checksum_address(RSETH_TOKEN)).call(
        block_identifier=SNAPSHOT_BLOCK
    )
    weth_price = oracle.functions.getAssetPrice(w3.to_checksum_address(WETH)).call(
        block_identifier=SNAPSHOT_BLOCK
    )
    liquidation_bonus_bps = int(rs_config[3])
    liquidation_bonus_multiplier = liquidation_bonus_bps / 10_000

    rows: list[dict[str, object]] = []
    wallet_snapshots: list[dict[str, object]] = []

    for wallet in AAVE_ATTACKER_WALLETS:
        account = pool.functions.getUserAccountData(wallet).call(block_identifier=SNAPSHOT_BLOCK)
        total_collateral_base, total_debt_base, _, current_liquidation_threshold, _, health_factor = account

        collateral_amount = rs_a_token_contract.functions.balanceOf(wallet).call(
            block_identifier=SNAPSHOT_BLOCK
        ) / 1e18
        debt_amount = weth_variable_debt_contract.functions.balanceOf(wallet).call(
            block_identifier=SNAPSHOT_BLOCK
        ) / 1e18
        collateral_value_usd = collateral_amount * (rs_price / 1e8)
        debt_value_usd = debt_amount * (weth_price / 1e8)
        recomputed_hf = 0.0
        if total_debt_base:
            recomputed_hf = (
                (total_collateral_base / 1e8)
                * (current_liquidation_threshold / 10_000)
                / (total_debt_base / 1e8)
            )

        wallet_snapshots.append(
            {
                "wallet": wallet,
                "snapshot_block": SNAPSHOT_BLOCK,
                "total_collateral_base_usd": total_collateral_base / 1e8,
                "total_debt_base_usd": total_debt_base / 1e8,
                "current_liquidation_threshold_bps": current_liquidation_threshold,
                "health_factor_onchain": health_factor / 1e18,
                "health_factor_recomputed": recomputed_hf,
            }
        )

        for scenario_name in SCENARIO_NAMES:
            recovery_factor = SCENARIO_RECOVERY[scenario_name]
            recoverable_collateral_value_usd = (
                collateral_value_usd * recovery_factor / liquidation_bonus_multiplier
            )
            projected_shortfall_usd = max(0.0, debt_value_usd - recoverable_collateral_value_usd)
            rows.append(
                {
                    "protocol": "Aave",
                    "market": "Aave V3 Ethereum",
                    "user_address": wallet,
                    "collateral_asset": "rsETH",
                    "collateral_amount": collateral_amount,
                    "debt_asset": "WETH",
                    "debt_amount": debt_amount,
                    "health_factor": health_factor / 1e18,
                    "recoverable_collateral_value_usd": recoverable_collateral_value_usd,
                    "projected_shortfall_usd": projected_shortfall_usd,
                    "scenario_name": scenario_name,
                    "snapshot_block": SNAPSHOT_BLOCK,
                }
            )

    scenario_totals = {}
    for scenario_name in SCENARIO_NAMES:
        scenario_totals[scenario_name] = {
            "projected_shortfall_usd": sum(
                row["projected_shortfall_usd"] for row in rows if row["scenario_name"] == scenario_name
            ),
            "recoverable_collateral_value_usd": sum(
                row["recoverable_collateral_value_usd"]
                for row in rows
                if row["scenario_name"] == scenario_name
            ),
        }

    validations = {
        "health_factor_matches_formula": all(
            isclose(
                snap["health_factor_onchain"],
                snap["health_factor_recomputed"],
                rel_tol=1e-6,
                abs_tol=1e-6,
            )
            for snap in wallet_snapshots
        ),
        "shortfall_non_negative": all(row["projected_shortfall_usd"] >= 0 for row in rows),
        "scenarios_present": sorted(set(row["scenario_name"] for row in rows)) == sorted(SCENARIO_NAMES),
        "liquidation_bonus_bps": liquidation_bonus_bps,
        "oracle_prices_usd": {
            "rsETH": rs_price / 1e8,
            "WETH": weth_price / 1e8,
        },
        "kelp_adapter_reference": KELP_ETH_ADAPTER,
    }

    write_json(
        LENDING_DIR / "scenario_exposures.json",
        {
            "rows": rows,
            "wallet_snapshots": wallet_snapshots,
            "scenario_totals": scenario_totals,
            "validations": validations,
        },
    )
    write_csv(LENDING_DIR / "scenario_exposures.csv", rows)


if __name__ == "__main__":
    main()
