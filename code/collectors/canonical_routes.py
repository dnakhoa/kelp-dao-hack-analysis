from __future__ import annotations

import sys
from pathlib import Path

from eth_abi import decode
from web3 import Web3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (
    ETHEREUM,
    EVENT_TOPICS,
    EXPLOIT_BLOCK,
    KELP_ETH_ADAPTER,
    KELP_UNICHAIN_PEER,
    LZ_ENDPOINT_V2_ETH,
    LZ_ENDPOINT_V2_UNICHAIN,
    ROUTES_DIR,
    UNICHAIN,
    blockscout_get,
    chain_name_from_eid,
    ensure_artifact_dirs,
    get_logs_chunked,
    get_web3,
    to_iso_utc,
    write_csv,
    write_json,
)


ADAPTER_ABI = [
    {"name": "owner", "type": "function", "stateMutability": "view", "inputs": [], "outputs": [{"type": "address"}]},
    {"name": "endpoint", "type": "function", "stateMutability": "view", "inputs": [], "outputs": [{"type": "address"}]},
    {"name": "sharedDecimals", "type": "function", "stateMutability": "view", "inputs": [], "outputs": [{"type": "uint8"}]},
    {"name": "peers", "type": "function", "stateMutability": "view", "inputs": [{"type": "uint32"}], "outputs": [{"type": "bytes32"}]},
]

ENDPOINT_ABI = [
    {"name": "delegates", "type": "function", "stateMutability": "view", "inputs": [{"type": "address"}], "outputs": [{"type": "address"}]},
    {"name": "getSendLibrary", "type": "function", "stateMutability": "view", "inputs": [{"type": "address"}, {"type": "uint32"}], "outputs": [{"type": "address"}]},
    {"name": "getReceiveLibrary", "type": "function", "stateMutability": "view", "inputs": [{"type": "address"}, {"type": "uint32"}], "outputs": [{"type": "address"}, {"type": "bool"}]},
    {"name": "getConfig", "type": "function", "stateMutability": "view", "inputs": [{"type": "address"}, {"type": "address"}, {"type": "uint32"}, {"type": "uint32"}], "outputs": [{"type": "bytes"}]},
]


def classify_risk(required_count: int, optional_count: int) -> str:
    if required_count == 1 and optional_count == 0:
        return "red"
    if required_count == 1:
        return "orange"
    if required_count == 2 and optional_count == 0:
        return "yellow"
    return "green"


def current_peer(adapter, remote_eid: int) -> str | None:
    peer = adapter.functions.peers(remote_eid).call()
    if peer == b"\x00" * 32:
        return None
    return "0x" + peer.hex()[-40:]


def decode_uln(cfg: bytes) -> dict[str, object]:
    confirmations, required_count, optional_count, optional_threshold, required_dvns, optional_dvns = decode(
        ["(uint64,uint8,uint8,uint8,address[],address[])"],
        cfg,
    )[0]
    return {
        "confirmations": int(confirmations),
        "required_dvn_count": int(required_count),
        "optional_dvn_count": int(optional_count),
        "optional_threshold": int(optional_threshold),
        "required_dvns": list(required_dvns),
        "optional_dvns": list(optional_dvns),
    }


def build_route_row(w3, adapter, local_oapp: str, remote_eid: int, chain_src: str, chain_dst: str) -> dict[str, object]:
    endpoint_address = adapter.functions.endpoint().call()
    endpoint = w3.eth.contract(address=endpoint_address, abi=ENDPOINT_ABI)

    remote_peer = current_peer(adapter, remote_eid)
    send_library = endpoint.functions.getSendLibrary(local_oapp, remote_eid).call()
    receive_library, _ = endpoint.functions.getReceiveLibrary(local_oapp, remote_eid).call()
    send_uln = decode_uln(endpoint.functions.getConfig(local_oapp, send_library, remote_eid, 2).call())
    executor_config = decode(
        ["(uint32,address)"],
        endpoint.functions.getConfig(local_oapp, send_library, remote_eid, 1).call(),
    )[0]

    return {
        "chain_src": chain_src,
        "chain_dst": chain_dst,
        "direction": f"{chain_src}->{chain_dst}",
        "local_oapp": local_oapp,
        "remote_peer": remote_peer,
        "endpoint": endpoint_address,
        "send_library": send_library,
        "receive_library": receive_library,
        "required_dvn_count": send_uln["required_dvn_count"],
        "optional_dvn_count": send_uln["optional_dvn_count"],
        "required_dvns": send_uln["required_dvns"],
        "optional_dvns": send_uln["optional_dvns"],
        "confirmations": send_uln["confirmations"],
        "executor_max_message_size": int(executor_config[0]),
        "executor": executor_config[1],
        "owner": adapter.functions.owner().call(),
        "delegate": endpoint.functions.delegates(local_oapp).call(),
        "last_config_change_block": None,
        "risk_class": classify_risk(
            int(send_uln["required_dvn_count"]),
            int(send_uln["optional_dvn_count"]),
        ),
    }


