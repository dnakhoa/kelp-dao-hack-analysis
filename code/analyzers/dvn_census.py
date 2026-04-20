"""
Ecosystem-wide 1/1 DVN Census
Scans major LayerZero OFT/OApp deployments to find projects with dangerous 1/1 DVN configs.
"""
import json
import os
from web3 import Web3
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

# RPC
ETH_RPC = os.environ.get("ETH_RPC_URL", "https://eth.llamarpc.com")

# LayerZero V2 Endpoint on Ethereum
LZ_ENDPOINT = "0x1a44076050125825900e736c501f859c50fE728c"

# Known DVNs
KNOWN_DVNS = {
    "0x589dEDbD617e0CBcB916A9223F4d1300c294236b".lower(): "LayerZero Labs",
    "0xD56e4eAb23cb81f43168F9F45211Eb027b9aC7cc".lower(): "Google Cloud",
    "0x380275805876Ff19055EA900CDb2B46a94ecF20D".lower(): "Polyhedra",
    "0x8FafAE7Dd957044088b3d0F67359C327c6200d18".lower(): "Animoca",
    "0xaDDed4478B423d991C21E525Cd3638FBce50959F".lower(): "Nethermind",
    "0x9e059a54699a285714207b43B055483E78FAac25".lower(): "Gitcoin",
    "0x7A7dDc46882220A075934F40380d3A7e1e87d409".lower(): "Horizen",
    "0xdd7B5E1dB4AaFd5C8EC3b764eFB8ed265Aa5445B".lower(): "Stargate",
    "0xE60A3959Ca23a92BF5aAf992EF837cA7F828628a".lower(): "Axelar",
}

# Major OFT/OApp deployments to check
# Format: (name, address, description)
MAJOR_DEPLOYMENTS = [
    # Stablecoins
    ("USDC OFT", "0x1c7D4B196Cb0C7B01d743Fbc6116a902379C7238", "Circle USDC"),
    ("USDT OFT", "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359", "Tether USDT"),

    # LSTs
    ("Kelp rsETH", "0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3", "Kelp DAO rsETH"),
    ("Renzo ezETH", "0x2416092f143378750bb29b79eD961ab195CcEea5", "Renzo ezETH"),
    ("Ether.fi weETH", "0xCd5fE23C85820F7B72D0926FC9b05b43E359b7ee", "Ether.fi weETH"),
    ("Swell swETH", "0xf951E335afb289353dc249e82926178EaC7DEd78", "Swell swETH"),
    ("Puffer pufETH", "0xD9A442856C234a39a81a089C06451EBAa4306a72", "Puffer pufETH"),

    # Major tokens
    ("Stargate STG", "0xAf5191B0De278C7286d6C7CC6ab6BB8A73bA2Cd6", "Stargate STG"),
    ("JOE Token", "0x371c7ec6D8039ff7933a2AA28EB827Ffe1F52f07", "TraderJoe JOE"),
    ("WOO Token", "0x4691937a7508860F876c9c0a2a617E7d9E945D4B", "WOO Network"),
    ("RDNT Token", "0x137dDB47Ee24EaA998a535Ab00378d6BFa84F893", "Radiant RDNT"),

    # Bridges/Infra
    ("Stargate ETH Pool", "0x101816545F6bd2b1076434B54383a1E633390A2E", "Stargate ETH"),
    ("Stargate USDC Pool", "0xc026395860Db2d07ee33e05fE50ed7bD583189C7", "Stargate USDC"),
]

# Remote EIDs to check (major chains)
REMOTE_EIDS = {
    30102: "BNB Chain",
    30106: "Avalanche",
    30109: "Polygon",
    30110: "Arbitrum",
    30111: "Optimism",
    30112: "Fantom",
    30184: "Base",
    30214: "Scroll",
    30320: "Sei",
    30332: "Linea",
}

