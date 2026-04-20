#!/usr/bin/env python3
"""
Extract Kelp's LayerZero route configuration from rsETH OFT Adapter.
This reveals the peer addresses, DVN settings, and security configuration.
"""

import json
import os
from web3 import Web3

# Ethereum RPC options
ETH_RPCS = [
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
    "https://rpc.ankr.com/eth",
    "https://eth.llamarpc.com",
]

# rsETH OFT Adapter on Ethereum (from exploit tx)
RSETH_ADAPTER = "0x09C46AD4Bac4e64310cBBCe673c7Cbe824d39156"

# LayerZero Endpoint V2 on Ethereum
LZ_ENDPOINT_V2 = "0x1a44076050125825900e736c501f859c50fE728c"

# Known EIDs
EIDS = {
    30101: "Ethereum",
    30102: "BSC",
    30106: "Avalanche",
    30109: "Polygon",
    30110: "Arbitrum",
    30111: "Optimism",
    30112: "Fantom",
    30184: "Base",
    30320: "Sei",
    30332: "Scroll",
}

# OFT Adapter ABI (relevant functions)
OFT_ADAPTER_ABI = [
    {
        "inputs": [{"name": "_eid", "type": "uint32"}],
        "name": "peers",
        "outputs": [{"name": "", "type": "bytes32"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "owner",
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "endpoint",
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [],
        "name": "token",
        "outputs": [{"name": "", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [{"name": "_eid", "type": "uint32"}],
        "name": "isPeer",
        "outputs": [{"name": "", "type": "bool"}],
        "stateMutability": "view",
        "type": "function"
    },
]

# LayerZero Endpoint ABI for config
LZ_ENDPOINT_ABI = [
    {
        "inputs": [
            {"name": "_oapp", "type": "address"},
            {"name": "_lib", "type": "address"},
            {"name": "_eid", "type": "uint32"},
            {"name": "_configType", "type": "uint32"}
        ],
        "name": "getConfig",
        "outputs": [{"name": "", "type": "bytes"}],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_oapp", "type": "address"},
            {"name": "_eid", "type": "uint32"},
            {"name": "_msgType", "type": "uint32"}
        ],
        "name": "getReceiveLibrary",
        "outputs": [
            {"name": "lib", "type": "address"},
            {"name": "isDefault", "type": "bool"}
        ],
        "stateMutability": "view",
        "type": "function"
    },
    {
        "inputs": [
            {"name": "_sender", "type": "address"},
            {"name": "_eid", "type": "uint32"}
        ],
        "name": "getSendLibrary",
        "outputs": [{"name": "lib", "type": "address"}],
        "stateMutability": "view",
        "type": "function"
    },
]

# ULN302 config types
CONFIG_TYPE_ULN = 2  # UlnConfig
CONFIG_TYPE_EXECUTOR = 1  # Executor config


def bytes32_to_address(b32):
    """Convert bytes32 to address (last 20 bytes)."""
    if isinstance(b32, str):
        b32 = bytes.fromhex(b32.replace("0x", ""))
    return "0x" + b32[-20:].hex()


def decode_uln_config(config_bytes):
    """
    Decode ULN config bytes.
    struct UlnConfig {
        uint64 confirmations;
        uint8 requiredDVNCount;
        uint8 optionalDVNCount;
        uint8 optionalDVNThreshold;
        address[] requiredDVNs;
        address[] optionalDVNs;
    }
    """
    if len(config_bytes) < 32:
        return None

    try:
        # First 8 bytes: confirmations
        confirmations = int.from_bytes(config_bytes[0:8], 'big')
        # Next byte: requiredDVNCount
        required_count = config_bytes[8]
        # Next byte: optionalDVNCount
        optional_count = config_bytes[9]
        # Next byte: optionalDVNThreshold
        optional_threshold = config_bytes[10]

        # DVN addresses follow (each 32 bytes, address in last 20)
        offset = 11
        required_dvns = []
        for i in range(required_count):
            if offset + 32 <= len(config_bytes):
                dvn = "0x" + config_bytes[offset+12:offset+32].hex()
                required_dvns.append(dvn)
                offset += 32

        optional_dvns = []
        for i in range(optional_count):
            if offset + 32 <= len(config_bytes):
                dvn = "0x" + config_bytes[offset+12:offset+32].hex()
                optional_dvns.append(dvn)
                offset += 32

        return {
            "confirmations": confirmations,
            "requiredDVNCount": required_count,
            "optionalDVNCount": optional_count,
            "optionalDVNThreshold": optional_threshold,
            "requiredDVNs": required_dvns,
            "optionalDVNs": optional_dvns
        }
    except Exception as e:
        return {"error": str(e), "raw": config_bytes.hex()}


def main():
    print("=== Kelp rsETH OFT Adapter Configuration ===\n")

    w3 = None
    for rpc in ETH_RPCS:
        try:
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 10}))
            if w3.is_connected():
                print(f"Connected to {rpc}")
                break
        except:
            continue

    if not w3 or not w3.is_connected():
        print("Failed to connect to any Ethereum RPC")
        return

    print(f"Current block: {w3.eth.block_number}\n")

    adapter = w3.eth.contract(
        address=Web3.to_checksum_address(RSETH_ADAPTER),
        abi=OFT_ADAPTER_ABI
    )

    endpoint = w3.eth.contract(
        address=Web3.to_checksum_address(LZ_ENDPOINT_V2),
        abi=LZ_ENDPOINT_ABI
    )

    result = {
        "adapter_address": RSETH_ADAPTER,
        "endpoint_address": LZ_ENDPOINT_V2,
        "peers": {},
        "receive_libraries": {},
        "send_libraries": {},
        "uln_configs": {}
    }

    # Get basic info
    print("--- Basic Info ---")
    try:
        owner = adapter.functions.owner().call()
        print(f"Owner: {owner}")
        result["owner"] = owner
    except Exception as e:
        print(f"Could not get owner: {e}")

    try:
        token = adapter.functions.token().call()
        print(f"Token: {token}")
        result["token"] = token
    except Exception as e:
        print(f"Could not get token: {e}")

    try:
        ep = adapter.functions.endpoint().call()
        print(f"Endpoint: {ep}")
        result["endpoint_configured"] = ep
    except Exception as e:
        print(f"Could not get endpoint: {e}")

    # Check peers for each known EID
    print("\n--- Peer Configurations ---")
    for eid, name in EIDS.items():
        if eid == 30101:  # Skip Ethereum itself
            continue
        try:
            peer = adapter.functions.peers(eid).call()
            peer_hex = "0x" + peer.hex() if isinstance(peer, bytes) else peer

            if peer_hex != "0x" + "00" * 32:
                peer_addr = bytes32_to_address(peer_hex)
                print(f"  EID {eid} ({name}): {peer_addr}")
                result["peers"][str(eid)] = {
                    "name": name,
                    "peer_bytes32": peer_hex,
                    "peer_address": peer_addr
                }
        except Exception as e:
            pass  # No peer configured

    # Get library configurations for Sei (the attack source)
    sei_eid = 30320
    print(f"\n--- Sei (EID {sei_eid}) Library Configuration ---")

    try:
        recv_lib, is_default = endpoint.functions.getReceiveLibrary(
            Web3.to_checksum_address(RSETH_ADAPTER),
            sei_eid,
            0  # msgType
        ).call()
        print(f"Receive Library: {recv_lib} (default: {is_default})")
        result["receive_libraries"][str(sei_eid)] = {
            "library": recv_lib,
            "is_default": is_default
        }
    except Exception as e:
        print(f"Could not get receive library: {e}")

    try:
        send_lib = endpoint.functions.getSendLibrary(
            Web3.to_checksum_address(RSETH_ADAPTER),
            sei_eid
        ).call()
        print(f"Send Library: {send_lib}")
        result["send_libraries"][str(sei_eid)] = send_lib
    except Exception as e:
        print(f"Could not get send library: {e}")

    # Try to get ULN config
    print(f"\n--- ULN Config for Sei ---")
    if str(sei_eid) in result.get("receive_libraries", {}):
        recv_lib = result["receive_libraries"][str(sei_eid)]["library"]
        try:
            config = endpoint.functions.getConfig(
                Web3.to_checksum_address(RSETH_ADAPTER),
                Web3.to_checksum_address(recv_lib),
                sei_eid,
                CONFIG_TYPE_ULN
            ).call()
            print(f"Raw ULN config: {config.hex() if config else 'empty'}")

            if config:
                decoded = decode_uln_config(config)
                result["uln_configs"][str(sei_eid)] = {
                    "raw": config.hex(),
                    "decoded": decoded
                }
                if decoded and "error" not in decoded:
                    print(f"  Confirmations: {decoded['confirmations']}")
                    print(f"  Required DVNs: {decoded['requiredDVNCount']}")
                    for dvn in decoded.get('requiredDVNs', []):
                        print(f"    - {dvn}")
                    print(f"  Optional DVNs: {decoded['optionalDVNCount']} (threshold: {decoded['optionalDVNThreshold']})")
        except Exception as e:
            print(f"Could not get ULN config: {e}")

    # Also check all configured peers
    print("\n--- All Peer Routes ---")
    for eid_str, peer_info in result.get("peers", {}).items():
        eid = int(eid_str)
        print(f"\n  {peer_info['name']} (EID {eid}):")
        print(f"    Peer: {peer_info['peer_address']}")

        try:
            recv_lib, is_default = endpoint.functions.getReceiveLibrary(
                Web3.to_checksum_address(RSETH_ADAPTER),
                eid,
                0
            ).call()
            print(f"    Receive Lib: {recv_lib[:10]}... (default: {is_default})")
            result["receive_libraries"][eid_str] = {
                "library": recv_lib,
                "is_default": is_default
            }
        except:
            pass

    # Summary
    print("\n" + "=" * 50)
    print("=== CONFIGURATION SUMMARY ===")
    print("=" * 50)
    print(f"\nAdapter: {RSETH_ADAPTER}")
    print(f"Configured peers: {len(result.get('peers', {}))}")

    if str(sei_eid) in result.get("peers", {}):
        sei_peer = result["peers"][str(sei_eid)]
        print(f"\n⚠️  Sei peer configured: {sei_peer['peer_address']}")
        print("This is the alleged source of the forged packet.")
    else:
        print(f"\n✓ No Sei peer configured (EID {sei_eid})")

    # Save results
    os.makedirs("artifacts/config", exist_ok=True)
    with open("artifacts/config/kelp_adapter_config.json", "w") as f:
        json.dump(result, f, indent=2)
    print(f"\nSaved to artifacts/config/kelp_adapter_config.json")


if __name__ == "__main__":
    main()
