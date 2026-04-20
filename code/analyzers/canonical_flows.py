from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path

from eth_abi import decode
from web3 import Web3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (
    AAVE_POOL,
    ATTACKER_ROOT,
    CONSOLIDATION_WALLET,
    ETHEREUM,
    EVENT_TOPICS,
    FIRST_HOP_WALLETS,
    FLOWS_DIR,
    KELP_ETH_ADAPTER,
    PACKET_DIR,
    RSETH_TOKEN,
    chain_name_from_eid,
    ensure_artifact_dirs,
    get_web3,
    padded_topic,
    token_symbol,
    to_iso_utc,
    write_csv,
    write_json,
)


ARBITRUM_RPC = "https://arb1.arbitrum.io/rpc"
ARBITRUM_RSETH = "0x4186BFC76E2E237523CBC30FD220FE055156b41F"
ARBITRUM_ARRIVAL_START = 453_850_000
ARBITRUM_ARRIVAL_END = 453_900_000
EXPLOIT_DECODE_PATH = PACKET_DIR / "exploit_decode.json"

METASWAP_ADDRESS = "0x881D40237659C251811CEC9c364ef91dC08D300C"
METASWAP_ABI = [
    {
        "name": "swap",
        "type": "function",
        "stateMutability": "payable",
        "inputs": [
            {"name": "aggregatorId", "type": "string"},
            {"name": "tokenFrom", "type": "address"},
            {"name": "amount", "type": "uint256"},
            {"name": "data", "type": "bytes"},
        ],
        "outputs": [],
    }
]


def read_exploit_decode() -> dict[str, object]:
    return json.loads(EXPLOIT_DECODE_PATH.read_text(encoding="utf-8"))


def root_transfer_edges(w3) -> list[dict[str, object]]:
    logs = w3.eth.get_logs(
        {
            "address": w3.to_checksum_address(RSETH_TOKEN),
            "topics": [EVENT_TOPICS["transfer"], padded_topic(ATTACKER_ROOT)],
            "fromBlock": 24_908_285,
            "toBlock": 24_908_450,
        }
    )
    block_cache: dict[int, int] = {}
    rows: list[dict[str, object]] = []
    for log in logs:
        amount_raw = int(log["data"].hex(), 16)
        if amount_raw == 0:
            continue
        to_address = "0x" + log["topics"][2].hex()[-40:]
        if to_address.lower() not in FIRST_HOP_WALLETS:
            continue
        timestamp = block_cache.setdefault(
            log["blockNumber"], w3.eth.get_block(log["blockNumber"])["timestamp"]
        )
        rows.append(
            {
                "edge_type": "internal_transfer",
                "from_address": ATTACKER_ROOT,
                "to_address": to_address,
                "token": "rsETH",
                "amount_raw": amount_raw,
                "amount_dec": amount_raw / 1e18,
                "chain": "Ethereum",
                "tx_hash": log["transactionHash"].hex(),
                "block_number": log["blockNumber"],
                "timestamp": timestamp,
                "timestamp_utc": to_iso_utc(timestamp),
                "cluster_from": "attacker_root",
                "cluster_to": "first_hop",
                "notes": "Direct rsETH split from the exploit recipient.",
            }
        )
    return sorted(rows, key=lambda row: (row["block_number"], row["tx_hash"]))


