"""
Analyze Aave lending positions and exposure from rsETH collateral.
Computes loss waterfall and lender impact scenarios.
"""
import json
from web3 import Web3
from typing import Dict, List
from dataclasses import dataclass, asdict

# Aave V3 Ethereum addresses
AAVE_V3_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
AAVE_V3_DATA_PROVIDER = "0x7B4EB56E7CD4b454BA8ff71E4518426369a138a3"
RSETH = "0xa1290d69c65a6fe4df752f95823fae25cb99e5a7"

# Aave Data Provider ABI (minimal)
DATA_PROVIDER_ABI = [
    {
        "name": "getReserveData",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "asset", "type": "address"}],
        "outputs": [
            {"name": "unbacked", "type": "uint256"},
            {"name": "accruedToTreasuryScaled", "type": "uint256"},
            {"name": "totalAToken", "type": "uint256"},
            {"name": "totalStableDebt", "type": "uint256"},
            {"name": "totalVariableDebt", "type": "uint256"},
            {"name": "liquidityRate", "type": "uint256"},
            {"name": "variableBorrowRate", "type": "uint256"},
            {"name": "stableBorrowRate", "type": "uint256"},
            {"name": "averageStableBorrowRate", "type": "uint256"},
            {"name": "liquidityIndex", "type": "uint256"},
            {"name": "variableBorrowIndex", "type": "uint256"},
            {"name": "lastUpdateTimestamp", "type": "uint40"}
        ]
    },
    {
        "name": "getReserveConfigurationData",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "asset", "type": "address"}],
        "outputs": [
            {"name": "decimals", "type": "uint256"},
            {"name": "ltv", "type": "uint256"},
            {"name": "liquidationThreshold", "type": "uint256"},
            {"name": "liquidationBonus", "type": "uint256"},
            {"name": "reserveFactor", "type": "uint256"},
            {"name": "usageAsCollateralEnabled", "type": "bool"},
            {"name": "borrowingEnabled", "type": "bool"},
            {"name": "stableBorrowRateEnabled", "type": "bool"},
            {"name": "isActive", "type": "bool"},
            {"name": "isFrozen", "type": "bool"}
        ]
    },
    {
        "name": "getReserveTokensAddresses",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "asset", "type": "address"}],
        "outputs": [
            {"name": "aTokenAddress", "type": "address"},
            {"name": "stableDebtTokenAddress", "type": "address"},
            {"name": "variableDebtTokenAddress", "type": "address"}
        ]
    }
]

ERC20_ABI = [
    {"name": "totalSupply", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "uint256"}]},
    {"name": "balanceOf", "type": "function", "stateMutability": "view",
     "inputs": [{"name": "account", "type": "address"}],
     "outputs": [{"name": "", "type": "uint256"}]}
]


@dataclass
class ReserveSnapshot:
    asset: str
    asset_symbol: str
    total_supplied: float
    total_borrowed: float
    utilization: float
    ltv: float
    liquidation_threshold: float
    liquidation_bonus: float
    atoken_address: str
    is_frozen: bool
    timestamp: int


@dataclass
class LossScenario:
    name: str
    rseth_price_drop_pct: float
    collateral_value_before: float
    collateral_value_after: float
    liquidation_triggered: bool
    bad_debt_amount: float
    lender_loss_pct: float
    notes: str


def get_reserve_snapshot(w3: Web3, asset: str, symbol: str) -> ReserveSnapshot:
    """Get current state of an Aave reserve."""

    data_provider = w3.eth.contract(
        address=AAVE_V3_DATA_PROVIDER,
        abi=DATA_PROVIDER_ABI
    )

    # Get reserve data
    reserve_data = data_provider.functions.getReserveData(asset).call()
    total_atoken = reserve_data[2]
    total_stable_debt = reserve_data[3]
    total_variable_debt = reserve_data[4]

    total_supplied = total_atoken / 1e18
    total_borrowed = (total_stable_debt + total_variable_debt) / 1e18
    utilization = total_borrowed / total_supplied if total_supplied > 0 else 0

    # Get config
    config = data_provider.functions.getReserveConfigurationData(asset).call()
    ltv = config[1] / 100  # basis points to percent
    liq_threshold = config[2] / 100
    liq_bonus = config[3] / 100
    is_frozen = config[9]

    # Get token addresses
    tokens = data_provider.functions.getReserveTokensAddresses(asset).call()
    atoken_addr = tokens[0]

    return ReserveSnapshot(
        asset=asset,
        asset_symbol=symbol,
        total_supplied=total_supplied,
        total_borrowed=total_borrowed,
        utilization=utilization,
        ltv=ltv,
        liquidation_threshold=liq_threshold,
        liquidation_bonus=liq_bonus,
        atoken_address=atoken_addr,
        is_frozen=is_frozen,
        timestamp=w3.eth.get_block("latest")["timestamp"]
    )


