#!/usr/bin/env python3
"""
Verify if a legitimate PacketSent event exists on Sei chain for the exploit.
This checks if the attacker actually sent a cross-chain message or if the packet was forged.
"""

import json
import os
import time
from web3 import Web3

# Sei EVM RPC endpoints
SEI_RPC_LIST = [
    "https://evm-rpc.sei-apis.com",
    "https://sei-evm.drpc.org",
]

# LayerZero Endpoint V2 on Sei
SEI_ENDPOINT_V2 = "0x1a44076050125825900e736c501f859c50fE728c"

# From decoded exploit tx
EXPLOIT_GUID = "0x3f4510d855cf3a805fec59daafae640d290749b7bf1e5450f91b5fb0018b3b4e"
EXPLOIT_NONCE = 308
SRC_EID = 30320  # Sei
DST_EID = 30101  # Ethereum
SENDER_BYTES32 = "0x000000000000000000000000c3eacf0612346366db554c991d7858716db09f58"

# PacketSent event signature
# event PacketSent(bytes encodedPayload, bytes options, address sendLibrary)
PACKET_SENT_TOPIC = Web3.keccak(text="PacketSent(bytes,bytes,address)").hex()

# Also check for OFTSent from the adapter
# event OFTSent(bytes32 indexed guid, uint32 dstEid, address indexed from, uint256 amountSentLD, uint256 amountReceivedLD)
OFT_SENT_TOPIC = Web3.keccak(text="OFTSent(bytes32,uint32,address,uint256,uint256)").hex()


def get_web3_with_retry():
    """Try multiple RPCs to get a working connection."""
    for rpc in SEI_RPC_LIST:
        try:
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 30}))
            if w3.is_connected():
                print(f"Connected to {rpc}")
                return w3
        except Exception as e:
            print(f"Failed to connect to {rpc}: {e}")
    raise Exception("All Sei RPCs failed")


def search_packet_sent_events(w3, from_block, to_block, chunk_size=2000):
    """Search for PacketSent events in block range."""
    events = []

    current = from_block
    while current <= to_block:
        end = min(current + chunk_size - 1, to_block)
        print(f"  Scanning blocks {current} to {end}...")

        for attempt in range(3):
            try:
                logs = w3.eth.get_logs({
                    'address': SEI_ENDPOINT_V2,
                    'topics': [PACKET_SENT_TOPIC],
                    'fromBlock': current,
                    'toBlock': end
                })
                events.extend(logs)
                break
            except Exception as e:
                if attempt < 2:
                    print(f"    Retry {attempt + 1}: {e}")
                    time.sleep(2 ** attempt)
                else:
                    print(f"    Failed chunk: {e}")

        current = end + 1
        time.sleep(0.5)  # Rate limit

    return events


def search_oft_sent_events(w3, adapter_address, from_block, to_block, chunk_size=2000):
    """Search for OFTSent events from the adapter."""
    events = []

    # Convert to checksum address
    adapter_address = Web3.to_checksum_address(adapter_address)

    current = from_block
    while current <= to_block:
        end = min(current + chunk_size - 1, to_block)
        print(f"  Scanning blocks {current} to {end}...")

        for attempt in range(3):
            try:
                logs = w3.eth.get_logs({
                    'address': adapter_address,
                    'topics': [OFT_SENT_TOPIC],
                    'fromBlock': current,
                    'toBlock': end
                })
                events.extend(logs)
                break
            except Exception as e:
                if attempt < 2:
                    print(f"    Retry {attempt + 1}: {e}")
                    time.sleep(2 ** attempt)
                else:
                    print(f"    Failed chunk: {e}")

        current = end + 1
        time.sleep(0.5)

    return events


def decode_packet_header(encoded_payload):
    """
    Decode LayerZero packet header.
    Format: version(1) + nonce(8) + srcEid(4) + sender(32) + dstEid(4) + receiver(32) + guid(32) + message(...)
    """
    if len(encoded_payload) < 113:  # Minimum header size
        return None

    return {
        'version': encoded_payload[0],
        'nonce': int.from_bytes(encoded_payload[1:9], 'big'),
        'srcEid': int.from_bytes(encoded_payload[9:13], 'big'),
        'sender': '0x' + encoded_payload[13:45].hex(),
        'dstEid': int.from_bytes(encoded_payload[45:49], 'big'),
        'receiver': '0x' + encoded_payload[49:81].hex(),
        'guid': '0x' + encoded_payload[81:113].hex(),
        'message': encoded_payload[113:] if len(encoded_payload) > 113 else b''
    }


