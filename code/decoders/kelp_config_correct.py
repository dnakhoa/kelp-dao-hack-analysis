#!/usr/bin/env python3
"""
Extract Kelp rsETH OFT Adapter configuration from the CORRECT address.
"""

import json
import os
from web3 import Web3

ETH_RPCS = [
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
]

# CORRECT adapter address (from exploit tx receiver)
RSETH_ADAPTER = "0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3"
LZ_ENDPOINT_V2 = "0x1a44076050125825900e736c501f859c50fE728c"

# OFT Adapter ABI (minimal)
OFT_ABI = [
    {"inputs": [], "name": "owner", "outputs": [{"type": "address"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "token", "outputs": [{"type": "address"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "endpoint", "outputs": [{"type": "address"}], "stateMutability": "view", "type": "function"},
    {"inputs": [{"name": "eid", "type": "uint32"}], "name": "peers", "outputs": [{"type": "bytes32"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "delegate", "outputs": [{"type": "address"}], "stateMutability": "view", "type": "function"},
    {"inputs": [], "name": "oAppVersion", "outputs": [{"type": "uint64"}, {"type": "uint64"}], "stateMutability": "view", "type": "function"},
]

# Endpoint ABI for config queries
ENDPOINT_ABI = [
    {"inputs": [{"name": "_oapp", "type": "address"}, {"name": "_eid", "type": "uint32"}], "name": "getReceiveLibrary", "outputs": [{"type": "address"}, {"type": "bool"}], "stateMutability": "view", "type": "function"},
    {"inputs": [{"name": "_sender", "type": "address"}, {"name": "_eid", "type": "uint32"}], "name": "getSendLibrary", "outputs": [{"type": "address"}], "stateMutability": "view", "type": "function"},
    {"inputs": [{"name": "_oapp", "type": "address"}, {"name": "_lib", "type": "address"}, {"name": "_eid", "type": "uint32"}, {"name": "_configType", "type": "uint32"}], "name": "getConfig", "outputs": [{"type": "bytes"}], "stateMutability": "view", "type": "function"},
]

# Known EIDs
EIDS = {
    30101: "Ethereum",
    30102: "BSC",
    30106: "Avalanche",
    30109: "Polygon",
    30110: "Arbitrum",
    30111: "Optimism",
    30184: "Base",
    30320: "Sei",
    30332: "Scroll",
}


def bytes32_to_address(b32):
    """Convert bytes32 to address."""
    if isinstance(b32, bytes):
        return "0x" + b32[-20:].hex()
    return None


def main():
    print("=== Kelp rsETH OFT Adapter Configuration ===\n")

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

    adapter = w3.eth.contract(
        address=Web3.to_checksum_address(RSETH_ADAPTER),
        abi=OFT_ABI
    )

    result = {
        "adapter_address": RSETH_ADAPTER,
        "basic_info": {},
        "peers": {},
        "libraries": {},
    }

    # Basic info
    print("--- Basic Info ---")
    try:
        owner = adapter.functions.owner().call()
        print(f"Owner: {owner}")
        result["basic_info"]["owner"] = owner
    except Exception as e:
        print(f"Owner: error - {e}")

    try:
        token = adapter.functions.token().call()
        print(f"Token (rsETH): {token}")
        result["basic_info"]["token"] = token
    except Exception as e:
        print(f"Token: error - {e}")

    try:
        endpoint = adapter.functions.endpoint().call()
        print(f"Endpoint: {endpoint}")
        result["basic_info"]["endpoint"] = endpoint
    except Exception as e:
        print(f"Endpoint: error - {e}")

    try:
        delegate = adapter.functions.delegate().call()
        print(f"Delegate: {delegate}")
        result["basic_info"]["delegate"] = delegate
    except Exception as e:
        print(f"Delegate: error - {e}")

    try:
        version = adapter.functions.oAppVersion().call()
        print(f"oApp Version: {version}")
        result["basic_info"]["oAppVersion"] = list(version)
    except Exception as e:
        print(f"oApp Version: error - {e}")

    # Query peers
    print("\n--- Peer Configurations ---")
    for eid, name in EIDS.items():
        try:
            peer = adapter.functions.peers(eid).call()
            if peer != b'\x00' * 32:
                peer_addr = bytes32_to_address(peer)
                print(f"EID {eid} ({name}): {peer_addr}")
                print(f"  bytes32: 0x{peer.hex()}")
                result["peers"][str(eid)] = {
                    "name": name,
                    "peer_bytes32": "0x" + peer.hex(),
                    "peer_address": peer_addr
                }
        except Exception as e:
            pass

    # Query libraries via endpoint
    print("\n--- Library Configuration ---")
    try:
        endpoint_contract = w3.eth.contract(
            address=Web3.to_checksum_address(LZ_ENDPOINT_V2),
            abi=ENDPOINT_ABI
        )

        for eid, name in EIDS.items():
            if str(eid) in result["peers"] or eid == 30320:  # Check configured peers + Sei
                try:
                    recv_lib, is_default = endpoint_contract.functions.getReceiveLibrary(
                        Web3.to_checksum_address(RSETH_ADAPTER), eid
                    ).call()
                    send_lib = endpoint_contract.functions.getSendLibrary(
                        Web3.to_checksum_address(RSETH_ADAPTER), eid
                    ).call()

                    print(f"\nEID {eid} ({name}):")
                    print(f"  Receive Library: {recv_lib} (default: {is_default})")
                    print(f"  Send Library: {send_lib}")

                    result["libraries"][str(eid)] = {
                        "name": name,
                        "receive_library": recv_lib,
                        "receive_is_default": is_default,
                        "send_library": send_lib
                    }

                    # Get ULN config (config type 2 = ULN)
                    try:
                        uln_config = endpoint_contract.functions.getConfig(
                            Web3.to_checksum_address(RSETH_ADAPTER),
                            recv_lib,
                            eid,
                            2  # CONFIG_TYPE_ULN
                        ).call()
                        print(f"  ULN Config: 0x{uln_config.hex()}")

                        # Decode ULN config
                        # struct UlnConfig {
                        #   uint64 confirmations;
                        #   uint8 requiredDVNCount;
                        #   uint8 optionalDVNCount;
                        #   uint8 optionalDVNThreshold;
                        #   address[] requiredDVNs;
                        #   address[] optionalDVNs;
                        # }
                        if len(uln_config) >= 32:
                            confirmations = int.from_bytes(uln_config[0:8], 'big')
                            req_count = uln_config[8]
                            opt_count = uln_config[9]
                            opt_threshold = uln_config[10]
                            print(f"    Confirmations: {confirmations}")
                            print(f"    Required DVN count: {req_count}")
                            print(f"    Optional DVN count: {opt_count}")
                            print(f"    Optional threshold: {opt_threshold}")

                    except Exception as e:
                        print(f"  ULN Config: error - {e}")

                except Exception as e:
                    print(f"EID {eid} ({name}): error - {e}")

    except Exception as e:
        print(f"Endpoint query error: {e}")

    # Sei-specific analysis
    print("\n" + "=" * 60)
    print("=== SEI (EID 30320) ANALYSIS ===")
    print("=" * 60)

    sei_eid = 30320
    if str(sei_eid) in result["peers"]:
        sei_peer = result["peers"][str(sei_eid)]
        print(f"\n✓ Sei peer IS configured!")
        print(f"  Peer address: {sei_peer['peer_address']}")
        print(f"  Peer bytes32: {sei_peer['peer_bytes32']}")

        # Compare with forged packet sender
        forged_sender = "0xc3eacf0612346366db554c991d7858716db09f58"
        if sei_peer['peer_address'].lower() == forged_sender.lower():
            print(f"\n⚠️  CRITICAL: Peer matches forged packet sender!")
            print(f"   The adapter trusts messages from {forged_sender}")
            print(f"   But this address has NO CONTRACT on Sei chain!")
        else:
            print(f"\n  Forged sender was: {forged_sender}")
            print(f"  Configured peer is different")
    else:
        print(f"\n✗ No Sei peer currently configured")
        print(f"  Peer may have been removed after the exploit")

    # Save results
    os.makedirs("artifacts/config", exist_ok=True)
    with open("artifacts/config/kelp_adapter_correct.json", "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nSaved to artifacts/config/kelp_adapter_correct.json")

    # Summary
    print("\n" + "=" * 60)
    print("CONFIGURATION SUMMARY")
    print("=" * 60)
    print(f"Adapter: {RSETH_ADAPTER}")
    print(f"Token: {result['basic_info'].get('token', 'unknown')}")
    print(f"Owner: {result['basic_info'].get('owner', 'unknown')}")
    print(f"Configured peers: {len(result['peers'])}")
    for eid, info in result["peers"].items():
        print(f"  - {info['name']} (EID {eid}): {info['peer_address']}")


if __name__ == "__main__":
    main()
