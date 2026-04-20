"""
Track attacker money flow from exploit to extraction.
Traces rsETH -> Aave deposit -> borrow -> swap -> bridge/mixer paths.
"""
import json
from web3 import Web3
from typing import List, Dict
from dataclasses import dataclass, asdict
from enum import Enum

# Key addresses
ATTACKER = "0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b"
RSETH = "0xa1290d69c65a6fe4df752f95823fae25cb99e5a7"
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
AAVE_V3_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
AAVE_RSETH_ATOKEN = None  # To be found

# Event signatures
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
SUPPLY_TOPIC = Web3.keccak(text="Supply(address,address,address,uint256,uint16)").hex()
BORROW_TOPIC = Web3.keccak(text="Borrow(address,address,address,uint256,uint8,uint256,uint16)").hex()
WITHDRAW_TOPIC = Web3.keccak(text="Withdraw(address,address,address,uint256)").hex()
SWAP_TOPIC = Web3.keccak(text="Swap(address,address,int256,int256,uint160,uint128,int24)").hex()


class FlowType(Enum):
    EXPLOIT_RECEIVE = "exploit_receive"
    AAVE_SUPPLY = "aave_supply"
    AAVE_BORROW = "aave_borrow"
    AAVE_WITHDRAW = "aave_withdraw"
    SWAP = "swap"
    BRIDGE_OUT = "bridge_out"
    MIXER_DEPOSIT = "mixer_deposit"
    CEX_DEPOSIT = "cex_deposit"
    INTERNAL_TRANSFER = "internal_transfer"
    UNKNOWN = "unknown"


@dataclass
class FlowEdge:
    tx_hash: str
    block: int
    timestamp: int
    flow_type: str
    from_addr: str
    to_addr: str
    token: str
    amount: int
    amount_human: float
    protocol: str = None
    notes: str = None


def get_address_transactions(w3: Web3, address: str, start_block: int, end_block: int) -> List[dict]:
    """Get all transactions involving an address."""
    # Note: This requires archive node or indexer for efficiency
    # For demo, we'll use event-based approach

    txs = []

    # Get Transfer events where address is sender or receiver
    for role in ["from", "to"]:
        topic_position = 1 if role == "from" else 2
        topics = [TRANSFER_TOPIC, None, None]
        topics[topic_position] = "0x" + "0" * 24 + address[2:].lower()

        try:
            logs = w3.eth.get_logs({
                "topics": topics,
                "fromBlock": start_block,
                "toBlock": end_block
            })
            for log in logs:
                txs.append({
                    "tx_hash": log["transactionHash"].hex(),
                    "block": log["blockNumber"],
                    "log_index": log["logIndex"],
                    "token": log["address"],
                    "from": "0x" + log["topics"][1].hex()[-40:],
                    "to": "0x" + log["topics"][2].hex()[-40:],
                    "amount": int(log["data"].hex(), 16)
                })
        except Exception as e:
            print(f"Error fetching {role} transfers: {e}")

    return sorted(txs, key=lambda x: (x["block"], x["log_index"]))


def classify_flow(tx: dict, known_protocols: dict) -> FlowType:
    """Classify a transfer based on known protocol addresses."""

    to_addr = tx["to"].lower()
    from_addr = tx["from"].lower()

    # Check Aave
    if to_addr == AAVE_V3_POOL.lower():
        return FlowType.AAVE_SUPPLY

    # Check known bridges
    bridges = known_protocols.get("bridges", {})
    for name, addr in bridges.items():
        if to_addr == addr.lower():
            return FlowType.BRIDGE_OUT

    # Check known mixers
    mixers = known_protocols.get("mixers", {})
    for name, addr in mixers.items():
        if to_addr == addr.lower():
            return FlowType.MIXER_DEPOSIT

    # Check known CEX hot wallets
    cex = known_protocols.get("cex", {})
    for name, addr in cex.items():
        if to_addr == addr.lower():
            return FlowType.CEX_DEPOSIT

    return FlowType.UNKNOWN


def build_flow_graph(edges: List[FlowEdge]) -> dict:
    """Build a graph representation of money flow."""

    nodes = set()
    graph_edges = []

    for edge in edges:
        nodes.add(edge.from_addr)
        nodes.add(edge.to_addr)
        graph_edges.append({
            "source": edge.from_addr,
            "target": edge.to_addr,
            "label": edge.flow_type,
            "token": edge.token,
            "amount": edge.amount_human,
            "tx": edge.tx_hash
        })

    return {
        "nodes": [{"id": n, "label": label_address(n)} for n in nodes],
        "edges": graph_edges
    }


def label_address(addr: str) -> str:
    """Label known addresses."""
    labels = {
        ATTACKER.lower(): "Attacker",
        RSETH.lower(): "rsETH",
        WETH.lower(): "WETH",
        AAVE_V3_POOL.lower(): "Aave V3 Pool",
        "0x0000000000000000000000000000000000000000": "Null",
    }
    return labels.get(addr.lower(), addr[:10] + "...")


