"""
Deep money flow tracer - traces the 7 dispersal wallets to final destinations.
Identifies Aave deposits, borrows, swaps, bridges, mixers, CEX deposits.
"""
import json
import os
from web3 import Web3
from typing import Dict, List, Set
from dataclasses import dataclass, asdict
from collections import defaultdict

# RPC
ETH_RPC = os.environ.get("ETH_RPC_URL", "https://eth.llamarpc.com")

# Known addresses
RSETH = "0xa1290d69c65A6Fe4DF752f95823fae25cB99e5A7"
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2"
STETH = "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84"
WSTETH = "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0"

# Aave V3
AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
AAVE_RSETH_ATOKEN = "0x8d6d5D5f16BEb29b428526e9ABD6B5bE8C1E8F09"  # aEthrsETH

# Compound V3
COMPOUND_COMET_WETH = "0xA17581A9E3356d9A858b789D68B4d866e593aE94"

# DEXs
UNISWAP_V3_ROUTER = "0xE592427A0AEce92De3Edee1F18E0157C05861564"
UNISWAP_UNIVERSAL = "0x3fC91A3afd70395Cd496C647d5a6CC9D4B2b7FAD"
CURVE_STETH_POOL = "0xDC24316b9AE028F1497c275EB9192a3Ea0f67022"

# Bridges
STARGATE_ETH = "0xdf0770dF86a8034b3EFEf0A1Bb3c889B8332FF56"
ACROSS_SPOKE = "0x5c7BCd6E7De5423a257D81B442095A1a6ced35C5"
HOP_ETH = "0xb8901acB165ed027E32754E0FFe830802919727f"

# Mixers
TORNADO_100 = "0xA160cdAB225685dA1d56aa342Ad8841c3b53f291"
TORNADO_ETH = "0x47CE0C6eD5B0Ce3d3A51fdb1C52DC66a7c3c2936"
RAILGUN = "0xfa7093cdd9ee6932b4eb2c9e1cde7ce00b1fa4b9"

# CEX hot wallets (partial list)
CEX_WALLETS = {
    "0x28C6c06298d514Db089934071355E5743bf21d60": "Binance 14",
    "0x21a31Ee1afC51d94C2eFcCAa2092aD1028285549": "Binance 15",
    "0xDFd5293D8e347dFe59E90eFd55b2956a1343963d": "Binance 16",
    "0x56Eddb7aa87536c09CCc2793473599fD21A8b17F": "Binance 17",
    "0x9696f59E4d72E237BE84fFD425DCaD154Bf96976": "Binance 18",
    "0x4976A4A02f38326660D17bf34b431dC6e2eb2327": "Binance 19",
    "0x71660c4005BA85c37ccec55d0C4493E66Fe775d3": "Coinbase 1",
    "0x503828976D22510aad0201ac7EC88293211D23Da": "Coinbase 2",
    "0xddfAbCdc4D8FfC6d5beaf154f18B778f892A0740": "Coinbase 3",
    "0x3cD751E6b0078Be393132286c442345e5DC49699": "Coinbase 4",
    "0xb5d85CBf7cB3EE0D56b3bB207D5Fc4B82f43F511": "Coinbase 5",
    "0x2910543Af39abA0Cd09dBb2D50200b3E800A63D2": "Kraken 1",
    "0xAe2D4617c862309A3d75A0fFB358c7a5009c673F": "Kraken 2",
    "0x0681d8Db095565FE8A346fA0277bFfdE9C0eDBBF": "Kraken 3",
    "0x267be1C1D684F78cb4F6a176C4911b741E4Ffdc0": "Kraken 4",
}

PROTOCOL_LABELS = {
    AAVE_POOL.lower(): "Aave V3 Pool",
    COMPOUND_COMET_WETH.lower(): "Compound V3 WETH",
    UNISWAP_V3_ROUTER.lower(): "Uniswap V3 Router",
    UNISWAP_UNIVERSAL.lower(): "Uniswap Universal Router",
    CURVE_STETH_POOL.lower(): "Curve stETH Pool",
    STARGATE_ETH.lower(): "Stargate ETH Bridge",
    ACROSS_SPOKE.lower(): "Across Bridge",
    HOP_ETH.lower(): "Hop ETH Bridge",
    TORNADO_100.lower(): "Tornado Cash 100 ETH",
    TORNADO_ETH.lower(): "Tornado Cash ETH",
    RAILGUN.lower(): "Railgun",
}

# Add CEX labels
for addr, name in CEX_WALLETS.items():
    PROTOCOL_LABELS[addr.lower()] = name

# Event signatures
TRANSFER_SIG = Web3.keccak(text="Transfer(address,address,uint256)").hex()
SUPPLY_SIG = Web3.keccak(text="Supply(address,address,address,uint256,uint16)").hex()
BORROW_SIG = Web3.keccak(text="Borrow(address,address,address,uint256,uint8,uint256,uint16)").hex()
SWAP_SIG = Web3.keccak(text="Swap(address,address,int256,int256,uint160,uint128,int24)").hex()