# ABIs
ENDPOINT_ABI = [
    {
        "name": "getConfig",
        "type": "function",
        "stateMutability": "view",
        "inputs": [
            {"name": "_oapp", "type": "address"},
            {"name": "_lib", "type": "address"},
            {"name": "_eid", "type": "uint32"},
            {"name": "_configType", "type": "uint32"}
        ],
        "outputs": [{"name": "", "type": "bytes"}]
    },
    {
        "name": "getReceiveLibrary",
        "type": "function",
        "stateMutability": "view",
        "inputs": [
            {"name": "_receiver", "type": "address"},
            {"name": "_eid", "type": "uint32"}
        ],
        "outputs": [
            {"name": "", "type": "address"},
            {"name": "", "type": "bool"}
        ]
    },
    {
        "name": "defaultReceiveLibrary",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "_eid", "type": "uint32"}],
        "outputs": [{"name": "", "type": "address"}]
    }
]

OAPP_ABI = [
    {
        "name": "peers",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "eid", "type": "uint32"}],
        "outputs": [{"name": "", "type": "bytes32"}]
    },
    {
        "name": "endpoint",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "address"}]
    }
]

CONFIG_TYPE_ULN = 2


def decode_uln_config(config_bytes: bytes) -> Optional[dict]:
    """Decode ULN config bytes."""
    if len(config_bytes) < 11:
        return None

    try:
        confirmations = int.from_bytes(config_bytes[0:8], "big")
        required_count = config_bytes[8]
        optional_count = config_bytes[9]
        optional_threshold = config_bytes[10]

        # Parse DVN addresses
        offset = 11
        required_dvns = []
        for i in range(required_count):
            if offset + 32 <= len(config_bytes):
                addr = "0x" + config_bytes[offset+12:offset+32].hex()
                required_dvns.append(addr.lower())
                offset += 32

        optional_dvns = []
        for i in range(optional_count):
            if offset + 32 <= len(config_bytes):
                addr = "0x" + config_bytes[offset+12:offset+32].hex()
                optional_dvns.append(addr.lower())
                offset += 32

        return {
            "confirmations": confirmations,
            "required_dvn_count": required_count,
            "optional_dvn_count": optional_count,
            "optional_dvn_threshold": optional_threshold,
            "required_dvns": required_dvns,
            "optional_dvns": optional_dvns,
        }
    except Exception as e:
        return None


def get_dvn_name(addr: str) -> str:
    return KNOWN_DVNS.get(addr.lower(), addr[:10] + "...")


def classify_risk(config: dict) -> str:
    """Classify DVN config risk level."""
    req = config["required_dvn_count"]
    opt = config["optional_dvn_count"]
    thresh = config["optional_dvn_threshold"]

    if req == 1 and opt == 0:
        return "CRITICAL"  # 1/1 - single point of failure
    if req == 1 and opt > 0 and thresh == 0:
        return "HIGH"  # 1 required, optionals don't add security
    if req == 2 and opt == 0:
        return "MEDIUM"  # 2/2 but no redundancy
    if req >= 2 and opt > 0:
        return "LOW"  # Good redundancy
    if req >= 3:
        return "LOW"  # Strong security

    return "MEDIUM"


@dataclass
class RouteConfig:
    oapp_name: str
    oapp_address: str
    remote_eid: int
    remote_chain: str
    has_peer: bool
    receive_library: str
    is_default_lib: bool
    uln_config: Optional[dict]
    risk_level: str
    dvn_names: List[str]


