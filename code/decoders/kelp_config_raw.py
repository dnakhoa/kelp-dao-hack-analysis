#!/usr/bin/env python3
"""
Extract Kelp config using raw eth_call with known function selectors.
"""

import json
import os
from web3 import Web3

ETH_RPCS = [
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
]

RSETH_ADAPTER = "0x09C46AD4Bac4e64310cBBCe673c7Cbe824d39156"
LZ_ENDPOINT_V2 = "0x1a44076050125825900e736c501f859c50fE728c"

# Function selectors (4 bytes)
SELECTORS = {
    "owner()": "0x8da5cb5b",
    "token()": "0xfc0c546a",
    "endpoint()": "0x5e280f11",
    "oApp()": "0x52ae2879",
    "peers(uint32)": "0xbb0b6a53",  # peers(eid)
    "isPeer(uint32,bytes32)": "0x1f5e1334",
    "delegate()": "0xc89e4361",
    "oAppVersion()": "0x17442b70",
}

# Known EIDs to check
EIDS = {
    30102: "BSC",
    30106: "Avalanche",
    30109: "Polygon",
    30110: "Arbitrum",
    30111: "Optimism",
    30184: "Base",
    30320: "Sei",
    30332: "Scroll",
}


def call_contract(w3, to, data):
    """Make raw eth_call."""
    try:
        result = w3.eth.call({'to': Web3.to_checksum_address(to), 'data': data})
        return result.hex() if result else None
    except Exception as e:
        return f"error: {e}"


def bytes32_to_address(hex_str):
    """Extract address from bytes32."""
    if hex_str and len(hex_str) >= 66:
        return "0x" + hex_str[-40:]
    return None


def main():
    print("=== Kelp rsETH OFT Adapter - Raw Query ===\n")

    w3 = None
    for rpc in ETH_RPCS:
        try:
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 15}))
            if w3.is_connected():
                print(f"Connected: {rpc}")
                break
        except:
            continue

    if not w3:
        print("Failed to connect")
        return

    print(f"Block: {w3.eth.block_number}\n")

    result = {"adapter": RSETH_ADAPTER, "queries": {}}

    # Basic queries
    print("--- Basic Info ---")
    for name, selector in SELECTORS.items():
        if "(" in name and name.split("(")[1] != ")":
            continue  # Skip parameterized functions

        res = call_contract(w3, RSETH_ADAPTER, selector)
        print(f"{name}: {res}")
        result["queries"][name] = res

        if name == "owner()" and res and not res.startswith("error"):
            print(f"  -> {bytes32_to_address(res)}")
        if name == "endpoint()" and res and not res.startswith("error"):
            print(f"  -> {bytes32_to_address(res)}")
        if name == "token()" and res and not res.startswith("error"):
            print(f"  -> {bytes32_to_address(res)}")

    # Query peers for each EID
    print("\n--- Peer Configurations ---")
    result["peers"] = {}

    for eid, name in EIDS.items():
        # peers(uint32) - encode eid as uint32 (32 bytes padded)
        eid_hex = hex(eid)[2:].zfill(64)
        data = SELECTORS["peers(uint32)"] + eid_hex

        res = call_contract(w3, RSETH_ADAPTER, data)

        if res and not res.startswith("error") and res != "0x" + "00" * 32:
            peer_addr = bytes32_to_address(res)
            print(f"EID {eid} ({name}): {peer_addr}")
            print(f"  bytes32: {res}")
            result["peers"][str(eid)] = {
                "name": name,
                "peer_bytes32": res,
                "peer_address": peer_addr
            }

    # Check if Sei peer exists
    sei_eid = 30320
    print(f"\n--- Sei (EID {sei_eid}) Analysis ---")

    if str(sei_eid) in result["peers"]:
        sei_peer = result["peers"][str(sei_eid)]
        print(f"⚠️  Sei peer IS configured: {sei_peer['peer_address']}")
        print(f"   This matches the sender in the forged packet!")
    else:
        print(f"No Sei peer configured")

        # But wait - the exploit worked, so let's check what the packet claimed
        print(f"\nPacket claimed sender: 0xc3eacf0612346366db554c991d7858716db09f58")
        print("If no peer is configured, how did lzReceive accept it?")
        print("Possible: peer was set, then removed after exploit")

    # Query endpoint for receive library config
    print("\n--- LayerZero Endpoint Config ---")

    # getReceiveLibrary(address,uint32,uint32) = 0x5765a4eb
    # But we need the MessageLib registry approach

    # Let's check the SendLib302 address we found
    send_lib = "0xbB2Ea70C9E858123480642Cf96acbcCE1372dCe1"
    print(f"Send Library (from earlier): {send_lib}")

    # Save
    os.makedirs("artifacts/config", exist_ok=True)
    with open("artifacts/config/kelp_adapter_raw.json", "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nSaved to artifacts/config/kelp_adapter_raw.json")

    # Summary
    print("\n" + "=" * 50)
    print("SUMMARY")
    print("=" * 50)
    print(f"Adapter: {RSETH_ADAPTER}")
    print(f"Peers found: {len(result['peers'])}")
    for eid, info in result["peers"].items():
        print(f"  - {info['name']} (EID {eid}): {info['peer_address']}")


if __name__ == "__main__":
    main()