@dataclass
class FlowHop:
    wallet: str
    tx_hash: str
    block: int
    action: str  # receive, send, aave_supply, aave_borrow, swap, bridge, mixer, cex
    token: str
    amount: float
    counterparty: str
    protocol: str = ""
    notes: str = ""


def get_token_symbol(addr: str) -> str:
    symbols = {
        RSETH.lower(): "rsETH",
        WETH.lower(): "WETH",
        STETH.lower(): "stETH",
        WSTETH.lower(): "wstETH",
        "0x0000000000000000000000000000000000000000": "ETH",
    }
    return symbols.get(addr.lower(), addr[:10])


def classify_destination(addr: str) -> tuple:
    """Returns (action_type, protocol_name)"""
    addr_lower = addr.lower()

    if addr_lower == AAVE_POOL.lower():
        return ("aave_supply", "Aave V3")
    if addr_lower == COMPOUND_COMET_WETH.lower():
        return ("compound_supply", "Compound V3")
    if addr_lower in [UNISWAP_V3_ROUTER.lower(), UNISWAP_UNIVERSAL.lower()]:
        return ("swap", "Uniswap")
    if addr_lower == CURVE_STETH_POOL.lower():
        return ("swap", "Curve")
    if addr_lower in [STARGATE_ETH.lower(), ACROSS_SPOKE.lower(), HOP_ETH.lower()]:
        return ("bridge_out", PROTOCOL_LABELS.get(addr_lower, "Bridge"))
    if addr_lower in [TORNADO_100.lower(), TORNADO_ETH.lower(), RAILGUN.lower()]:
        return ("mixer", PROTOCOL_LABELS.get(addr_lower, "Mixer"))
    if addr_lower in [k.lower() for k in CEX_WALLETS.keys()]:
        return ("cex_deposit", PROTOCOL_LABELS.get(addr_lower, "CEX"))

    return ("transfer", "")


def trace_wallet_transfers(w3: Web3, wallet: str, start_block: int, end_block: int) -> List[dict]:
    """Get all ERC20 transfers for a wallet."""
    wallet_padded = "0x" + "0" * 24 + wallet[2:].lower()

    transfers = []

    # Outgoing
    try:
        logs = w3.eth.get_logs({
            "topics": [TRANSFER_SIG, wallet_padded, None],
            "fromBlock": start_block,
            "toBlock": end_block
        })
        for log in logs:
            transfers.append({
                "direction": "out",
                "tx_hash": log["transactionHash"].hex(),
                "block": log["blockNumber"],
                "log_index": log["logIndex"],
                "token": log["address"],
                "from": wallet,
                "to": "0x" + log["topics"][2].hex()[-40:],
                "amount": int(log["data"].hex(), 16) / 1e18
            })
    except Exception as e:
        print(f"  Error getting outgoing transfers: {e}")

    # Incoming
    try:
        logs = w3.eth.get_logs({
            "topics": [TRANSFER_SIG, None, wallet_padded],
            "fromBlock": start_block,
            "toBlock": end_block
        })
        for log in logs:
            transfers.append({
                "direction": "in",
                "tx_hash": log["transactionHash"].hex(),
                "block": log["blockNumber"],
                "log_index": log["logIndex"],
                "token": log["address"],
                "from": "0x" + log["topics"][1].hex()[-40:],
                "to": wallet,
                "amount": int(log["data"].hex(), 16) / 1e18
            })
    except Exception as e:
        print(f"  Error getting incoming transfers: {e}")

    return sorted(transfers, key=lambda x: (x["block"], x["log_index"]))


def trace_aave_activity(w3: Web3, wallet: str, start_block: int, end_block: int) -> List[dict]:
    """Get Aave supply/borrow events for a wallet."""
    wallet_padded = "0x" + "0" * 24 + wallet[2:].lower()
    activities = []

    # Supply events
    try:
        logs = w3.eth.get_logs({
            "address": AAVE_POOL,
            "topics": [SUPPLY_SIG, None, wallet_padded],
            "fromBlock": start_block,
            "toBlock": end_block
        })
        for log in logs:
            reserve = "0x" + log["topics"][1].hex()[-40:]
            # Decode amount from data
            data = log["data"].hex()
            amount = int(data[2:66], 16) / 1e18
            activities.append({
                "type": "supply",
                "tx_hash": log["transactionHash"].hex(),
                "block": log["blockNumber"],
                "reserve": reserve,
                "amount": amount
            })
    except Exception as e:
        print(f"  Error getting Aave supplies: {e}")

    # Borrow events
    try:
        logs = w3.eth.get_logs({
            "address": AAVE_POOL,
            "topics": [BORROW_SIG, None, None, wallet_padded],
            "fromBlock": start_block,
            "toBlock": end_block
        })
        for log in logs:
            reserve = "0x" + log["topics"][1].hex()[-40:]
            data = log["data"].hex()
            amount = int(data[2:66], 16) / 1e18
            activities.append({
                "type": "borrow",
                "tx_hash": log["transactionHash"].hex(),
                "block": log["blockNumber"],
                "reserve": reserve,
                "amount": amount
            })
    except Exception as e:
        print(f"  Error getting Aave borrows: {e}")

    return activities