def scan_oapp(w3: Web3, endpoint: any, name: str, address: str) -> List[RouteConfig]:
    """Scan an OApp for all route configurations."""
    results = []

    try:
        oapp = w3.eth.contract(address=Web3.to_checksum_address(address), abi=OAPP_ABI)
    except:
        return results

    for eid, chain_name in REMOTE_EIDS.items():
        try:
            # Check if peer exists
            peer = oapp.functions.peers(eid).call()
            has_peer = peer != b'\x00' * 32

            if not has_peer:
                continue  # Skip routes without peers

            # Get receive library
            try:
                recv_lib, is_default = endpoint.functions.getReceiveLibrary(
                    Web3.to_checksum_address(address), eid
                ).call()
            except:
                recv_lib = endpoint.functions.defaultReceiveLibrary(eid).call()
                is_default = True

            # Get ULN config
            try:
                config_bytes = endpoint.functions.getConfig(
                    Web3.to_checksum_address(address),
                    recv_lib,
                    eid,
                    CONFIG_TYPE_ULN
                ).call()
                uln_config = decode_uln_config(config_bytes)
            except:
                uln_config = None

            if uln_config:
                risk = classify_risk(uln_config)
                dvn_names = [get_dvn_name(d) for d in uln_config["required_dvns"]]
            else:
                risk = "UNKNOWN"
                dvn_names = []

            results.append(RouteConfig(
                oapp_name=name,
                oapp_address=address,
                remote_eid=eid,
                remote_chain=chain_name,
                has_peer=has_peer,
                receive_library=recv_lib,
                is_default_lib=is_default,
                uln_config=uln_config,
                risk_level=risk,
                dvn_names=dvn_names,
            ))

        except Exception as e:
            continue

    return results


def main():
    print("=" * 70)
    print("LAYERZERO ECOSYSTEM 1/1 DVN CENSUS")
    print("Scanning major OFT/OApp deployments for dangerous configurations")
    print("=" * 70)

    w3 = Web3(Web3.HTTPProvider(ETH_RPC))
    if not w3.is_connected():
        print("Failed to connect to RPC")
        return

    print(f"\nConnected to Ethereum (block {w3.eth.block_number})")

    endpoint = w3.eth.contract(
        address=Web3.to_checksum_address(LZ_ENDPOINT),
        abi=ENDPOINT_ABI
    )

    all_routes = []
    critical_routes = []
    high_routes = []

    for name, address, description in MAJOR_DEPLOYMENTS:
        print(f"\nScanning: {name} ({address[:10]}...)")

        routes = scan_oapp(w3, endpoint, name, address)
        all_routes.extend(routes)

        for route in routes:
            if route.risk_level == "CRITICAL":
                critical_routes.append(route)
                print(f"  🔴 CRITICAL: {route.remote_chain} - {route.uln_config['required_dvn_count']}/{route.uln_config['optional_dvn_count']} DVNs")
            elif route.risk_level == "HIGH":
                high_routes.append(route)
                print(f"  🟠 HIGH: {route.remote_chain}")

    # Save results
    os.makedirs("artifacts/census", exist_ok=True)

    census_data = {
        "scan_block": w3.eth.block_number,
        "total_routes_scanned": len(all_routes),
        "critical_count": len(critical_routes),
        "high_count": len(high_routes),
        "critical_routes": [asdict(r) for r in critical_routes],
        "high_routes": [asdict(r) for r in high_routes],
        "all_routes": [asdict(r) for r in all_routes],
    }

    with open("artifacts/census/dvn_census.json", "w") as f:
        json.dump(census_data, f, indent=2, default=str)

    # Print summary
    print("\n" + "=" * 70)
    print("CENSUS SUMMARY")
    print("=" * 70)
    print(f"\nTotal routes scanned: {len(all_routes)}")
    print(f"🔴 CRITICAL (1/1 DVN): {len(critical_routes)}")
    print(f"🟠 HIGH risk: {len(high_routes)}")

    if critical_routes:
        print("\n" + "-" * 70)
        print("CRITICAL ROUTES (1/1 DVN - Single Point of Failure)")
        print("-" * 70)

        # Group by OApp
        by_oapp = {}
        for r in critical_routes:
            if r.oapp_name not in by_oapp:
                by_oapp[r.oapp_name] = []
            by_oapp[r.oapp_name].append(r)

        for oapp_name, routes in by_oapp.items():
            print(f"\n{oapp_name}:")
            for r in routes:
                dvns = ", ".join(r.dvn_names) if r.dvn_names else "Unknown"
                print(f"  -> {r.remote_chain}: DVN = {dvns}")

    print(f"\nSaved to artifacts/census/dvn_census.json")


if __name__ == "__main__":
    main()
