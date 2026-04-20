"""
Extract Kelp rsETH route configurations from LayerZero endpoints.
Reads DVN configs, peer mappings, and security parameters for all routes.
"""
import json
from web3 import Web3
from typing import Optional

# Kelp rsETH deployments
KELP_DEPLOYMENTS = {
    "ethereum": {
        "chain_id": 1,
        "eid": 30101,
        "adapter": "0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3",
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": "https://eth.llamarpc.com"
    },
    "arbitrum": {
        "chain_id": 42161,
        "eid": 30110,
        "adapter": None,  # To be filled from Kelp repo
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": "https://arb1.arbitrum.io/rpc"
    },
    "optimism": {
        "chain_id": 10,
        "eid": 30111,
        "adapter": None,
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": "https://mainnet.optimism.io"
    },
    "base": {
        "chain_id": 8453,
        "eid": 30184,
        "adapter": None,
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": "https://mainnet.base.org"
    },
    "scroll": {
        "chain_id": 534352,
        "eid": 30214,
        "adapter": None,
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": "https://rpc.scroll.io"
    },
    "linea": {
        "chain_id": 59144,
        "eid": 30183,
        "adapter": None,
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": "https://rpc.linea.build"
    },
    "blast": {
        "chain_id": 81457,
        "eid": 30243,
        "adapter": None,
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": "https://rpc.blast.io"
    },
    "mode": {
        "chain_id": 34443,
        "eid": 30260,
        "adapter": None,
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": "https://mainnet.mode.network"
    },
    # Source chain from exploit (EID 30320)
    "unichain": {
        "chain_id": 130,  # Unichain mainnet
        "eid": 30320,
        "adapter": "0xc3eACf0612346366Db554C991D7858716db09f58",  # From exploit tx sender
        "endpoint": "0x1a44076050125825900e736c501f859c50fE728c",
        "rpc": None  # Need to find RPC
    }
}

# Minimal ABIs for config reads
OAPP_ABI = [
    {"name": "peers", "type": "function", "stateMutability": "view",
     "inputs": [{"name": "eid", "type": "uint32"}],
     "outputs": [{"name": "", "type": "bytes32"}]},
    {"name": "endpoint", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "address"}]},
    {"name": "owner", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "address"}]},
    {"name": "delegate", "type": "function", "stateMutability": "view",
     "inputs": [], "outputs": [{"name": "", "type": "address"}]}
]

ENDPOINT_ABI = [
    {"name": "getConfig", "type": "function", "stateMutability": "view",
     "inputs": [
         {"name": "_oapp", "type": "address"},
         {"name": "_lib", "type": "address"},
         {"name": "_eid", "type": "uint32"},
         {"name": "_configType", "type": "uint32"}
     ],
     "outputs": [{"name": "", "type": "bytes"}]},
    {"name": "getSendLibrary", "type": "function", "stateMutability": "view",
     "inputs": [{"name": "_sender", "type": "address"}, {"name": "_eid", "type": "uint32"}],
     "outputs": [{"name": "", "type": "address"}]},
    {"name": "getReceiveLibrary", "type": "function", "stateMutability": "view",
     "inputs": [{"name": "_receiver", "type": "address"}, {"name": "_eid", "type": "uint32"}],
     "outputs": [{"name": "", "type": "address"}, {"name": "", "type": "bool"}]},
    {"name": "defaultSendLibrary", "type": "function", "stateMutability": "view",
     "inputs": [{"name": "_eid", "type": "uint32"}],
     "outputs": [{"name": "", "type": "address"}]},
    {"name": "defaultReceiveLibrary", "type": "function", "stateMutability": "view",
     "inputs": [{"name": "_eid", "type": "uint32"}],
     "outputs": [{"name": "", "type": "address"}]}
]

# Config types for ULN
CONFIG_TYPE_ULN = 2  # UlnConfig
CONFIG_TYPE_EXECUTOR = 1  # ExecutorConfig


def decode_uln_config(config_bytes: bytes) -> dict:
    """Decode ULN config bytes into structured data."""
    if len(config_bytes) < 64:
        return {"error": "config too short", "raw": config_bytes.hex()}

    # UlnConfig struct:
    # uint64 confirmations
    # uint8 requiredDVNCount
    # uint8 optionalDVNCount
    # uint8 optionalDVNThreshold
    # address[] requiredDVNs
    # address[] optionalDVNs

    confirmations = int.from_bytes(config_bytes[0:8], "big")
    required_count = config_bytes[8]
    optional_count = config_bytes[9]
    optional_threshold = config_bytes[10]

    # DVN addresses follow (each 32 bytes padded)
    offset = 11
    required_dvns = []
    for i in range(required_count):
        if offset + 32 <= len(config_bytes):
            addr = "0x" + config_bytes[offset+12:offset+32].hex()
            required_dvns.append(addr)
            offset += 32

    optional_dvns = []
    for i in range(optional_count):
        if offset + 32 <= len(config_bytes):
            addr = "0x" + config_bytes[offset+12:offset+32].hex()
            optional_dvns.append(addr)
            offset += 32

    return {
        "confirmations": confirmations,
        "required_dvn_count": required_count,
        "optional_dvn_count": optional_count,
        "optional_dvn_threshold": optional_threshold,
        "required_dvns": required_dvns,
        "optional_dvns": optional_dvns
    }