def aave_edges(w3, wallets: list[str], to_block: int) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    block_cache: dict[int, int] = {}
    wallet_topics = [padded_topic(wallet) for wallet in wallets]
    for wallet, wallet_topic in zip(wallets, wallet_topics):
        supply_logs = w3.eth.get_logs(
            {
                "address": w3.to_checksum_address(AAVE_POOL),
                "topics": [EVENT_TOPICS["aave_supply"], None, wallet_topic, None],
                "fromBlock": 24_908_285,
                "toBlock": to_block,
            }
        )
        for log in supply_logs:
            data = bytes(log["data"])
            user_address = "0x" + data[:32][-20:].hex()
            amount_raw = int.from_bytes(data[32:64], "big")
            reserve = "0x" + log["topics"][1].hex()[-40:]
            timestamp = block_cache.setdefault(
                log["blockNumber"], w3.eth.get_block(log["blockNumber"])["timestamp"]
            )
            rows.append(
                {
                    "edge_type": "collateral_deposit",
                    "from_address": wallet,
                    "to_address": AAVE_POOL,
                    "token": token_symbol(reserve),
                    "amount_raw": amount_raw,
                    "amount_dec": amount_raw / 1e18,
                    "chain": "Ethereum",
                    "tx_hash": log["transactionHash"].hex(),
                    "block_number": log["blockNumber"],
                    "timestamp": timestamp,
                    "timestamp_utc": to_iso_utc(timestamp),
                    "cluster_from": "first_hop",
                    "cluster_to": "aave_v3",
                    "notes": f"Aave Supply for onBehalfOf={wallet}; msg.sender={user_address}.",
                }
            )

        borrow_logs = w3.eth.get_logs(
            {
                "address": w3.to_checksum_address(AAVE_POOL),
                "topics": [EVENT_TOPICS["aave_borrow"], None, wallet_topic, None],
                "fromBlock": 24_908_285,
                "toBlock": to_block,
            }
        )
        for log in borrow_logs:
            data = bytes(log["data"])
            gateway_address = "0x" + data[:32][-20:].hex()
            amount_raw = int.from_bytes(data[32:64], "big")
            reserve = "0x" + log["topics"][1].hex()[-40:]
            timestamp = block_cache.setdefault(
                log["blockNumber"], w3.eth.get_block(log["blockNumber"])["timestamp"]
            )
            rows.append(
                {
                    "edge_type": "borrow",
                    "from_address": AAVE_POOL,
                    "to_address": wallet,
                    "token": token_symbol(reserve),
                    "amount_raw": amount_raw,
                    "amount_dec": amount_raw / 1e18,
                    "chain": "Ethereum",
                    "tx_hash": log["transactionHash"].hex(),
                    "block_number": log["blockNumber"],
                    "timestamp": timestamp,
                    "timestamp_utc": to_iso_utc(timestamp),
                    "cluster_from": "aave_v3",
                    "cluster_to": "first_hop",
                    "notes": f"Aave Borrow routed through gateway {gateway_address}.",
                }
            )
    return sorted(rows, key=lambda row: (row["block_number"], row["tx_hash"], row["edge_type"]))


def arbitrum_arrival_lookup(wallet: str, amount_raw: int) -> tuple[str | None, int | None]:
    w3 = Web3(Web3.HTTPProvider(ARBITRUM_RPC, request_kwargs={"timeout": 30}))
    logs = w3.eth.get_logs(
        {
            "address": w3.to_checksum_address(ARBITRUM_RSETH),
            "topics": [EVENT_TOPICS["transfer"], None, padded_topic(wallet)],
            "fromBlock": ARBITRUM_ARRIVAL_START,
            "toBlock": ARBITRUM_ARRIVAL_END,
        }
    )
    matches = []
    for log in logs:
        if "0x" + log["topics"][0].hex() != EVENT_TOPICS["transfer"]:
            continue
        value = int(log["data"].hex(), 16)
        if value == amount_raw:
            matches.append((log["transactionHash"].hex(), log["blockNumber"]))
    return matches[0] if matches else (None, None)


