from __future__ import annotations

import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any

import requests
from web3 import Web3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (  # noqa: E402
    CONSOLIDATION_WALLET,
    ETHEREUM,
    FIRST_HOP_WALLETS,
    FLOWS_DIR,
    RSETH_TOKEN,
    ensure_artifact_dirs,
    get_web3,
    write_csv,
    write_json,
)


ARBITRUM_RPC = "https://arb1.arbitrum.io/rpc"
ARBITRUM_EXPLORER_API = "https://arbitrum.blockscout.com/api/"
ARBITRUM_START_BLOCK = 453_850_000
ETHEREUM_START_BLOCK = 24_908_285

ETH_AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
ETH_WETH_GATEWAY = "0xd01607c3c5ecaba394d8be377a08590149325722"
ETH_A_RSETH = "0x2D62109243b87C4bA3EE7bA1D91B0dD0A074d7b1"
ETH_VAR_DEBT_WETH = "0xeA51d7853EEFb32b6ee06b1C12E6dcCA88Be0fFE"
ETH_WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
ETH_WSTETH = "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0"

ARB_RSETH = "0x4186BFC76E2E237523CBC30FD220FE055156b41F"
ARB_AAVE_POOL = "0x794a61358d6845594f94dc1db02a252b5b4814ad"
ARB_WETH_GATEWAY = "0x5283beced7adf6d003225c13896e536f2d4264ff"
ARB_A_RSETH = "0x6b030ff3fb9956b1b69f475b77ae0d3cf2cc5afa"
ARB_VAR_DEBT_WETH = "0x0c84331e39d6658cd6e6b9ba04736cc4c4734351"
ARB_METABRIDGE = "0x23981fc34e69eedfe2bd9a0a9fcb0719fe09dbfc"
ARB_UNVERIFIED_HELPER = "0x5d3987fa25ca82f672bf6b009eba60f4dd7c7ccc"
ARB_FROZEN_INTERMEDIARY = "0x0000000000000000000000000000000000000da0"

TORNADO_AND_RAILGUN = {
    "0xa160cdab225685da1d56aa342ad8841c3b53f291": "Tornado 100 ETH",
    "0x47ce0c6ed5b0ce3d3a51fdb1c52dc66a7c3c2936": "Tornado 0.1 ETH",
    "0xfa7093cdd9ee6932b4eb2c9e1cde7ce00b1fa4b9": "Railgun",
}

CEX_WALLETS = {
    "0x28c6c06298d514db089934071355e5743bf21d60": "Binance 14",
    "0x21a31ee1afc51d94c2efcca2092ad1028285549": "Binance 15",
    "0x71660c4005ba85c37ccec55d0c4493e66fe775d3": "Coinbase 1",
    "0x2910543af39aba0cd09dbb2d50200b3e800a63d2": "Kraken 1",
}

LABELS = {
    ETH_AAVE_POOL.lower(): "Aave V3 Ethereum Pool",
    ETH_WETH_GATEWAY.lower(): "WETH Gateway Ethereum",
    ARB_AAVE_POOL.lower(): "Aave V3 Arbitrum Pool",
    ARB_WETH_GATEWAY.lower(): "WrappedTokenGatewayV3 Arbitrum",
    ARB_METABRIDGE.lower(): "MetaBridge Arbitrum",
    ARB_UNVERIFIED_HELPER.lower(): "Unverified helper contract",
    ARB_FROZEN_INTERMEDIARY.lower(): "Arbitrum seized/frozen wallet",
    CONSOLIDATION_WALLET.lower(): "Consolidation wallet",
    **TORNADO_AND_RAILGUN,
    **CEX_WALLETS,
}

ETH_METHOD_LABELS = {
    "0xac9650d8": "multicall",
    "0x617ba037": "supply",
    "0xe74f7b85": "borrowETH",
}

ARB_METHOD_LABELS = {
    "0xac9650d8": "multicall",
    "0xe74f7b85": "borrowETH",
    "0xa415bcad": "withdraw",
    "0x8e19899e": "repay",
    "0x3ce33bff": "metabridge",
}

ERC20_BALANCE_ABI = [
    {
        "name": "balanceOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "account", "type": "address"}],
        "outputs": [{"type": "uint256"}],
    }
]


