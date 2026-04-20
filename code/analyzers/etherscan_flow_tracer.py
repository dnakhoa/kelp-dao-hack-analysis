"""
Deep money flow tracer using Etherscan API.
Traces the 7 dispersal wallets to final destinations.
"""
import json
import os
import time
import requests
from typing import Dict, List
from collections import defaultdict

# Etherscan API
ETHERSCAN_API = "https://api.etherscan.io/api"
API_KEY = os.environ.get("ETHERSCAN_API_KEY", "")  # Free tier works without key (5 req/sec)

# Known addresses
RSETH = "0xa1290d69c65A6Fe4DF752f95823fae25cB99e5A7".lower()
WETH = "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2".lower()
STETH = "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84".lower()
WSTETH = "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0".lower()
USDC = "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48".lower()
USDT = "0xdAC17F958D2ee523a2206206994597C13D831ec7".lower()

# Aave V3
AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2".lower()
AAVE_RSETH_ATOKEN = "0x8d6d5D5f16BEb29b428526e9ABD6B5bE8C1E8F09".lower()

# DEXs
UNISWAP_ROUTERS = [
    "0xE592427A0AEce92De3Edee1F18E0157C05861564".lower(),  # V3 Router
    "0x3fC91A3afd70395Cd496C647d5a6CC9D4B2b7FAD".lower(),  # Universal Router
    "0x68b3465833fb72A70ecDF485E0e4C7bD8665Fc45".lower(),  # SwapRouter02
]
CURVE_POOLS = [
    "0xDC24316b9AE028F1497c275EB9192a3Ea0f67022".lower(),  # stETH
]
ONEINCH = "0x1111111254EEB25477B68fb85Ed929f73A960582".lower()
COWSWAP = "0x9008D19f58AAbD9eD0D60971565AA8510560ab41".lower()

# Bridges
BRIDGES = {
    "0xdf0770dF86a8034b3EFEf0A1Bb3c889B8332FF56".lower(): "Stargate ETH",
    "0x5c7BCd6E7De5423a257D81B442095A1a6ced35C5".lower(): "Across",
    "0xb8901acB165ed027E32754E0FFe830802919727f".lower(): "Hop ETH",
    "0x99C9fc46f92E8a1c0deC1b1747d010903E884bE1".lower(): "Optimism Gateway",
    "0x4Dbd4fc535Ac27206064B68FfCf827b0A60BAB3f".lower(): "Arbitrum Inbox",
    "0x3154Cf16ccdb4C6d922629664174b904d80F2C35".lower(): "Base Bridge",
}

# Mixers
MIXERS = {
    "0xA160cdAB225685dA1d56aa342Ad8841c3b53f291".lower(): "Tornado 100 ETH",
    "0x47CE0C6eD5B0Ce3d3A51fdb1C52DC66a7c3c2936".lower(): "Tornado 0.1 ETH",
    "0x910Cbd523D972eb0a6f4cAe4618aD62622b39DbF".lower(): "Tornado 1 ETH",
    "0xd90e2f925DA726b50C4Ed8D0Fb90Ad053324F31b".lower(): "Tornado 10 ETH",
    "0xfa7093cdd9ee6932b4eb2c9e1cde7ce00b1fa4b9".lower(): "Railgun",
}

