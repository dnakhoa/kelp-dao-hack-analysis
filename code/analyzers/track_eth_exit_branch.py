from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import requests
from web3 import Web3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (  # noqa: E402
    CONSOLIDATION_WALLET,
    ETHEREUM,
    FLOWS_DIR,
    ensure_artifact_dirs,
    get_web3,
    write_json,
)


ETHEREUM_START_BLOCK = 24_908_285
OUTPUT_PATH = FLOWS_DIR / "ethereum_exit_branch.json"
UMBRA_ETHEREUM = "0xfb2dc580eed955b528407b4d36ffafe3da685401"


def explorer_txlist(address: str) -> list[dict[str, Any]]:
    response = requests.get(
        ETHEREUM.explorer_api,
        params={
            "module": "account",
            "action": "txlist",
            "address": address,
            "startblock": ETHEREUM_START_BLOCK,
            "endblock": 999_999_999,
            "sort": "asc",
        },
        timeout=60,
    )
    response.raise_for_status()
    payload = response.json()
    return payload.get("result") or []


def fmt_ts(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, UTC).strftime("%Y-%m-%d %H:%M:%S UTC")


def wallet_snapshot(w3: Web3, address: str, txs: list[dict[str, Any]]) -> dict[str, Any]:
    checksum_address = Web3.to_checksum_address(address)
    incoming = [tx for tx in txs if tx.get("to", "").lower() == address.lower() and tx.get("isError") == "0"]
    outgoing = [tx for tx in txs if tx.get("from", "").lower() == address.lower() and tx.get("isError") == "0"]
    return {
        "address": address,
        "native_balance": float(w3.from_wei(w3.eth.get_balance(checksum_address), "ether")),
        "nonce": w3.eth.get_transaction_count(checksum_address),
        "code_len": len(w3.eth.get_code(checksum_address)),
        "incoming_count": len(incoming),
        "outgoing_count": len(outgoing),
    }


def extract_ascii_memo(input_data: str) -> str | None:
    if not input_data or input_data == "0x":
        return None
    try:
        decoded = bytes.fromhex(input_data[2:]).decode("utf-8", errors="ignore")
    except ValueError:
        return None
    memo_start = decoded.find("=:")
    if memo_start == -1:
        return None
    memo = decoded[memo_start:]
    if "\x00" in memo:
        memo = memo.split("\x00", 1)[0]
    memo = memo.strip()
    if "bc1" not in memo:
        return None
    return memo


def parse_btc_destination(memo: str) -> str | None:
    parts = memo.split(":")
    if len(parts) >= 3 and parts[2].startswith("bc1"):
        return parts[2]
    return None


