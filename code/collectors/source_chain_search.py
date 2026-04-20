"""
Search for source chain events matching the exploit packet.
Verifies whether a legitimate burn/debit occurred on the source chain.
"""
import json
from web3 import Web3
from typing import Optional

# From exploit tx decode
EXPLOIT_PACKET = {
    "src_eid": 30320,  # Unichain
    "sender": "0xc3eACf0612346366Db554C991D7858716db09f58",
    "nonce": None,  # To be extracted from exploit tx
    "guid": None,   # To be extracted from exploit tx
}

# LayerZero event signatures
PACKET_SENT_TOPIC = Web3.keccak(text="PacketSent(bytes,bytes,address)").hex()
OFT_SENT_TOPIC = Web3.keccak(text="OFTSent(bytes32,uint32,address,uint256,uint256)").hex()

# Known Unichain RPCs (if available)
UNICHAIN_RPCS = [
    "https://mainnet.unichain.org",
    "https://unichain-mainnet.g.alchemy.com/v2/demo",
]


def search_source_packet(
    w3: Web3,
    endpoint_addr: str,
    sender: str,
    nonce: int,
    guid: str,
    block_range: tuple = None
) -> dict:
    """Search for PacketSent event matching the exploit packet."""

    result = {
        "search_params": {
            "sender": sender,
            "nonce": nonce,
            "guid": guid
        },
        "found": False,
        "events": []
    }

    # Search for PacketSent events from the sender
    try:
        # Default to last 10000 blocks if no range specified
        if block_range is None:
            latest = w3.eth.block_number
            block_range = (latest - 10000, latest)

        logs = w3.eth.get_logs({
            "address": endpoint_addr,
            "topics": [PACKET_SENT_TOPIC],
            "fromBlock": block_range[0],
            "toBlock": block_range[1]
        })

        for log in logs:
            # Decode and check if matches our packet
            event_data = {
                "tx_hash": log["transactionHash"].hex(),
                "block": log["blockNumber"],
                "log_index": log["logIndex"],
                "data_hex": log["data"].hex()
            }
            result["events"].append(event_data)

            # Check for GUID match
            if guid and guid.lower() in log["data"].hex().lower():
                result["found"] = True
                result["matching_event"] = event_data

    except Exception as e:
        result["error"] = str(e)

    return result


def search_oft_burn(
    w3: Web3,
    oft_addr: str,
    expected_amount: int,
    block_range: tuple = None
) -> dict:
    """Search for OFT burn/debit events that would justify the mint."""

    result = {
        "search_params": {
            "oft_addr": oft_addr,
            "expected_amount": expected_amount
        },
        "found": False,
        "events": []
    }

    # Search for OFTSent events
    try:
        if block_range is None:
            latest = w3.eth.block_number
            block_range = (latest - 10000, latest)

        logs = w3.eth.get_logs({
            "address": oft_addr,
            "topics": [OFT_SENT_TOPIC],
            "fromBlock": block_range[0],
            "toBlock": block_range[1]
        })

        for log in logs:
            event_data = {
                "tx_hash": log["transactionHash"].hex(),
                "block": log["blockNumber"],
                "data_hex": log["data"].hex()
            }
            result["events"].append(event_data)

    except Exception as e:
        result["error"] = str(e)

    return result


def search_nonce_neighborhood(
    w3: Web3,
    endpoint_addr: str,
    sender: str,
    target_nonce: int,
    window: int = 10
) -> list:
    """Get packets in the nonce neighborhood to detect anomalies."""

    # This would require indexing or archive node access
    # For now, return placeholder
    return {
        "target_nonce": target_nonce,
        "window": window,
        "note": "Requires archive node or indexer for full nonce scan"
    }


def classify_packet_status(
    source_packet_found: bool,
    burn_event_found: bool,
    amounts_match: bool
) -> str:
    """Classify the packet based on source chain evidence."""

    if not source_packet_found:
        return "source_event_missing"

    if source_packet_found and not burn_event_found:
        return "source_event_present_but_no_burn"

    if source_packet_found and burn_event_found and not amounts_match:
        return "source_event_present_but_economically_invalid"

    if source_packet_found and burn_event_found and amounts_match:
        return "valid_source_event_present"

    return "insufficient_evidence"


def main():
    import os

    print("=== Source Chain Packet Search ===\n")

    # Load exploit tx decode if available
    exploit_data = None
    exploit_file = "artifacts/packet/exploit_tx_decoded.json"
    if os.path.exists(exploit_file):
        with open(exploit_file) as f:
            exploit_data = json.load(f)
        print(f"Loaded exploit data from {exploit_file}")
        print(f"  Source EID: {exploit_data['origin']['srcEid']}")
        print(f"  Sender: {exploit_data['origin']['sender']}")
        print(f"  Nonce: {exploit_data['origin']['nonce']}")
        print(f"  GUID: {exploit_data['guid']}")
        print()

    # Try to connect to Unichain
    w3 = None
    for rpc in UNICHAIN_RPCS:
        try:
            test_w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 5}))
            if test_w3.is_connected():
                w3 = test_w3
                print(f"Connected to Unichain via {rpc}")
                break
        except:
            continue

    if w3 is None:
        print("Could not connect to Unichain RPC")
        print("Source chain search requires Unichain archive access")
        print("\nAlternative approaches:")
        print("  1. Use LayerZero Scan API to query packet history")
        print("  2. Use Dune/Flipside for indexed Unichain data")
        print("  3. Request archive access from Unichain team")

        # Save partial result
        result = {
            "status": "source_chain_unreachable",
            "src_eid": 30320,
            "chain_name": "unichain",
            "exploit_data": exploit_data,
            "recommendation": "Use LayerZero Scan or indexer to verify source packet"
        }
    else:
        # Perform search
        endpoint = "0x1a44076050125825900e736c501f859c50fE728c"

        if exploit_data:
            packet_search = search_source_packet(
                w3, endpoint,
                exploit_data["origin"]["sender"],
                exploit_data["origin"]["nonce"],
                exploit_data["guid"]
            )

            result = {
                "status": classify_packet_status(
                    packet_search["found"],
                    False,  # burn search TBD
                    False
                ),
                "packet_search": packet_search,
                "exploit_data": exploit_data
            }
        else:
            result = {"status": "no_exploit_data", "note": "Run exploit_tx_decoder.py first"}

    # Save results
    os.makedirs("artifacts/packet", exist_ok=True)
    with open("artifacts/packet/source_search.json", "w") as f:
        json.dump(result, f, indent=2, default=str)

    print(f"\nSaved to artifacts/packet/source_search.json")


if __name__ == "__main__":
    main()