# CEX hot wallets
CEX_WALLETS = {
    "0x28C6c06298d514Db089934071355E5743bf21d60".lower(): "Binance 14",
    "0x21a31Ee1afC51d94C2eFcCAa2092aD1028285549".lower(): "Binance 15",
    "0xDFd5293D8e347dFe59E90eFd55b2956a1343963d".lower(): "Binance 16",
    "0x56Eddb7aa87536c09CCc2793473599fD21A8b17F".lower(): "Binance 17",
    "0x9696f59E4d72E237BE84fFD425DCaD154Bf96976".lower(): "Binance 18",
    "0x71660c4005BA85c37ccec55d0C4493E66Fe775d3".lower(): "Coinbase 1",
    "0x503828976D22510aad0201ac7EC88293211D23Da".lower(): "Coinbase 2",
    "0xddfAbCdc4D8FfC6d5beaf154f18B778f892A0740".lower(): "Coinbase 3",
    "0x3cD751E6b0078Be393132286c442345e5DC49699".lower(): "Coinbase 4",
    "0xb5d85CBf7cB3EE0D56b3bB207D5Fc4B82f43F511".lower(): "Coinbase 5",
    "0x2910543Af39abA0Cd09dBb2D50200b3E800A63D2".lower(): "Kraken 1",
    "0xAe2D4617c862309A3d75A0fFB358c7a5009c673F".lower(): "Kraken 2",
    "0x0681d8Db095565FE8A346fA0277bFfdE9C0eDBBF".lower(): "Kraken 3",
    "0x267be1C1D684F78cb4F6a176C4911b741E4Ffdc0".lower(): "Kraken 4",
    "0xFBb1b73C4f0BDa4f67dcA266ce6Ef42f520fBB98".lower(): "Bitfinex 1",
    "0x77134cbC06cB00b66F4c7e623D5fdBF6777635EC".lower(): "Bitfinex 2",
    "0x1151314c646Ce4E0eFD76d1aF4760aE66a9Fe30F".lower(): "Bitfinex 3",
}

TOKEN_SYMBOLS = {
    RSETH: "rsETH",
    WETH: "WETH",
    STETH: "stETH",
    WSTETH: "wstETH",
    USDC: "USDC",
    USDT: "USDT",
    "0x0000000000000000000000000000000000000000": "ETH",
}


def get_token_symbol(addr: str) -> str:
    return TOKEN_SYMBOLS.get(addr.lower(), addr[:10])


def etherscan_get_token_transfers(address: str, start_block: int, end_block: int) -> List[dict]:
    """Get ERC20 token transfers for an address."""
    params = {
        "module": "account",
        "action": "tokentx",
        "address": address,
        "startblock": start_block,
        "endblock": end_block,
        "sort": "asc",
    }
    if API_KEY:
        params["apikey"] = API_KEY

    try:
        resp = requests.get(ETHERSCAN_API, params=params, timeout=30)
        data = resp.json()
        if data["status"] == "1":
            return data["result"]
        return []
    except Exception as e:
        print(f"  Error: {e}")
        return []


def etherscan_get_normal_txs(address: str, start_block: int, end_block: int) -> List[dict]:
    """Get normal transactions for an address."""
    params = {
        "module": "account",
        "action": "txlist",
        "address": address,
        "startblock": start_block,
        "endblock": end_block,
        "sort": "asc",
    }
    if API_KEY:
        params["apikey"] = API_KEY

    try:
        resp = requests.get(ETHERSCAN_API, params=params, timeout=30)
        data = resp.json()
        if data["status"] == "1":
            return data["result"]
        return []
    except Exception as e:
        print(f"  Error: {e}")
        return []


def etherscan_get_internal_txs(address: str, start_block: int, end_block: int) -> List[dict]:
    """Get internal transactions for an address."""
    params = {
        "module": "account",
        "action": "txlistinternal",
        "address": address,
        "startblock": start_block,
        "endblock": end_block,
        "sort": "asc",
    }
    if API_KEY:
        params["apikey"] = API_KEY

    try:
        resp = requests.get(ETHERSCAN_API, params=params, timeout=30)
        data = resp.json()
        if data["status"] == "1":
            return data["result"]
        return []
    except Exception as e:
        print(f"  Error: {e}")
        return []