def main() -> None:
    ensure_artifact_dirs()

    w3 = get_web3(ETHEREUM)

    root_txs = explorer_txlist(CONSOLIDATION_WALLET)
    root_outgoing = [
        tx for tx in root_txs if tx.get("from", "").lower() == CONSOLIDATION_WALLET.lower() and tx.get("isError") == "0"
    ]

    first_split_wallets: list[dict[str, Any]] = []
    first_split_addresses: list[str] = []
    root_funding_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for tx in root_outgoing:
        root_funding_map[tx["to"].lower()].append(tx)

    for address_lower, funding_txs in root_funding_map.items():
        address = funding_txs[0]["to"]
        first_split_addresses.append(address_lower)
        wallet_txs = explorer_txlist(address)
        snapshot = wallet_snapshot(w3, address, wallet_txs)
        snapshot.update(
            {
                "funded_from_root_eth": float(
                    sum(Decimal(tx["value"]) / Decimal(10**18) for tx in funding_txs)
                ),
                "funding_txs": [
                    {
                        "tx_hash": tx["hash"],
                        "block_number": int(tx["blockNumber"]),
                        "timestamp": int(tx["timeStamp"]),
                        "timestamp_utc": fmt_ts(int(tx["timeStamp"])),
                        "value_eth": int(tx["value"]) / 1e18,
                    }
                    for tx in funding_txs
                ],
            }
        )
        first_split_wallets.append(snapshot)

    root_snapshot = wallet_snapshot(w3, CONSOLIDATION_WALLET, root_txs)
    root_snapshot["outgoing_transfers"] = [
        {
            "tx_hash": tx["hash"],
            "to": tx["to"],
            "value_eth": int(tx["value"]) / 1e18,
            "block_number": int(tx["blockNumber"]),
            "timestamp": int(tx["timeStamp"]),
            "timestamp_utc": fmt_ts(int(tx["timeStamp"])),
            "nonce": int(tx["nonce"]),
        }
        for tx in root_outgoing
    ]

    active_distribution_wallet = next(
        (wallet for wallet in first_split_wallets if wallet["outgoing_count"] > 10),
        None,
    )
    staged_split_wallet = next(
        (wallet for wallet in first_split_wallets if 0 < wallet["outgoing_count"] <= 10),
        None,
    )

    second_hop_wallets: list[dict[str, Any]] = []
    if staged_split_wallet is not None:
        staged_txs = explorer_txlist(staged_split_wallet["address"])
        staged_outgoing = [
            tx
            for tx in staged_txs
            if tx.get("from", "").lower() == staged_split_wallet["address"].lower() and tx.get("isError") == "0"
        ]
        second_hop_map: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for tx in staged_outgoing:
            second_hop_map[tx["to"].lower()].append(tx)

        for address_lower, funding_txs in second_hop_map.items():
            address = funding_txs[0]["to"]
            wallet_txs = explorer_txlist(address)
            snapshot = wallet_snapshot(w3, address, wallet_txs)
            snapshot.update(
                {
                    "funded_from_split_wallet_eth": float(
                        sum(Decimal(tx["value"]) / Decimal(10**18) for tx in funding_txs)
                    ),
                    "funding_txs": [
                        {
                            "tx_hash": tx["hash"],
                            "block_number": int(tx["blockNumber"]),
                            "timestamp": int(tx["timeStamp"]),
                            "timestamp_utc": fmt_ts(int(tx["timeStamp"])),
                            "value_eth": int(tx["value"]) / 1e18,
                        }
                        for tx in funding_txs
                    ],
                }
            )
            second_hop_wallets.append(snapshot)

    top_recipients: list[dict[str, Any]] = []
    thorchain_memos: list[dict[str, Any]] = []
    umbra_hits: list[dict[str, Any]] = []
    scan_addresses: set[str] = {CONSOLIDATION_WALLET.lower(), *first_split_addresses}

    if active_distribution_wallet is not None:
        active_txs = explorer_txlist(active_distribution_wallet["address"])
        active_outgoing = [
            tx
            for tx in active_txs
            if tx.get("from", "").lower() == active_distribution_wallet["address"].lower() and tx.get("isError") == "0"
        ]
        recipient_totals: dict[str, Decimal] = defaultdict(Decimal)
        for tx in active_outgoing:
            recipient_totals[tx["to"].lower()] += Decimal(tx["value"]) / Decimal(10**18)
            scan_addresses.add(tx["to"].lower())
        top_recipients = [
            {"address": address, "received_eth": float(amount)}
            for address, amount in sorted(recipient_totals.items(), key=lambda item: item[1], reverse=True)[:20]
        ]
        active_distribution_wallet["distributed_eth"] = float(
            sum(Decimal(tx["value"]) / Decimal(10**18) for tx in active_outgoing)
        )
        active_distribution_wallet["unique_recipient_count"] = len(recipient_totals)
        active_distribution_wallet["top_recipients"] = top_recipients

    for wallet in second_hop_wallets:
        scan_addresses.add(wallet["address"].lower())

    for address in sorted(scan_addresses):
        txs = explorer_txlist(address)
        outgoing = [tx for tx in txs if tx.get("from", "").lower() == address and tx.get("isError") == "0"]
        for tx in outgoing:
            if (tx.get("to") or "").lower() == UMBRA_ETHEREUM:
                umbra_hits.append(
                    {
                        "from_address": address,
                        "to_address": tx["to"].lower(),
                        "tx_hash": tx["hash"],
                        "value_eth": int(tx["value"]) / 1e18,
                        "block_number": int(tx["blockNumber"]),
                        "timestamp": int(tx["timeStamp"]),
                        "timestamp_utc": fmt_ts(int(tx["timeStamp"])),
                        "method_id": tx.get("methodId"),
                    }
                )
            memo = extract_ascii_memo(tx.get("input", ""))
            if memo is None:
                continue
            thorchain_memos.append(
                {
                    "from_address": address,
                    "to_address": tx["to"].lower(),
                    "tx_hash": tx["hash"],
                    "value_eth": int(tx["value"]) / 1e18,
                    "block_number": int(tx["blockNumber"]),
                    "timestamp": int(tx["timeStamp"]),
                    "timestamp_utc": fmt_ts(int(tx["timeStamp"])),
                    "memo": memo,
                    "btc_destination": parse_btc_destination(memo),
                }
            )

    thorchain_btc_swap_activity = {
        "memo_tx_count": len(thorchain_memos),
        "total_eth": float(sum(Decimal(str(tx["value_eth"])) for tx in thorchain_memos)),
        "unique_sender_count": len({tx["from_address"] for tx in thorchain_memos}),
        "unique_btc_destination_count": len({tx["btc_destination"] for tx in thorchain_memos if tx["btc_destination"]}),
        "memo_txs": thorchain_memos,
    }

    umbra_activity = {
        "contract_address": UMBRA_ETHEREUM,
        "tx_count": len(umbra_hits),
        "total_eth": float(sum(Decimal(str(tx["value_eth"])) for tx in umbra_hits)),
        "unique_sender_count": len({tx["from_address"] for tx in umbra_hits}),
        "hits": umbra_hits,
    }

    output = {
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "root_wallet": root_snapshot,
        "first_split_wallets": first_split_wallets,
        "staged_split_wallet": staged_split_wallet,
        "active_distribution_wallet": active_distribution_wallet,
        "second_hop_wallets": second_hop_wallets,
        "thorchain_btc_swap_activity": thorchain_btc_swap_activity,
        "umbra_activity": umbra_activity,
    }

    write_json(OUTPUT_PATH, output)


if __name__ == "__main__":
    main()