KNOWN_PROTOCOLS = {
    "bridges": {
        "stargate_eth": "0xdf0770dF86a8034b3EFEf0A1Bb3c889B8332FF56",
        "across": "0x5c7BCd6E7De5423a257D81B442095A1a6ced35C5",
        "hop": "0x3666f603Cc164936C1b87e207F36BEBa4AC5f18a",
    },
    "mixers": {
        "tornado_01": "0x47CE0C6eD5B0Ce3d3A51fdb1C52DC66a7c3c2936",
        "tornado_1": "0x910Cbd523D972eb0a6f4cAe4618aD62622b39DbF",
        "tornado_10": "0xA160cdAB225685dA1d56aa342Ad8841c3b53f291",
        "tornado_100": "0xd90e2f925DA726b50C4Ed8D0Fb90Ad053324F31b",
        "railgun": "0xfa7093cdd9ee6932b4eb2c9e1cde7ce00b1fa4b9",
    },
    "cex": {
        "binance_1": "0x28C6c06298d514Db089934071355E5743bf21d60",
        "binance_2": "0x21a31Ee1afC51d94C2eFcCAa2092aD1028285549",
        "coinbase": "0x71660c4005BA85c37ccec55d0C4493E66Fe775d3",
        "kraken": "0x2910543Af39abA0Cd09dBb2D50200b3E800A63D2",
    }
}


def trace_attacker_flow(w3: Web3, exploit_block: int, window: int = 1000) -> List[FlowEdge]:
    """Trace all flows from attacker address."""

    print(f"Tracing flows from block {exploit_block} to {exploit_block + window}...")

    txs = get_address_transactions(w3, ATTACKER, exploit_block, exploit_block + window)
    print(f"Found {len(txs)} transfer events")

    edges = []
    for tx in txs:
        flow_type = classify_flow(tx, KNOWN_PROTOCOLS)

        # Get block timestamp
        try:
            block = w3.eth.get_block(tx["block"])
            timestamp = block["timestamp"]
        except:
            timestamp = 0

        edge = FlowEdge(
            tx_hash=tx["tx_hash"],
            block=tx["block"],
            timestamp=timestamp,
            flow_type=flow_type.value,
            from_addr=tx["from"],
            to_addr=tx["to"],
            token=tx["token"],
            amount=tx["amount"],
            amount_human=tx["amount"] / 1e18
        )
        edges.append(edge)

    return edges


def main():
    import os

    print("=== Attacker Money Flow Tracer ===\n")

    # Load exploit data
    exploit_file = "artifacts/packet/exploit_tx_decoded.json"
    if os.path.exists(exploit_file):
        with open(exploit_file) as f:
            exploit_data = json.load(f)
        exploit_block = exploit_data.get("block_number", 0)
        print(f"Exploit block: {exploit_block}")
    else:
        print("No exploit data found. Run exploit_tx_decoder.py first.")
        print("Using placeholder block for demo...")
        exploit_block = 19500000  # Placeholder

    # Connect to Ethereum
    rpc_url = os.environ.get("ETH_RPC_URL", "https://eth.llamarpc.com")
    w3 = Web3(Web3.HTTPProvider(rpc_url))

    if not w3.is_connected():
        print("Failed to connect to Ethereum RPC")
        return

    print(f"Connected to Ethereum (block {w3.eth.block_number})\n")

    # Trace flows
    edges = trace_attacker_flow(w3, exploit_block, window=500)

    # Build graph
    graph = build_flow_graph(edges)

    # Compute summary
    summary = {
        "attacker": ATTACKER,
        "exploit_block": exploit_block,
        "total_flows": len(edges),
        "flow_types": {},
        "tokens_moved": {},
        "destinations": []
    }

    for edge in edges:
        ft = edge.flow_type
        summary["flow_types"][ft] = summary["flow_types"].get(ft, 0) + 1

        token = edge.token
        if token not in summary["tokens_moved"]:
            summary["tokens_moved"][token] = 0
        summary["tokens_moved"][token] += edge.amount_human

    # Identify final destinations
    final_dests = set()
    for edge in edges:
        if edge.flow_type in ["bridge_out", "mixer_deposit", "cex_deposit"]:
            final_dests.add((edge.to_addr, edge.flow_type))
    summary["destinations"] = list(final_dests)

    # Save results
    os.makedirs("artifacts/flows", exist_ok=True)

    with open("artifacts/flows/attacker_edges.json", "w") as f:
        json.dump([asdict(e) for e in edges], f, indent=2, default=str)

    with open("artifacts/flows/attacker_graph.json", "w") as f:
        json.dump(graph, f, indent=2)

    with open("artifacts/flows/flow_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)

    print(f"\n=== Flow Summary ===")
    print(f"Total flows: {summary['total_flows']}")
    print(f"\nFlow types:")
    for ft, count in summary["flow_types"].items():
        print(f"  {ft}: {count}")
    print(f"\nTokens moved:")
    for token, amount in summary["tokens_moved"].items():
        print(f"  {token[:10]}...: {amount:,.2f}")
    print(f"\nFinal destinations: {len(summary['destinations'])}")

    print(f"\nSaved to artifacts/flows/")


if __name__ == "__main__":
    main()
