from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

from eth_abi import decode
from web3 import Web3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (
    ETHEREUM,
    EVENT_TOPICS,
    EXPLOIT_GUID,
    KELP_UNICHAIN_PEER,
    LZ_ENDPOINT_V2_UNICHAIN,
    PACKET_DIR,
    UNICHAIN,
    blockscout_get,
    ensure_artifact_dirs,
    get_logs_chunked,
    get_web3,
    to_iso_utc,
    write_json,
)


EXPLOIT_DECODE_PATH = PACKET_DIR / "exploit_decode.json"


@dataclass
class SourcePacket:
    tx_hash: str
    block_number: int
    timestamp: int
    timestamp_utc: str
    guid: str
    nonce: int
    src_eid: int
    dst_eid: int
    sender: str
    receiver: str
    payload_to: str
    payload_amount_raw: int
    payload_amount_dec: float
    payload_hash: str
    amount_sent_ld_raw: int
    amount_received_ld_raw: int
    amount_sent_ld_dec: float
    amount_received_ld_dec: float


def decode_packet_sent_log(log) -> dict[str, object]:
    payload, options, send_library = decode(["bytes", "bytes", "address"], bytes(log["data"]))
    header = payload
    message = header[113:]
    return {
        "version": header[0],
        "nonce": int.from_bytes(header[1:9], "big"),
        "src_eid": int.from_bytes(header[9:13], "big"),
        "sender": "0x" + header[13:45].hex(),
        "dst_eid": int.from_bytes(header[45:49], "big"),
        "receiver": "0x" + header[49:81].hex(),
        "guid": "0x" + header[81:113].hex(),
        "payload_to": "0x" + message[:32][-20:].hex(),
        "payload_amount_raw": int.from_bytes(message[32:40], "big"),
        "payload_hash": Web3.keccak(message).hex(),
        "send_library": send_library,
        "options_hex": "0x" + options.hex(),
    }


def find_matching_source_tx(guid: str) -> list[dict[str, object]]:
    payload = blockscout_get(
        UNICHAIN,
        {
            "module": "logs",
            "action": "getLogs",
            "address": KELP_UNICHAIN_PEER,
            "topic0": EVENT_TOPICS["oft_sent"],
            "topic1": guid,
            "topic0_1_opr": "and",
            "fromBlock": 1,
            "toBlock": "latest",
        },
    )
    results = payload.get("result") or []
    rows: list[dict[str, object]] = []
    for item in results:
        rows.append(
            {
                "tx_hash": item["transactionHash"],
                "block_number": int(item["blockNumber"], 16),
                "log_index": int(item["logIndex"], 16),
            }
        )
    return sorted(rows, key=lambda row: (row["block_number"], row["log_index"]))


def build_source_packet(w3, tx_hash: str) -> SourcePacket:
    receipt = w3.eth.get_transaction_receipt(tx_hash)
    block = w3.eth.get_block(receipt["blockNumber"])

    packet_log = None
    oft_log = None
    for log in receipt["logs"]:
        topic0 = "0x" + log["topics"][0].hex()
        if topic0 == EVENT_TOPICS["packet_sent"]:
            packet_log = log
        elif topic0 == EVENT_TOPICS["oft_sent"]:
            oft_log = log

    if packet_log is None or oft_log is None:
        raise RuntimeError(f"Missing PacketSent or OFTSent in source tx {tx_hash}")

    packet = decode_packet_sent_log(packet_log)
    dst_eid, amount_sent_ld_raw, amount_received_ld_raw = decode(
        ["uint32", "uint256", "uint256"],
        bytes(oft_log["data"]),
    )

    return SourcePacket(
        tx_hash=tx_hash,
        block_number=receipt["blockNumber"],
        timestamp=block["timestamp"],
        timestamp_utc=to_iso_utc(block["timestamp"]) or "",
        guid=packet["guid"],
        nonce=int(packet["nonce"]),
        src_eid=int(packet["src_eid"]),
        dst_eid=dst_eid,
        sender=str(packet["sender"]),
        receiver=str(packet["receiver"]),
        payload_to=str(packet["payload_to"]),
        payload_amount_raw=int(packet["payload_amount_raw"]),
        payload_amount_dec=int(packet["payload_amount_raw"]) / 1_000_000,
        payload_hash="0x" + str(packet["payload_hash"]),
        amount_sent_ld_raw=amount_sent_ld_raw,
        amount_received_ld_raw=amount_received_ld_raw,
        amount_sent_ld_dec=amount_sent_ld_raw / 1e18,
        amount_received_ld_dec=amount_received_ld_raw / 1e18,
    )


def build_nonce_neighborhood(w3, source_packet: SourcePacket) -> list[dict[str, object]]:
    packet_logs = get_logs_chunked(
        w3,
        {
            "address": w3.to_checksum_address(LZ_ENDPOINT_V2_UNICHAIN),
            "topics": [EVENT_TOPICS["packet_sent"]],
        },
        max(1, source_packet.block_number - 60_000),
        source_packet.block_number + 60_000,
        max_block_span=1_000,
    )

    seen: set[tuple[int, str]] = set()
    rows: list[dict[str, object]] = []
    for log in packet_logs:
        decoded = decode_packet_sent_log(log)
        if str(decoded["sender"]).lower() != source_packet.sender.lower():
            continue
        key = (int(decoded["nonce"]), str(decoded["guid"]))
        if key in seen:
            continue
        seen.add(key)
        block = w3.eth.get_block(log["blockNumber"])
        rows.append(
            {
                "nonce": int(decoded["nonce"]),
                "guid": str(decoded["guid"]),
                "tx_hash": "0x" + log["transactionHash"].hex(),
                "block_number": log["blockNumber"],
                "timestamp": block["timestamp"],
                "timestamp_utc": to_iso_utc(block["timestamp"]),
                "payload_to": decoded["payload_to"],
                "payload_amount_raw": int(decoded["payload_amount_raw"]),
                "payload_amount_dec": int(decoded["payload_amount_raw"]) / 1_000_000,
            }
        )
    return sorted(rows, key=lambda row: (row["nonce"], row["block_number"], row["tx_hash"]))