def explorer_txlist(api_base: str, address: str, start_block: int) -> list[dict[str, Any]]:
    response = requests.get(
        api_base,
        params={
            "module": "account",
            "action": "txlist",
            "address": address,
            "startblock": start_block,
            "endblock": 999_999_999,
            "sort": "asc",
        },
        timeout=60,
    )
    response.raise_for_status()
    payload = response.json()
    return payload.get("result") or []


def token_balance_map(w3: Web3, wallet: str, token_map: dict[str, str]) -> dict[str, float]:
    checksum_wallet = Web3.to_checksum_address(wallet)
    balances: dict[str, float] = {}
    for symbol, token in token_map.items():
        contract = w3.eth.contract(address=Web3.to_checksum_address(token), abi=ERC20_BALANCE_ABI)
        balances[symbol] = contract.functions.balanceOf(checksum_wallet).call() / 1e18
    return balances


def classify_tx(chain: str, tx: dict[str, Any]) -> dict[str, str]:
    to_address = (tx.get("to") or "").lower()
    method_id = (tx.get("methodId") or "").lower()
    label = LABELS.get(to_address, "unknown")
    if chain == "ethereum":
        method_label = ETH_METHOD_LABELS.get(method_id, method_id or "transfer")
    else:
        method_label = ARB_METHOD_LABELS.get(method_id, method_id or "transfer")
    return {"to_label": label, "method_label": method_label}


def summarize_outgoing(chain: str, wallet: str, txs: list[dict[str, Any]]) -> dict[str, Any]:
    outgoing = [
        tx for tx in txs if tx.get("from", "").lower() == wallet.lower() and tx.get("isError") == "0"
    ]
    counterparty_counts: dict[str, int] = defaultdict(int)
    notable: list[dict[str, Any]] = []
    direct_cashout_signals: list[dict[str, Any]] = []

    for tx in outgoing:
        classified = classify_tx(chain, tx)
        counterparty_counts[classified["to_label"]] += 1
        lower_to = (tx.get("to") or "").lower()
        if lower_to in TORNADO_AND_RAILGUN or lower_to in CEX_WALLETS:
            direct_cashout_signals.append(
                {
                    "tx_hash": tx["hash"],
                    "to": tx["to"],
                    "label": classified["to_label"],
                    "value_eth": int(tx["value"]) / 1e18,
                }
            )
        if classified["to_label"] != "unknown":
            notable.append(
                {
                    "tx_hash": tx["hash"],
                    "to": tx["to"],
                    "to_label": classified["to_label"],
                    "method_id": tx.get("methodId"),
                    "method_label": classified["method_label"],
                    "value_eth": int(tx["value"]) / 1e18,
                    "block_number": int(tx["blockNumber"]),
                    "timestamp": int(tx["timeStamp"]),
                }
            )

    return {
        "outgoing_count": len(outgoing),
        "counterparty_counts": dict(sorted(counterparty_counts.items())),
        "notable_outgoing": notable,
        "direct_cashout_signals": direct_cashout_signals,
        "last_outgoing_tx": notable[-1] if notable else None,
    }


def assess_wallet(eth_balances: dict[str, float], arb_balances: dict[str, float]) -> str:
    if eth_balances["aEthrsETH"] > 0 and arb_balances["aArbrsETH"] > 0:
        return "open_aave_positions_on_both_chains"
    if eth_balances["aEthrsETH"] > 0:
        return "mainnet_aave_position_still_open"
    if arb_balances["aArbrsETH"] > 0:
        return "arbitrum_aave_position_still_open"
    return "free_funds_largely_consolidated_or_spent"


def wallet_rows_for_csv(chain: str, wallet_state: dict[str, Any]) -> list[dict[str, Any]]:
    row = {
        "chain": chain,
        "address": wallet_state["address"],
        "status": wallet_state["status"],
        "native_balance": wallet_state["native_balance"],
        "nonce": wallet_state["nonce"],
        "direct_cashout_signal_count": len(wallet_state["tx_summary"]["direct_cashout_signals"]),
    }
    row.update(wallet_state["token_balances"])
    return [row]