def bridge_edges(w3, wallets: list[str]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    block_cache: dict[int, int] = {}
    for wallet in wallets:
        txlist_payload = __import__("requests").get(
            ETHEREUM.explorer_api,
            params={
                "module": "account",
                "action": "txlist",
                "address": wallet,
                "startblock": 24_908_285,
                "endblock": 24_909_500,
                "sort": "asc",
            },
            timeout=60,
        ).json()
        for row in txlist_payload.get("result", []):
            tx_hash = row["hash"]
            receipt = w3.eth.get_transaction_receipt(tx_hash)
            packet_log = None
            transfer_amount_raw = None
            for log in receipt["logs"]:
                topic0 = "0x" + log["topics"][0].hex()
                if topic0 == EVENT_TOPICS["packet_sent"]:
                    packet_log = log
                elif (
                    topic0 == EVENT_TOPICS["transfer"]
                    and log["address"].lower() == RSETH_TOKEN.lower()
                    and "0x" + log["topics"][1].hex()[-40:] == wallet
                ):
                    transfer_amount_raw = int(log["data"].hex(), 16)
            if packet_log is None or transfer_amount_raw is None:
                continue

            payload, options, send_library = decode(["bytes", "bytes", "address"], bytes(packet_log["data"]))
            del options, send_library
            dst_eid = int.from_bytes(payload[45:49], "big")
            packet_receiver = "0x" + payload[49:81].hex()[-40:]
            guid = "0x" + payload[81:113].hex()
            message = payload[113:]
            packet_amount_raw = int.from_bytes(message[32:40], "big")
            packet_amount_ld_raw = packet_amount_raw * 10**12
            arrival_tx_hash, arrival_block = (None, None)
            if dst_eid == 30110:
                arrival_tx_hash, arrival_block = arbitrum_arrival_lookup(wallet, packet_amount_ld_raw)
            timestamp = block_cache.setdefault(
                receipt["blockNumber"], w3.eth.get_block(receipt["blockNumber"])["timestamp"]
            )
            rows.append(
                {
                    "edge_type": "bridge_out",
                    "from_address": wallet,
                    "to_address": KELP_ETH_ADAPTER,
                    "token": "rsETH",
                    "amount_raw": transfer_amount_raw,
                    "amount_dec": transfer_amount_raw / 1e18,
                    "chain": "Ethereum",
                    "tx_hash": tx_hash,
                    "block_number": receipt["blockNumber"],
                    "timestamp": timestamp,
                    "timestamp_utc": to_iso_utc(timestamp),
                    "cluster_from": "first_hop",
                    "cluster_to": "bridge_out",
                    "packet_amount_raw": packet_amount_raw,
                    "packet_amount_dec": packet_amount_raw / 1e6,
                    "arrival_tx_hash": arrival_tx_hash,
                    "arrival_block": arrival_block,
                    "notes": (
                        f"dst_eid={dst_eid} ({chain_name_from_eid(dst_eid)}), "
                        f"packet_receiver={packet_receiver}, guid={guid}, amountSD={packet_amount_raw}, "
                        f"packet_amount_ld_raw={packet_amount_ld_raw}, "
                        f"arrival_tx_hash={arrival_tx_hash}, arrival_block={arrival_block}"
                    ),
                }
            )
    return sorted(rows, key=lambda row: (row["block_number"], row["tx_hash"]))


def consolidation_edges(w3, wallets: list[str]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    txlist_cache = {}
    for wallet in wallets:
        payload = __import__("requests").get(
            ETHEREUM.explorer_api,
            params={
                "module": "account",
                "action": "txlist",
                "address": wallet,
                "startblock": 24_908_285,
                "endblock": 24_920_750,
                "sort": "asc",
            },
            timeout=60,
        ).json()
        txlist_cache[wallet] = payload.get("result", [])

    for wallet, txs in txlist_cache.items():
        for tx in txs:
            if tx["from"].lower() != wallet.lower():
                continue
            if (tx.get("to") or "").lower() != CONSOLIDATION_WALLET.lower():
                continue
            if tx.get("input") != "0x":
                continue
            value = int(tx["value"])
            if value == 0:
                continue
            timestamp = int(tx["timeStamp"])
            rows.append(
                {
                    "edge_type": "internal_transfer",
                    "from_address": wallet,
                    "to_address": CONSOLIDATION_WALLET,
                    "token": "ETH",
                    "amount_raw": value,
                    "amount_dec": value / 1e18,
                    "chain": "Ethereum",
                    "tx_hash": tx["hash"],
                    "block_number": int(tx["blockNumber"]),
                    "timestamp": timestamp,
                    "timestamp_utc": to_iso_utc(timestamp),
                    "cluster_from": "first_hop",
                    "cluster_to": "attacker_consolidation",
                    "notes": "Native ETH consolidation into the shared post-borrow wallet.",
                }
            )
    return sorted(rows, key=lambda row: (row["block_number"], row["tx_hash"]))


def metaswap_edges(w3) -> list[dict[str, object]]:
    contract = w3.eth.contract(address=w3.to_checksum_address(METASWAP_ADDRESS), abi=METASWAP_ABI)
    tx_hash = "0x256117bc7e4f947766bdc8d8f607bc41adbf8989aa701dbd7c80e0065a424143"
    tx = w3.eth.get_transaction(tx_hash)
    receipt = w3.eth.get_transaction_receipt(tx_hash)
    _, args = contract.decode_function_input(tx["input"])
    block = w3.eth.get_block(receipt["blockNumber"])
    return [
        {
            "edge_type": "swap",
            "from_address": "0xeba786c9517a4823a5cfd9c72e4e80bf8168129b",
            "to_address": METASWAP_ADDRESS,
            "token": token_symbol(args["tokenFrom"]),
            "amount_raw": int(args["amount"]),
            "amount_dec": int(args["amount"]) / 1e18,
            "chain": "Ethereum",
            "tx_hash": tx_hash,
            "block_number": receipt["blockNumber"],
            "timestamp": block["timestamp"],
            "timestamp_utc": to_iso_utc(block["timestamp"]),
            "cluster_from": "first_hop",
            "cluster_to": "swap_router",
            "notes": f"MetaSwap aggregatorId={args['aggregatorId']}.",
        }
    ]


def exploit_release_edge(exploit: dict[str, object]) -> dict[str, object]:
    return {
        "edge_type": "lockbox_release",
        "from_address": KELP_ETH_ADAPTER,
        "to_address": ATTACKER_ROOT,
        "token": "rsETH",
        "amount_raw": int(exploit["reconciliation"]["token_transfer_sum_raw"]),
        "amount_dec": float(exploit["reconciliation"]["token_transfer_sum_dec"]),
        "chain": "Ethereum",
        "tx_hash": exploit["tx_hash"],
        "block_number": exploit["block_number"],
        "timestamp": exploit["timestamp"],
        "timestamp_utc": exploit["timestamp_utc"],
        "cluster_from": "kelp_lockbox",
        "cluster_to": "attacker_root",
        "notes": "Exploit lzReceive execution released canonical rsETH from the adapter.",
    }


def main() -> None:
    ensure_artifact_dirs()
    w3 = get_web3(ETHEREUM)
    latest_block = w3.eth.block_number - 2
    exploit = read_exploit_decode()

    wallets = sorted(FIRST_HOP_WALLETS)
    edges = [exploit_release_edge(exploit)]
    edges.extend(root_transfer_edges(w3))
    edges.extend(aave_edges(w3, wallets, latest_block))
    edges.extend(bridge_edges(w3, wallets))
    edges.extend(consolidation_edges(w3, wallets))
    edges.extend(metaswap_edges(w3))

    # Stable de-duplication by tx/edge/token/amount.
    deduped: list[dict[str, object]] = []
    seen: set[tuple[object, ...]] = set()
    for edge in sorted(edges, key=lambda row: (row["block_number"], row["tx_hash"], row["edge_type"])):
        key = (
            edge["edge_type"],
            edge["tx_hash"],
            edge["from_address"],
            edge["to_address"],
            edge["token"],
            int(edge["amount_raw"]),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(edge)

    first_hop_total = sum(
        Decimal(str(edge["amount_dec"]))
        for edge in deduped
        if edge["edge_type"] == "internal_transfer" and edge["from_address"].lower() == ATTACKER_ROOT.lower()
    )
    consolidation_total = sum(
        Decimal(str(edge["amount_dec"]))
        for edge in deduped
        if edge["edge_type"] == "internal_transfer" and edge["to_address"].lower() == CONSOLIDATION_WALLET.lower()
    )
    bridged_total = sum(
        Decimal(str(edge["amount_dec"])) for edge in deduped if edge["edge_type"] == "bridge_out"
    )
    bridged_packet_total = sum(
        Decimal(str(edge["packet_amount_dec"]))
        for edge in deduped
        if edge["edge_type"] == "bridge_out"
    )
    bridged_arrival_confirmed_total = sum(
        Decimal(str(edge["packet_amount_dec"]))
        for edge in deduped
        if edge["edge_type"] == "bridge_out" and edge.get("arrival_tx_hash")
    )
    aave_collateral_total = sum(
        Decimal(str(edge["amount_dec"]))
        for edge in deduped
        if edge["edge_type"] == "collateral_deposit" and edge["to_address"].lower() == AAVE_POOL.lower()
    )

    summary = {
        "cluster_rules": [
            "A first-hop wallet joins the attacker cluster only if it received a non-zero rsETH transfer directly from the exploit root address.",
            "The consolidation wallet joins the cluster only because it received native ETH directly from first-hop wallets.",
            "Bridge-out edges are recorded only when a destination-chain PacketSent log exists on Ethereum and the token transfer out of the first-hop wallet is observed in the same receipt.",
        ],
        "totals": {
            "first_hop_rseth_dec": float(first_hop_total),
            "bridged_rseth_dec": float(bridged_total),
            "bridged_packet_rseth_dec": float(bridged_packet_total),
            "bridged_arrival_confirmed_rseth_dec": float(bridged_arrival_confirmed_total),
            "aave_collateral_rseth_dec": float(aave_collateral_total),
            "consolidated_eth_dec": float(consolidation_total),
        },
    }

    write_json(FLOWS_DIR / "flow_edges.json", deduped)
    write_csv(FLOWS_DIR / "flow_edges.csv", deduped)
    write_json(FLOWS_DIR / "cluster_summary.json", summary)


if __name__ == "__main__":
    main()