def get_route_config(w3: Web3, oapp_addr: str, endpoint_addr: str, remote_eid: int) -> dict:
    """Get full route configuration for an OApp to a remote chain."""
    endpoint = w3.eth.contract(address=endpoint_addr, abi=ENDPOINT_ABI)
    oapp = w3.eth.contract(address=oapp_addr, abi=OAPP_ABI)

    result = {"oapp": oapp_addr, "remote_eid": remote_eid}

    # Get peer mapping
    try:
        peer = oapp.functions.peers(remote_eid).call()
        result["peer"] = "0x" + peer.hex() if peer != b'\x00' * 32 else None
    except Exception as e:
        result["peer"] = f"error: {e}"

    # Get send library
    try:
        send_lib = endpoint.functions.getSendLibrary(oapp_addr, remote_eid).call()
        result["send_library"] = send_lib
    except:
        try:
            send_lib = endpoint.functions.defaultSendLibrary(remote_eid).call()
            result["send_library"] = send_lib
            result["send_library_is_default"] = True
        except Exception as e:
            result["send_library"] = f"error: {e}"

    # Get receive library
    try:
        recv_lib, is_default = endpoint.functions.getReceiveLibrary(oapp_addr, remote_eid).call()
        result["receive_library"] = recv_lib
        result["receive_library_is_default"] = is_default
    except Exception as e:
        result["receive_library"] = f"error: {e}"

    # Get ULN config (send side)
    if "send_library" in result and not str(result["send_library"]).startswith("error"):
        try:
            config_bytes = endpoint.functions.getConfig(
                oapp_addr, result["send_library"], remote_eid, CONFIG_TYPE_ULN
            ).call()
            result["send_uln_config"] = decode_uln_config(config_bytes)
        except Exception as e:
            result["send_uln_config"] = f"error: {e}"

    # Get ULN config (receive side)
    if "receive_library" in result and not str(result["receive_library"]).startswith("error"):
        try:
            config_bytes = endpoint.functions.getConfig(
                oapp_addr, result["receive_library"], remote_eid, CONFIG_TYPE_ULN
            ).call()
            result["receive_uln_config"] = decode_uln_config(config_bytes)
        except Exception as e:
            result["receive_uln_config"] = f"error: {e}"

    # Get owner/delegate
    try:
        result["owner"] = oapp.functions.owner().call()
    except:
        pass
    try:
        result["delegate"] = oapp.functions.delegate().call()
    except:
        pass

    return result


def classify_route_risk(config: dict) -> str:
    """Classify route risk based on DVN configuration."""
    send_cfg = config.get("send_uln_config", {})
    recv_cfg = config.get("receive_uln_config", {})

    if isinstance(send_cfg, str) or isinstance(recv_cfg, str):
        return "unknown"

    # Check both directions
    for cfg in [send_cfg, recv_cfg]:
        req_count = cfg.get("required_dvn_count", 0)
        opt_count = cfg.get("optional_dvn_count", 0)

        if req_count == 1 and opt_count == 0:
            return "RED"  # 1/1 - critical
        if req_count == 1:
            return "ORANGE"  # 1 required but has optionals
        if req_count == 2 and opt_count == 0:
            return "YELLOW"  # 2/2 but no optionals

    return "GREEN"


def main():
    import os

    print("=== Kelp rsETH Route Configuration Extraction ===\n")

    # Focus on Ethereum adapter first (destination of exploit)
    eth = KELP_DEPLOYMENTS["ethereum"]
    w3 = Web3(Web3.HTTPProvider(eth["rpc"]))

    if not w3.is_connected():
        print("Failed to connect to Ethereum RPC")
        return

    print(f"Connected to Ethereum (block {w3.eth.block_number})\n")

    routes = []

    # Check routes from Ethereum to all other chains
    for chain_name, chain_info in KELP_DEPLOYMENTS.items():
        if chain_name == "ethereum":
            continue

        print(f"Checking route: Ethereum -> {chain_name} (EID {chain_info['eid']})...")

        config = get_route_config(
            w3,
            eth["adapter"],
            eth["endpoint"],
            chain_info["eid"]
        )
        config["src_chain"] = "ethereum"
        config["dst_chain"] = chain_name
        config["risk_class"] = classify_route_risk(config)

        routes.append(config)

        # Print summary
        send_cfg = config.get("send_uln_config", {})
        if isinstance(send_cfg, dict):
            print(f"  Send: {send_cfg.get('required_dvn_count', '?')}/{send_cfg.get('optional_dvn_count', '?')} DVNs")
            print(f"  Risk: {config['risk_class']}")
        print()

    # Save results
    os.makedirs("artifacts/routes", exist_ok=True)
    with open("artifacts/routes/kelp_eth_routes.json", "w") as f:
        json.dump(routes, f, indent=2, default=str)

    print(f"\nSaved {len(routes)} route configs to artifacts/routes/kelp_eth_routes.json")

    # Summary
    print("\n=== Risk Summary ===")
    for risk in ["RED", "ORANGE", "YELLOW", "GREEN", "unknown"]:
        count = sum(1 for r in routes if r["risk_class"] == risk)
        if count > 0:
            print(f"  {risk}: {count} routes")


if __name__ == "__main__":
    main()