def main():
    print("=== Sei Source Event Verification ===\n")

    # Load exploit tx data
    exploit_data_path = "artifacts/packet/exploit_tx_decoded.json"
    if os.path.exists(exploit_data_path):
        with open(exploit_data_path) as f:
            exploit_data = json.load(f)
        print(f"Loaded exploit data: GUID={exploit_data['guid'][:18]}...")
    else:
        print("Warning: No exploit data found, using hardcoded values")
        exploit_data = {
            'guid': EXPLOIT_GUID,
            'origin': {'nonce': EXPLOIT_NONCE, 'sender': SENDER_BYTES32}
        }

    w3 = get_web3_with_retry()

    # Get current block
    current_block = w3.eth.block_number
    print(f"Current Sei block: {current_block}")

    # The exploit happened around April 2025
    # We need to estimate the block range
    # Sei has ~400ms block time, so ~216000 blocks/day

    # Search a reasonable range around the exploit time
    # Let's search the last 500k blocks (~2.3 days) as a starting point
    search_range = 500000
    from_block = max(1, current_block - search_range)

    print(f"\nSearching for PacketSent events from block {from_block} to {current_block}")
    print("This may take a while...\n")

    # Extract sender address from bytes32
    sender_addr = "0x" + SENDER_BYTES32[-40:]
    print(f"Looking for packets from sender: {sender_addr}")
    print(f"Expected GUID: {exploit_data['guid']}")
    print(f"Expected nonce: {exploit_data['origin']['nonce']}\n")

    # First, let's check if the sender contract even exists on Sei
    print("--- Checking sender contract on Sei ---")
    code = w3.eth.get_code(Web3.to_checksum_address(sender_addr))
    if code == b'' or code == b'0x':
        print(f"⚠️  NO CONTRACT at {sender_addr} on Sei!")
        print("This suggests the packet may have been forged - the sender doesn't exist.\n")
        sender_exists = False
    else:
        print(f"✓ Contract exists at {sender_addr} ({len(code)} bytes)")
        sender_exists = True

    # Search for OFTSent events from the alleged sender
    print("\n--- Searching for OFTSent events ---")
    oft_events = search_oft_sent_events(w3, sender_addr, from_block, current_block)
    print(f"Found {len(oft_events)} OFTSent events")

    # Check if any match our GUID
    matching_oft = None
    for evt in oft_events:
        if len(evt['topics']) > 1:
            guid = '0x' + evt['topics'][1].hex()
            if guid.lower() == exploit_data['guid'].lower():
                matching_oft = evt
                break

    if matching_oft:
        print(f"✓ Found matching OFTSent event in tx {matching_oft['transactionHash'].hex()}")
    else:
        print("✗ No OFTSent event found with matching GUID")

    # Search for PacketSent events
    print("\n--- Searching for PacketSent events ---")
    # This is expensive, so let's limit the search
    limited_range = min(100000, search_range)
    packet_events = search_packet_sent_events(w3, current_block - limited_range, current_block)
    print(f"Found {len(packet_events)} PacketSent events in last {limited_range} blocks")

    # Decode and check for matching packets
    matching_packet = None
    for evt in packet_events:
        try:
            # Decode the encoded payload from event data
            # The first 32 bytes are offset, next 32 are length, then data
            data = evt['data']
            if len(data) > 64:
                # ABI encoded bytes
                payload_offset = int.from_bytes(bytes.fromhex(data[2:66]), 'big')
                payload_len = int.from_bytes(bytes.fromhex(data[66:130]), 'big')
                payload = bytes.fromhex(data[130:130 + payload_len * 2])

                header = decode_packet_header(payload)
                if header and header['guid'].lower() == exploit_data['guid'].lower():
                    matching_packet = {
                        'event': evt,
                        'header': header
                    }
                    break
        except Exception as e:
            continue

    if matching_packet:
        print(f"✓ Found matching PacketSent event!")
        print(f"  TX: {matching_packet['event']['transactionHash'].hex()}")
        print(f"  Block: {matching_packet['event']['blockNumber']}")
    else:
        print("✗ No PacketSent event found with matching GUID")

    # Summary
    print("\n" + "=" * 50)
    print("=== VERIFICATION SUMMARY ===")
    print("=" * 50)

    result = {
        "guid": exploit_data['guid'],
        "nonce": exploit_data['origin']['nonce'],
        "sender_bytes32": SENDER_BYTES32,
        "sender_address": sender_addr,
        "sender_contract_exists": sender_exists,
        "oft_sent_event_found": matching_oft is not None,
        "packet_sent_event_found": matching_packet is not None,
        "blocks_searched": limited_range,
        "verification_result": "UNKNOWN"
    }

    if not sender_exists:
        print("\n⚠️  CRITICAL: Sender contract does not exist on Sei!")
        print("The LayerZero packet claims to be from a non-existent contract.")
        print("This strongly suggests the packet was FORGED by compromised DVNs.")
        result["verification_result"] = "LIKELY_FORGED"
    elif matching_packet:
        print("\n✓ Legitimate packet found on source chain")
        result["verification_result"] = "LEGITIMATE"
    else:
        print("\n⚠️  No matching source event found in searched range")
        print("This could mean:")
        print("  1. The packet was forged (no source event exists)")
        print("  2. The event is outside our search range")
        print("  3. RPC limitations prevented finding it")
        result["verification_result"] = "NOT_FOUND"

    # Save results
    os.makedirs("artifacts/packet", exist_ok=True)
    with open("artifacts/packet/source_verification.json", "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nSaved to artifacts/packet/source_verification.json")


if __name__ == "__main__":
    main()