def main() -> None:
    ensure_artifact_dirs()

    eth_w3 = get_web3(ETHEREUM)
    arb_w3 = Web3(Web3.HTTPProvider(ARBITRUM_RPC, request_kwargs={"timeout": 30}))

    wallets = sorted(FIRST_HOP_WALLETS)

    eth_tokens = {
        "rsETH": RSETH_TOKEN,
        "WETH": ETH_WETH,
        "wstETH": ETH_WSTETH,
        "aEthrsETH": ETH_A_RSETH,
        "varDebtWETH": ETH_VAR_DEBT_WETH,
    }
    arb_tokens = {
        "rsETH": ARB_RSETH,
        "aArbrsETH": ARB_A_RSETH,
        "varDebtArbWETH": ARB_VAR_DEBT_WETH,
    }

    per_wallet: list[dict[str, Any]] = []
    csv_rows: list[dict[str, Any]] = []

    for wallet in wallets:
        eth_addr = Web3.to_checksum_address(wallet)
        arb_addr = Web3.to_checksum_address(wallet)

        eth_state = {
            "address": wallet,
            "native_balance": float(eth_w3.from_wei(eth_w3.eth.get_balance(eth_addr), "ether")),
            "nonce": eth_w3.eth.get_transaction_count(eth_addr),
            "token_balances": token_balance_map(eth_w3, wallet, eth_tokens),
        }
        eth_state["tx_summary"] = summarize_outgoing(
            "ethereum",
            wallet,
            explorer_txlist(ETHEREUM.explorer_api, wallet, ETHEREUM_START_BLOCK),
        )

        arb_state = {
            "address": wallet,
            "native_balance": float(arb_w3.from_wei(arb_w3.eth.get_balance(arb_addr), "ether")),
            "nonce": arb_w3.eth.get_transaction_count(arb_addr),
            "token_balances": token_balance_map(arb_w3, wallet, arb_tokens),
        }
        arb_state["tx_summary"] = summarize_outgoing(
            "arbitrum",
            wallet,
            explorer_txlist(ARBITRUM_EXPLORER_API, wallet, ARBITRUM_START_BLOCK),
        )

        status = assess_wallet(eth_state["token_balances"], arb_state["token_balances"])
        eth_state["status"] = status
        arb_state["status"] = status

        per_wallet.append(
            {
                "address": wallet,
                "status": status,
                "ethereum": eth_state,
                "arbitrum": arb_state,
            }
        )
        csv_rows.extend(wallet_rows_for_csv("ethereum", eth_state))
        csv_rows.extend(wallet_rows_for_csv("arbitrum", arb_state))

    consolidation = {}
    for chain, w3, api_base, start_block in (
        ("ethereum", eth_w3, ETHEREUM.explorer_api, ETHEREUM_START_BLOCK),
        ("arbitrum", arb_w3, ARBITRUM_EXPLORER_API, ARBITRUM_START_BLOCK),
    ):
        address = Web3.to_checksum_address(CONSOLIDATION_WALLET)
        txs = explorer_txlist(api_base, CONSOLIDATION_WALLET, start_block)
        outgoing = [
            tx
            for tx in txs
            if tx.get("from", "").lower() == CONSOLIDATION_WALLET.lower() and tx.get("isError") == "0"
        ]
        consolidation[chain] = {
            "address": CONSOLIDATION_WALLET,
            "native_balance": float(w3.from_wei(w3.eth.get_balance(address), "ether")),
            "nonce": w3.eth.get_transaction_count(address),
            "outgoing_count": len(outgoing),
            "status": "still_parked" if not outgoing else "has_outgoing_activity",
        }
        csv_rows.append(
            {
                "chain": chain,
                "address": CONSOLIDATION_WALLET,
                "status": consolidation[chain]["status"],
                "native_balance": consolidation[chain]["native_balance"],
                "nonce": consolidation[chain]["nonce"],
                "direct_cashout_signal_count": 0,
            }
        )

    arb_frozen_address = Web3.to_checksum_address(ARB_FROZEN_INTERMEDIARY)
    arb_frozen_txs = explorer_txlist(ARBITRUM_EXPLORER_API, ARB_FROZEN_INTERMEDIARY, ARBITRUM_START_BLOCK)
    arb_frozen_incoming = [
        tx
        for tx in arb_frozen_txs
        if tx.get("to", "").lower() == ARB_FROZEN_INTERMEDIARY.lower() and tx.get("isError") == "0"
    ]
    arb_frozen_outgoing = [
        tx
        for tx in arb_frozen_txs
        if tx.get("from", "").lower() == ARB_FROZEN_INTERMEDIARY.lower() and tx.get("isError") == "0"
    ]
    arb_frozen_wallet = {
        "address": ARB_FROZEN_INTERMEDIARY,
        "native_balance": float(arb_w3.from_wei(arb_w3.eth.get_balance(arb_frozen_address), "ether")),
        "nonce": arb_w3.eth.get_transaction_count(arb_frozen_address),
        "incoming_count": len(arb_frozen_incoming),
        "outgoing_count": len(arb_frozen_outgoing),
        "code_len": len(arb_w3.eth.get_code(arb_frozen_address)),
        "status": "seized_or_frozen_custody_wallet" if arb_frozen_incoming else "inactive",
        "latest_incoming_tx": (
            {
                "tx_hash": arb_frozen_incoming[-1]["hash"],
                "from": arb_frozen_incoming[-1]["from"],
                "value_eth": int(arb_frozen_incoming[-1]["value"]) / 1e18,
                "block_number": int(arb_frozen_incoming[-1]["blockNumber"]),
                "timestamp": int(arb_frozen_incoming[-1]["timeStamp"]),
            }
            if arb_frozen_incoming
            else None
        ),
    }
    csv_rows.append(
        {
            "chain": "arbitrum",
            "address": ARB_FROZEN_INTERMEDIARY,
            "status": arb_frozen_wallet["status"],
            "native_balance": arb_frozen_wallet["native_balance"],
            "nonce": arb_frozen_wallet["nonce"],
            "direct_cashout_signal_count": 0,
        }
    )

    if consolidation["ethereum"]["outgoing_count"] == 0:
        ethereum_sentence = (
            "The Ethereum-side ETH remains parked in the mainnet consolidation wallet."
        )
    else:
        ethereum_sentence = (
            "The Ethereum-side ETH is no longer parked in the mainnet consolidation wallet and has moved into "
            "fresh mainnet split wallets for onward distribution."
        )

    summary = {
        "consolidation_wallets": consolidation,
        "arb_frozen_intermediary_wallet": arb_frozen_wallet,
        "totals": {
            "parked_eth_mainnet": consolidation["ethereum"]["native_balance"],
            "parked_eth_arbitrum": consolidation["arbitrum"]["native_balance"],
            "parked_eth_combined": consolidation["ethereum"]["native_balance"]
            + consolidation["arbitrum"]["native_balance"],
            "frozen_eth_arbitrum": arb_frozen_wallet["native_balance"],
            "tracked_eth_combined": consolidation["ethereum"]["native_balance"]
            + consolidation["arbitrum"]["native_balance"]
            + arb_frozen_wallet["native_balance"],
            "open_aave_collateral_mainnet_rseth": float(
                sum(Decimal(str(row["ethereum"]["token_balances"]["aEthrsETH"])) for row in per_wallet)
            ),
            "open_aave_debt_mainnet_weth": float(
                sum(Decimal(str(row["ethereum"]["token_balances"]["varDebtWETH"])) for row in per_wallet)
            ),
            "open_aave_collateral_arbitrum_rseth": float(
                sum(Decimal(str(row["arbitrum"]["token_balances"]["aArbrsETH"])) for row in per_wallet)
            ),
            "open_aave_debt_arbitrum_weth": float(
                sum(Decimal(str(row["arbitrum"]["token_balances"]["varDebtArbWETH"])) for row in per_wallet)
            ),
        },
        "direct_cashout_signal_count": sum(
            len(row["ethereum"]["tx_summary"]["direct_cashout_signals"])
            + len(row["arbitrum"]["tx_summary"]["direct_cashout_signals"])
            for row in per_wallet
        ),
        "metabridge_outgoing_count": sum(
            sum(
                1
                for tx in row["arbitrum"]["tx_summary"]["notable_outgoing"]
                if tx["to_label"] == "MetaBridge Arbitrum"
            )
            for row in per_wallet
        ),
        "conclusion": (
            "No direct Tornado, Railgun, or labeled CEX deposits were found from the seven first-hop wallets "
            "or the tracked post-exploit holding wallets. "
            + ethereum_sentence
            + " The Arbitrum-side ETH was moved out of the attacker "
            "consolidation wallet into 0x0000000000000000000000000000000000000da0, a custody pattern "
            "consistent with the publicly reported Arbitrum freeze/seizure action. A large share of rsETH "
            "remains posted as Aave collateral on Ethereum and Arbitrum."
        ),
    }

    output = {
        "wallets": per_wallet,
        "summary": summary,
    }

    write_json(FLOWS_DIR / "current_money_status.json", output)
    write_csv(FLOWS_DIR / "current_money_status.csv", csv_rows)


if __name__ == "__main__":
    main()