def scan_peer_events(chain, oapp_address: str) -> list[dict[str, object]]:
    payload = blockscout_get(
        chain,
        {
            "module": "logs",
            "action": "getLogs",
            "address": oapp_address,
            "topic0": EVENT_TOPICS["peer_set"],
            "fromBlock": 1,
            "toBlock": "latest",
        },
    )
    logs = payload.get("result") or []
    rows: list[dict[str, object]] = []
    for log in logs:
        data_hex = log["data"][2:] if str(log["data"]).startswith("0x") else log["data"]
        data = bytes.fromhex(data_hex)
        eid = int.from_bytes(data[:32], "big")
        peer = "0x" + data[32:64][-20:].hex()
        rows.append(
            {
                "chain": chain.name,
                "event_name": "PeerSet",
                "block_number": int(log["blockNumber"], 16),
                "tx_hash": log["transactionHash"],
                "timestamp_utc": None,
                "eid": eid,
                "peer": peer,
            }
        )
    return rows


def scan_config_changes() -> list[dict[str, object]]:
    changes: list[dict[str, object]] = []

    eth = get_web3(ETHEREUM)
    eth_start = max(1, EXPLOIT_BLOCK - 20_000)
    eth_end = EXPLOIT_BLOCK + 20_000

    def blockscout_logs(chain, address: str, topic0: str, from_block: int, to_block: int) -> list[dict[str, object]]:
        payload = blockscout_get(
            chain,
            {
                "module": "logs",
                "action": "getLogs",
                "address": address,
                "topic0": topic0,
                "fromBlock": from_block,
                "toBlock": to_block,
            },
        )
        return payload.get("result") or []

    for log in blockscout_logs(
        ETHEREUM,
        KELP_ETH_ADAPTER,
        EVENT_TOPICS["ownership_transferred"],
        eth_start,
        eth_end,
    ):
        block_number = int(log["blockNumber"], 16)
        changes.append(
            {
                "chain": "Ethereum",
                "target": KELP_ETH_ADAPTER,
                "event_name": "OwnershipTransferred",
                "block_number": block_number,
                "tx_hash": log["transactionHash"],
                "timestamp_utc": to_iso_utc(eth.eth.get_block(block_number)["timestamp"]),
                "details": {
                    "previous_owner": "0x" + log["topics"][1][-40:],
                    "new_owner": "0x" + log["topics"][2][-40:],
                },
            }
        )

    for log in blockscout_logs(ETHEREUM, KELP_ETH_ADAPTER, EVENT_TOPICS["peer_set"], eth_start, eth_end):
        block_number = int(log["blockNumber"], 16)
        data = bytes.fromhex(log["data"][2:])
        changes.append(
            {
                "chain": "Ethereum",
                "target": KELP_ETH_ADAPTER,
                "event_name": "PeerSet",
                "block_number": block_number,
                "tx_hash": log["transactionHash"],
                "timestamp_utc": to_iso_utc(eth.eth.get_block(block_number)["timestamp"]),
                "details": {
                    "eid": int.from_bytes(data[:32], "big"),
                    "peer": "0x" + data[32:64][-20:].hex(),
                },
            }
        )

    changes.append(
        {
            "chain": "Ethereum",
            "target": LZ_ENDPOINT_V2_ETH,
            "event_name": "EndpointWindowNote",
            "block_number": eth_start,
            "tx_hash": None,
            "timestamp_utc": None,
            "details": {
                "note": "Current send/receive library, delegate, executor, and DVN config are captured in route_matrix.json. Historical endpoint-global library/delegate event scanning was left out of the authoritative pipeline because the endpoint emits very high-volume global events.",
            },
        }
    )

    uni = get_web3(UNICHAIN)
    uni_receipt_block = 45_830_866
    uni_start = max(1, uni_receipt_block - 20_000)
    uni_end = uni_receipt_block + 20_000

    for log in blockscout_logs(
        UNICHAIN,
        KELP_UNICHAIN_PEER,
        EVENT_TOPICS["ownership_transferred"],
        uni_start,
        uni_end,
    ):
        block_number = int(log["blockNumber"], 16)
        changes.append(
            {
                "chain": "Unichain",
                "target": KELP_UNICHAIN_PEER,
                "event_name": "OwnershipTransferred",
                "block_number": block_number,
                "tx_hash": log["transactionHash"],
                "timestamp_utc": to_iso_utc(uni.eth.get_block(block_number)["timestamp"]),
                "details": {
                    "previous_owner": "0x" + log["topics"][1][-40:],
                    "new_owner": "0x" + log["topics"][2][-40:],
                },
            }
        )

    for log in blockscout_logs(UNICHAIN, KELP_UNICHAIN_PEER, EVENT_TOPICS["peer_set"], uni_start, uni_end):
        block_number = int(log["blockNumber"], 16)
        data = bytes.fromhex(log["data"][2:])
        changes.append(
            {
                "chain": "Unichain",
                "target": KELP_UNICHAIN_PEER,
                "event_name": "PeerSet",
                "block_number": block_number,
                "tx_hash": log["transactionHash"],
                "timestamp_utc": to_iso_utc(uni.eth.get_block(block_number)["timestamp"]),
                "details": {
                    "eid": int.from_bytes(data[:32], "big"),
                    "peer": "0x" + data[32:64][-20:].hex(),
                },
            }
        )

    changes.append(
        {
            "chain": "Unichain",
            "target": LZ_ENDPOINT_V2_UNICHAIN,
            "event_name": "EndpointWindowNote",
            "block_number": uni_start,
            "tx_hash": None,
            "timestamp_utc": None,
            "details": {
                "note": "Current send/receive library, delegate, executor, and DVN config are captured in route_matrix.json. Historical endpoint-global library/delegate event scanning was left out of the authoritative pipeline because the endpoint emits very high-volume global events.",
            },
        }
    )
    return sorted(changes, key=lambda row: (row["chain"], row["block_number"], row["event_name"]))