def compute_loss_scenarios(
    rseth_supplied: float,
    rseth_price_eth: float,
    borrowed_value_eth: float,
    liq_threshold: float,
    liq_bonus: float
) -> List[LossScenario]:
    """Compute loss scenarios for different price drops."""

    scenarios = []
    collateral_value = rseth_supplied * rseth_price_eth

    for drop_pct in [10, 20, 30, 50, 75, 100]:
        new_price = rseth_price_eth * (1 - drop_pct / 100)
        new_collateral = rseth_supplied * new_price

        # Check if liquidation triggered
        health_factor = (new_collateral * liq_threshold / 100) / borrowed_value_eth if borrowed_value_eth > 0 else float('inf')
        liq_triggered = health_factor < 1

        # Compute bad debt
        if liq_triggered:
            # After liquidation, remaining debt that can't be covered
            liquidation_value = new_collateral * (1 - liq_bonus / 100)
            bad_debt = max(0, borrowed_value_eth - liquidation_value)
        else:
            bad_debt = 0

        # Lender loss as % of supplied
        lender_loss_pct = (bad_debt / collateral_value * 100) if collateral_value > 0 else 0

        scenarios.append(LossScenario(
            name=f"{drop_pct}% price drop",
            rseth_price_drop_pct=drop_pct,
            collateral_value_before=collateral_value,
            collateral_value_after=new_collateral,
            liquidation_triggered=liq_triggered,
            bad_debt_amount=bad_debt,
            lender_loss_pct=lender_loss_pct,
            notes=f"Health factor: {health_factor:.2f}" if health_factor != float('inf') else "No borrows"
        ))

    return scenarios


def analyze_attacker_position(
    w3: Web3,
    attacker: str,
    rseth_atoken: str,
    exploit_amount: float
) -> dict:
    """Analyze the attacker's Aave position."""

    atoken = w3.eth.contract(address=rseth_atoken, abi=ERC20_ABI)

    try:
        balance = atoken.functions.balanceOf(attacker).call()
        balance_human = balance / 1e18
    except:
        balance_human = 0

    return {
        "attacker": attacker,
        "rseth_atoken_balance": balance_human,
        "exploit_amount": exploit_amount,
        "deposited_to_aave": balance_human > 0,
        "deposit_ratio": balance_human / exploit_amount if exploit_amount > 0 else 0
    }


def main():
    import os

    print("=== Aave Lending Exposure Analysis ===\n")

    # Connect
    rpc_url = os.environ.get("ETH_RPC_URL", "https://eth.llamarpc.com")
    w3 = Web3(Web3.HTTPProvider(rpc_url))

    if not w3.is_connected():
        print("Failed to connect to Ethereum RPC")
        return

    print(f"Connected to Ethereum (block {w3.eth.block_number})\n")

    # Get rsETH reserve snapshot
    print("Fetching rsETH reserve data...")
    try:
        snapshot = get_reserve_snapshot(w3, RSETH, "rsETH")
        print(f"  Total supplied: {snapshot.total_supplied:,.2f} rsETH")
        print(f"  Total borrowed: {snapshot.total_borrowed:,.2f}")
        print(f"  Utilization: {snapshot.utilization * 100:.1f}%")
        print(f"  LTV: {snapshot.ltv}%")
        print(f"  Liquidation threshold: {snapshot.liquidation_threshold}%")
        print(f"  Is frozen: {snapshot.is_frozen}")
    except Exception as e:
        print(f"Error fetching reserve data: {e}")
        snapshot = None

    # Load exploit data for attacker analysis
    exploit_file = "artifacts/packet/exploit_tx_decoded.json"
    attacker = "0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b"
    exploit_amount = 0

    if os.path.exists(exploit_file):
        with open(exploit_file) as f:
            exploit_data = json.load(f)
        if "payload" in exploit_data:
            exploit_amount = exploit_data["payload"].get("amount_human", 0)

    # Analyze attacker position
    if snapshot:
        print(f"\nAnalyzing attacker position...")
        attacker_pos = analyze_attacker_position(
            w3, attacker, snapshot.atoken_address, exploit_amount
        )
        print(f"  Attacker aToken balance: {attacker_pos['rseth_atoken_balance']:,.2f}")
        print(f"  Deposited to Aave: {attacker_pos['deposited_to_aave']}")

    # Compute loss scenarios
    if snapshot:
        print(f"\n=== Loss Scenarios ===")
        # Assume rsETH ~= 1 ETH for simplicity
        rseth_price = 1.0
        # Assume attacker borrowed against their position
        assumed_borrow = exploit_amount * snapshot.ltv / 100 * 0.8  # 80% of max

        scenarios = compute_loss_scenarios(
            rseth_supplied=exploit_amount,
            rseth_price_eth=rseth_price,
            borrowed_value_eth=assumed_borrow,
            liq_threshold=snapshot.liquidation_threshold,
            liq_bonus=snapshot.liquidation_bonus
        )

        for s in scenarios:
            status = "🔴 LIQUIDATION" if s.liquidation_triggered else "🟢 Safe"
            print(f"\n{s.name}: {status}")
            print(f"  Collateral: {s.collateral_value_before:,.2f} -> {s.collateral_value_after:,.2f} ETH")
            if s.bad_debt_amount > 0:
                print(f"  Bad debt: {s.bad_debt_amount:,.2f} ETH")
                print(f"  Lender loss: {s.lender_loss_pct:.1f}%")

    # Save results
    os.makedirs("artifacts/lending", exist_ok=True)

    results = {
        "timestamp": w3.eth.get_block("latest")["timestamp"] if w3.is_connected() else 0,
        "reserve_snapshot": asdict(snapshot) if snapshot else None,
        "attacker_position": attacker_pos if snapshot else None,
        "loss_scenarios": [asdict(s) for s in scenarios] if snapshot else []
    }

    with open("artifacts/lending/aave_exposure.json", "w") as f:
        json.dump(results, f, indent=2, default=str)

    print(f"\nSaved to artifacts/lending/aave_exposure.json")


if __name__ == "__main__":
    main()
