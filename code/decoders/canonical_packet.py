from __future__ import annotations

import sys
from pathlib import Path

from eth_abi import decode

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (
    ENDPOINT_RECEIVE_ABI,
    ERC20_ABI,
    ETHEREUM,
    EVENT_TOPICS,
    EXPLOIT_BLOCK,
    EXPLOIT_GUID,
    EXPLOIT_TX_HASH,
    KELP_ETH_ADAPTER,
    LZ_ENDPOINT_V2_ETH,
    KELP_UNICHAIN_PEER,
    PACKET_DIR,
    RSETH_TOKEN,
    ensure_artifact_dirs,
    get_web3,
    to_iso_utc,
    write_json,
)


def decode_lz_message(message: bytes, shared_decimals: int) -> dict[str, object]:
    return {
        "payload_to": "0x" + message[:32][-20:].hex(),
        "payload_amount_raw": int.from_bytes(message[32:40], "big"),
        "payload_amount_dec": int.from_bytes(message[32:40], "big") / (10**shared_decimals),
        "payload_hex": "0x" + message.hex(),
    }


def build_event_table(receipt) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for index, log in enumerate(receipt["logs"]):
        topic0 = "0x" + log["topics"][0].hex()
        row: dict[str, object] = {
            "log_index": index,
            "address": log["address"],
            "topic0": topic0,
            "event_name": "unknown",
        }
        if topic0 == EVENT_TOPICS["packet_delivered"]:
            row["event_name"] = "PacketDelivered"
        elif topic0 == EVENT_TOPICS["oft_received"]:
            row["event_name"] = "OFTReceived"
        elif topic0 == EVENT_TOPICS["transfer"]:
            row["event_name"] = "Transfer"
            row["from_address"] = "0x" + log["topics"][1].hex()[-40:]
            row["to_address"] = "0x" + log["topics"][2].hex()[-40:]
            row["amount_raw"] = int(log["data"].hex(), 16)
            row["amount_dec"] = int(log["data"].hex(), 16) / 1e18
        rows.append(row)
    return rows


def main() -> None:
    ensure_artifact_dirs()

    w3 = get_web3(ETHEREUM)

    tx = w3.eth.get_transaction(EXPLOIT_TX_HASH)
    receipt = w3.eth.get_transaction_receipt(EXPLOIT_TX_HASH)
    block = w3.eth.get_block(receipt["blockNumber"])

    endpoint_contract = w3.eth.contract(
        address=w3.to_checksum_address(LZ_ENDPOINT_V2_ETH),
        abi=ENDPOINT_RECEIVE_ABI,
    )
    _, args = endpoint_contract.decode_function_input(tx["input"])

    adapter_contract = w3.eth.contract(
        address=w3.to_checksum_address(KELP_ETH_ADAPTER),
        abi=[
            {
                "name": "sharedDecimals",
                "type": "function",
                "stateMutability": "view",
                "inputs": [],
                "outputs": [{"type": "uint8"}],
            }
        ],
    )
    shared_decimals = adapter_contract.functions.sharedDecimals().call()

    token_contract = w3.eth.contract(
        address=w3.to_checksum_address(RSETH_TOKEN),
        abi=ERC20_ABI,
    )
    adapter_balance_before = token_contract.functions.balanceOf(
        w3.to_checksum_address(KELP_ETH_ADAPTER)
    ).call(block_identifier=receipt["blockNumber"] - 1)
    adapter_balance_after = token_contract.functions.balanceOf(
        w3.to_checksum_address(KELP_ETH_ADAPTER)
    ).call(block_identifier=receipt["blockNumber"])

    message_details = decode_lz_message(args["_message"], shared_decimals)
    event_table = build_event_table(receipt)
    transfer_rows = [row for row in event_table if row["event_name"] == "Transfer"]
    transferred_raw = sum(int(row["amount_raw"]) for row in transfer_rows)

    payload = {
        "tx_hash": EXPLOIT_TX_HASH,
        "block_number": receipt["blockNumber"],
        "timestamp": block["timestamp"],
        "timestamp_utc": to_iso_utc(block["timestamp"]),
        "origin": {
            "src_eid": args["_origin"]["srcEid"],
            "src_chain": "Unichain",
            "sender_bytes32": "0x" + args["_origin"]["sender"].hex(),
            "sender_address": "0x" + args["_origin"]["sender"].hex()[-40:],
            "nonce": args["_origin"]["nonce"],
        },
        "receiver": args["_receiver"],
        "guid": "0x" + args["_guid"].hex(),
        "message": message_details,
        "event_table": event_table,
        "reconciliation": {
            "expected_guid": EXPLOIT_GUID,
            "expected_block": EXPLOIT_BLOCK,
            "expected_receiver": KELP_ETH_ADAPTER,
            "expected_sender": KELP_UNICHAIN_PEER,
            "adapter_balance_before_raw": adapter_balance_before,
            "adapter_balance_after_raw": adapter_balance_after,
            "adapter_balance_delta_raw": adapter_balance_after - adapter_balance_before,
            "adapter_balance_delta_dec": (adapter_balance_after - adapter_balance_before) / 1e18,
            "token_transfer_sum_raw": transferred_raw,
            "token_transfer_sum_dec": transferred_raw / 1e18,
        },
    }

    write_json(PACKET_DIR / "exploit_decode.json", payload)


if __name__ == "__main__":
    main()