def classify_address(addr: str) -> tuple:
    """Returns (type, label)"""
    addr = addr.lower()

    if addr == AAVE_POOL:
        return ("lending", "Aave V3")
    if addr in UNISWAP_ROUTERS:
        return ("dex", "Uniswap")
    if addr in CURVE_POOLS:
        return ("dex", "Curve")
    if addr == ONEINCH:
        return ("dex", "1inch")
    if addr == COWSWAP:
        return ("dex", "CoW Swap")
    if addr in BRIDGES:
        return ("bridge", BRIDGES[addr])
    if addr in MIXERS:
        return ("mixer", MIXERS[addr])
    if addr in CEX_WALLETS:
        return ("cex", CEX_WALLETS[addr])

    return ("unknown", "")


def trace_wallet(wallet: str, start_block: int, end_block: int, depth: int = 0) -> dict:
    """Trace a single wallet's activity."""
    wallet = wallet.lower()
    indent = "  " * depth

    print(f"{indent}Tracing {wallet[:10]}...")
    time.sleep(0.25)  # Rate limit

    result = {
        "address": wallet,
        "token_transfers": [],
        "eth_transfers": [],
        "protocol_interactions": [],
        "final_destinations": [],
        "sub_wallets": [],
    }

    # Get token transfers
    token_txs = etherscan_get_token_transfers(wallet, start_block, end_block)
    print(f"{indent}  Found {len(token_txs)} token transfers")

    for tx in token_txs:
        direction = "out" if tx["from"].lower() == wallet else "in"
        counterparty = tx["to"] if direction == "out" else tx["from"]
        token = tx["contractAddress"].lower()
        amount = int(tx["value"]) / (10 ** int(tx["tokenDecimal"]))

        transfer = {
            "direction": direction,
            "tx_hash": tx["hash"],
            "block": int(tx["blockNumber"]),
            "token": get_token_symbol(token),
            "token_address": token,
            "amount": amount,
            "counterparty": counterparty,
        }

        addr_type, label = classify_address(counterparty)
        transfer["counterparty_type"] = addr_type
        transfer["counterparty_label"] = label

        result["token_transfers"].append(transfer)

        # Track final destinations
        if direction == "out" and addr_type in ["bridge", "mixer", "cex"]:
            result["final_destinations"].append({
                "type": addr_type,
                "label": label,
                "address": counterparty,
                "token": transfer["token"],
                "amount": amount,
                "tx_hash": tx["hash"],
            })

        # Track protocol interactions
        if direction == "out" and addr_type in ["lending", "dex"]:
            result["protocol_interactions"].append({
                "type": addr_type,
                "label": label,
                "action": "supply" if addr_type == "lending" else "swap",
                "token": transfer["token"],
                "amount": amount,
                "tx_hash": tx["hash"],
            })

    time.sleep(0.25)

    # Get ETH transfers (internal txs)
    internal_txs = etherscan_get_internal_txs(wallet, start_block, end_block)
    print(f"{indent}  Found {len(internal_txs)} internal txs")

    for tx in internal_txs:
        if int(tx.get("value", 0)) == 0:
            continue

        direction = "out" if tx["from"].lower() == wallet else "in"
        counterparty = tx["to"] if direction == "out" else tx["from"]
        amount = int(tx["value"]) / 1e18

        transfer = {
            "direction": direction,
            "tx_hash": tx["hash"],
            "block": int(tx["blockNumber"]),
            "token": "ETH",
            "amount": amount,
            "counterparty": counterparty,
        }

        addr_type, label = classify_address(counterparty)
        transfer["counterparty_type"] = addr_type
        transfer["counterparty_label"] = label

        result["eth_transfers"].append(transfer)

        if direction == "out" and addr_type in ["bridge", "mixer", "cex"]:
            result["final_destinations"].append({
                "type": addr_type,
                "label": label,
                "address": counterparty,
                "token": "ETH",
                "amount": amount,
                "tx_hash": tx["hash"],
            })

    return result