def build_flow_tree(dispersal_wallets: List[dict], w3: Web3, exploit_block: int) -> dict:
    """Build complete flow tree from dispersal wallets."""

    end_block = exploit_block + 5000  # ~17 hours window

    flow_tree = {
        "root": "0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b",
        "exploit_block": exploit_block,
        "scan_end_block": end_block,
        "dispersal_wallets": [],
        "total_rseth_dispersed": 0,
        "total_borrowed": defaultdict(float),
        "final_destinations": [],
        "protocol_interactions": defaultdict(list),
    }

    for wallet_info in dispersal_wallets:
        wallet = wallet_info["to"]
        amount = wallet_info["amount_human"]
        flow_tree["total_rseth_dispersed"] += amount

        print(f"\n=== Tracing {wallet[:10]}... ({amount:,.0f} rsETH) ===")

        wallet_data = {
            "address": wallet,
            "received_rseth": amount,
            "received_block": wallet_info["block"],
            "transfers": [],
            "aave_activity": [],
            "final_destinations": []
        }

        # Get all transfers
        transfers = trace_wallet_transfers(w3, wallet, wallet_info["block"], end_block)
        print(f"  Found {len(transfers)} transfers")

        for t in transfers:
            action, protocol = classify_destination(t["to"] if t["direction"] == "out" else t["from"])
            t["action"] = action
            t["protocol"] = protocol
            t["token_symbol"] = get_token_symbol(t["token"])
            wallet_data["transfers"].append(t)

            if action in ["bridge_out", "mixer", "cex_deposit"]:
                wallet_data["final_destinations"].append({
                    "type": action,
                    "protocol": protocol,
                    "address": t["to"],
                    "token": t["token_symbol"],
                    "amount": t["amount"],
                    "tx": t["tx_hash"]
                })
                flow_tree["final_destinations"].append({
                    "from_wallet": wallet,
                    "type": action,
                    "protocol": protocol,
                    "address": t["to"],
                    "token": t["token_symbol"],
                    "amount": t["amount"]
                })

            if protocol:
                flow_tree["protocol_interactions"][protocol].append({
                    "wallet": wallet,
                    "action": action,
                    "token": t["token_symbol"],
                    "amount": t["amount"]
                })

        # Get Aave activity
        aave = trace_aave_activity(w3, wallet, wallet_info["block"], end_block)
        print(f"  Found {len(aave)} Aave interactions")

        for a in aave:
            a["reserve_symbol"] = get_token_symbol(a["reserve"])
            wallet_data["aave_activity"].append(a)

            if a["type"] == "borrow":
                flow_tree["total_borrowed"][a["reserve_symbol"]] += a["amount"]

        flow_tree["dispersal_wallets"].append(wallet_data)

    # Convert defaultdicts
    flow_tree["total_borrowed"] = dict(flow_tree["total_borrowed"])
    flow_tree["protocol_interactions"] = dict(flow_tree["protocol_interactions"])

    return flow_tree


def main():
    print("=== Deep Money Flow Tracer ===\n")

    # Load existing flow data
    with open("artifacts/flow/attacker_money_flow.json") as f:
        flow_data = json.load(f)

    exploit_block = flow_data["exploit_block"]

    # Get dispersal wallets (non-zero transfers)
    dispersal_wallets = [t for t in flow_data["outgoing_transfers"] if t["amount_human"] > 0]
    print(f"Found {len(dispersal_wallets)} dispersal wallets")
    print(f"Total dispersed: {sum(w['amount_human'] for w in dispersal_wallets):,.0f} rsETH")

    # Connect
    w3 = Web3(Web3.HTTPProvider(ETH_RPC))
    if not w3.is_connected():
        print("Failed to connect to RPC")
        return

    current_block = w3.eth.block_number
    print(f"Connected. Current block: {current_block}")

    # Build flow tree
    flow_tree = build_flow_tree(dispersal_wallets, w3, exploit_block)

    # Save
    os.makedirs("artifacts/flow", exist_ok=True)
    with open("artifacts/flow/deep_money_flow.json", "w") as f:
        json.dump(flow_tree, f, indent=2, default=str)

    # Print summary
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    print(f"\nTotal rsETH dispersed: {flow_tree['total_rseth_dispersed']:,.0f}")
    print(f"\nTotal borrowed from Aave:")
    for token, amount in flow_tree["total_borrowed"].items():
        print(f"  {token}: {amount:,.2f}")
    print(f"\nFinal destinations: {len(flow_tree['final_destinations'])}")
    for dest in flow_tree["final_destinations"][:10]:
        print(f"  {dest['type']}: {dest['protocol']} - {dest['amount']:,.2f} {dest['token']}")

    print(f"\nProtocol interactions:")
    for protocol, interactions in flow_tree["protocol_interactions"].items():
        total = sum(i["amount"] for i in interactions)
        print(f"  {protocol}: {len(interactions)} txs, {total:,.2f} total")

    print(f"\nSaved to artifacts/flow/deep_money_flow.json")


if __name__ == "__main__":
    main()