def main() -> None:
    ensure_artifact_dirs()
    if not EXPLOIT_DECODE_PATH.exists():
        raise FileNotFoundError(f"Missing exploit decode artifact: {EXPLOIT_DECODE_PATH}")

    exploit = json.loads(EXPLOIT_DECODE_PATH.read_text(encoding="utf-8"))
    exploit_guid = exploit["guid"]
    exploit_payload_hash = Web3.keccak(bytes.fromhex(exploit["message"]["payload_hex"][2:])).hex()

    matches = find_matching_source_tx(exploit_guid)
    if not matches:
        result = {
            "status": "source_event_missing",
            "guid": exploit_guid,
            "tx_matches": [],
            "source_packet": None,
            "comparisons": {},
            "nonce_neighborhood": [],
        }
        write_json(PACKET_DIR / "source_validation.json", result)
        canonical_packet = {
            "guid": exploit_guid,
            "src_eid": exploit["origin"]["src_eid"],
            "src_chain": exploit["origin"]["src_chain"],
            "sender": exploit["origin"]["sender_address"],
            "receiver": exploit["receiver"],
            "nonce": exploit["origin"]["nonce"],
            "payload_to": exploit["message"]["payload_to"],
            "payload_amount_raw": exploit["message"]["payload_amount_raw"],
            "payload_amount_dec": exploit["message"]["payload_amount_dec"],
            "tx_hash": exploit["tx_hash"],
            "block_number": exploit["block_number"],
            "timestamp": exploit["timestamp"],
            "message_validity_status": "source_event_missing",
            "matching_source_event": False,
            "source_tx_hash": None,
        }
        write_json(PACKET_DIR / "canonical_packet.json", canonical_packet)
        return

    w3 = get_web3(UNICHAIN)
    source_packet = build_source_packet(w3, matches[0]["tx_hash"])
    nonce_neighborhood = build_nonce_neighborhood(w3, source_packet)

    comparisons = {
        "guid_match": source_packet.guid.lower() == exploit_guid.lower() == EXPLOIT_GUID.lower(),
        "nonce_match": source_packet.nonce == exploit["origin"]["nonce"],
        "sender_match": source_packet.sender.lower() == exploit["origin"]["sender_bytes32"].lower(),
        "receiver_match": source_packet.receiver.lower()[-40:] == exploit["receiver"].lower()[-40:],
        "payload_hash_match": source_packet.payload_hash.lower() == exploit_payload_hash.lower(),
        "payload_to_match": source_packet.payload_to.lower() == exploit["message"]["payload_to"].lower(),
        "payload_amount_match": source_packet.payload_amount_raw == exploit["message"]["payload_amount_raw"],
        "source_precedes_destination": source_packet.timestamp <= exploit["timestamp"],
        "economic_debit_match": source_packet.amount_sent_ld_raw == exploit["message"]["payload_amount_raw"] * 10**12,
        "time_delta_seconds": source_packet.timestamp - exploit["timestamp"],
    }

    if comparisons["guid_match"] and comparisons["nonce_match"] and comparisons["sender_match"]:
        if (
            comparisons["payload_hash_match"]
            and comparisons["payload_to_match"]
            and comparisons["payload_amount_match"]
            and comparisons["source_precedes_destination"]
        ):
            status = "valid_source_event_present"
        else:
            status = "source_event_present_but_economically_invalid"
    else:
        status = "insufficient_evidence"

    result = {
        "status": status,
        "guid": exploit_guid,
        "tx_matches": matches,
        "source_packet": asdict(source_packet),
        "comparisons": comparisons,
        "nonce_neighborhood": nonce_neighborhood,
    }
    write_json(PACKET_DIR / "source_validation.json", result)

    canonical_packet = {
        "guid": exploit_guid,
        "src_eid": exploit["origin"]["src_eid"],
        "src_chain": exploit["origin"]["src_chain"],
        "sender": exploit["origin"]["sender_address"],
        "receiver": exploit["receiver"],
        "nonce": exploit["origin"]["nonce"],
        "payload_to": exploit["message"]["payload_to"],
        "payload_amount_raw": exploit["message"]["payload_amount_raw"],
        "payload_amount_dec": exploit["message"]["payload_amount_dec"],
        "tx_hash": exploit["tx_hash"],
        "block_number": exploit["block_number"],
        "timestamp": exploit["timestamp"],
        "message_validity_status": status,
        "matching_source_event": status != "source_event_missing",
        "source_tx_hash": source_packet.tx_hash,
        "source_timestamp": source_packet.timestamp,
        "source_timestamp_utc": source_packet.timestamp_utc,
    }
    write_json(PACKET_DIR / "canonical_packet.json", canonical_packet)


if __name__ == "__main__":
    main()