def main():
    print("=== Etherscan Money Flow Tracer ===\n")

    # Load existing flow data
    with open("artifacts/flow/attacker_money_flow.json") as f:
        flow_data = json.load(f)

    exploit_block = flow_data["exploit_block"]
    end_block = exploit_block + 10000  # ~33 hours

    # Get dispersal wallets (non-zero transfers)
    dispersal_wallets = [t for t in flow_data["outgoing_transfers"] if t["amount_human"] > 0]
    print(f"Found {len(dispersal_wallets)} dispersal wallets")
    print(f"Total dispersed: {sum(w['amount_human'] for w in dispersal_wallets):,.0f} rsETH")
    print(f"Scanning blocks {exploit_block} to {end_block}\n")

    # Trace each wallet
    all_results = {
        "root_attacker": flow_data["attacker"],
        "exploit_block": exploit_block,
        "scan_end_block": end_block,
        "dispersal_wallets": [],
        "summary": {
            "total_rseth_dispersed": 0,
            "final_destinations": defaultdict(lambda: defaultdict(float)),
            "protocol_interactions": defaultdict(lambda: defaultdict(float)),
        }
    }

    for wallet_info in dispersal_wallets:
        wallet = wallet_info["to"]
        amount = wallet_info["amount_human"]
        all_results["summary"]["total_rseth_dispersed"] += amount

        print(f"\n{'='*60}")
        print(f"Wallet: {wallet}")
        print(f"Received: {amount:,.0f} rsETH")
        print(f"{'='*60}")

        result = trace_wallet(wallet, wallet_info["block"], end_block)
        result["received_rseth"] = amount
        result["received_block"] = wallet_info["block"]
        result["received_tx"] = wallet_info["tx_hash"]

        all_results["dispersal_wallets"].append(result)

        # Aggregate summary
        for dest in result["final_destinations"]:
            key = f"{dest['type']}:{dest['label']}"
            all_results["summary"]["final_destinations"][key][dest["token"]] += dest["amount"]

        for interaction in result["protocol_interactions"]:
            key = f"{interaction['type']}:{interaction['label']}"
            all_results["summary"]["protocol_interactions"][key][interaction["token"]] += interaction["amount"]

        # Print wallet summary
        print(f"\n  Token transfers: {len(result['token_transfers'])}")
        print(f"  ETH transfers: {len(result['eth_transfers'])}")
        print(f"  Final destinations: {len(result['final_destinations'])}")
        for dest in result["final_destinations"]:
            print(f"    -> {dest['type']}: {dest['label']} - {dest['amount']:,.2f} {dest['token']}")

        time.sleep(0.5)  # Rate limit between wallets

    # Convert defaultdicts for JSON
    all_results["summary"]["final_destinations"] = {
        k: dict(v) for k, v in all_results["summary"]["final_destinations"].items()
    }
    all_results["summary"]["protocol_interactions"] = {
        k: dict(v) for k, v in all_results["summary"]["protocol_interactions"].items()
    }

    # Save
    os.makedirs("artifacts/flow", exist_ok=True)
    with open("artifacts/flow/deep_money_flow.json", "w") as f:
        json.dump(all_results, f, indent=2, default=str)

    # Print final summary
    print("\n" + "="*60)
    print("FINAL SUMMARY")
    print("="*60)
    print(f"\nTotal rsETH dispersed: {all_results['summary']['total_rseth_dispersed']:,.0f}")

    print(f"\nFinal Destinations:")
    for dest, tokens in all_results["summary"]["final_destinations"].items():
        print(f"  {dest}:")
        for token, amount in tokens.items():
            print(f"    {token}: {amount:,.2f}")

    print(f"\nProtocol Interactions:")
    for protocol, tokens in all_results["summary"]["protocol_interactions"].items():
        print(f"  {protocol}:")
        for token, amount in tokens.items():
            print(f"    {token}: {amount:,.2f}")

    print(f"\nSaved to artifacts/flow/deep_money_flow.json")


if __name__ == "__main__":
    main()