def main() -> None:
    ensure_artifact_dirs()

    eth_peer_events = scan_peer_events(ETHEREUM, KELP_ETH_ADAPTER)
    uni_peer_events = scan_peer_events(UNICHAIN, KELP_UNICHAIN_PEER)

    eth_w3 = get_web3(ETHEREUM)
    eth_adapter = eth_w3.eth.contract(
        address=eth_w3.to_checksum_address(KELP_ETH_ADAPTER),
        abi=ADAPTER_ABI,
    )
    uni_w3 = get_web3(UNICHAIN)
    uni_adapter = uni_w3.eth.contract(
        address=uni_w3.to_checksum_address(KELP_UNICHAIN_PEER),
        abi=ADAPTER_ABI,
    )

    relevant_eids = [30110, 30320]
    route_rows: list[dict[str, object]] = []
    for eid in relevant_eids:
        current = current_peer(eth_adapter, eid)
        if current is None:
            continue
        route = build_route_row(
            eth_w3,
            eth_adapter,
            KELP_ETH_ADAPTER,
            eid,
            "Ethereum",
            chain_name_from_eid(eid),
        )
        last_change = [row["block_number"] for row in eth_peer_events if int(row["eid"]) == eid]
        route["last_config_change_block"] = max(last_change) if last_change else None
        route_rows.append(route)

    uni_route = build_route_row(uni_w3, uni_adapter, KELP_UNICHAIN_PEER, 30101, "Unichain", "Ethereum")
    uni_last_change = [row["block_number"] for row in uni_peer_events if int(row["eid"]) == 30101]
    uni_route["last_config_change_block"] = max(uni_last_change) if uni_last_change else None
    route_rows.append(uni_route)

    config_changes = scan_config_changes()
    write_json(ROUTES_DIR / "route_matrix.json", route_rows)
    write_csv(ROUTES_DIR / "route_matrix.csv", route_rows)
    write_json(
        ROUTES_DIR / "config_changes.json",
        {
            "peer_events": {"ethereum": eth_peer_events, "unichain": uni_peer_events},
            "config_changes": config_changes,
        },
    )


if __name__ == "__main__":
    main()
