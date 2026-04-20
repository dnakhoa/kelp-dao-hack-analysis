#!/usr/bin/env python3
"""
Phase D: Trace the attacker's money flow after receiving 116,500 rsETH.
"""

import json
import os
from web3 import Web3

ETH_RPCS = [
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
    "https://rpc.ankr.com/eth",
]

# Known addresses
ATTACKER = "0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b"
RSETH_TOKEN = "0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7"
RSETH_ADAPTER = "0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3"

# ERC20 Transfer event signature
TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"

# Exploit block
EXPLOIT_BLOCK = 24908285


def main():
    print("=== Phase D: Attacker Money Flow Tracing ===\n")

    w3 = None
    for rpc in ETH_RPCS:
        try:
            w3 = Web3(Web3.HTTPProvider(rpc, request_kwargs={'timeout': 30}))
            if w3.is_connected():
                print(f"Connected: {rpc}")
                break
        except:
            continue

    if not w3:
        print("Failed to connect")
        return

    current_block = w3.eth.block_number
    print(f"Current block: {current_block}")
    print(f"Exploit block: {EXPLOIT_BLOCK}")
    print(f"Blocks since exploit: {current_block - EXPLOIT_BLOCK}")
    print()

    # Check attacker's current rsETH balance
    rseth_abi = [
        {"inputs": [{"name": "account", "type": "address"}], "name": "balanceOf", "outputs": [{"type": "uint256"}], "stateMutability": "view", "type": "function"},
        {"inputs": [], "name": "decimals", "outputs": [{"type": "uint8"}], "stateMutability": "view", "type": "function"},
    ]

    rseth = w3.eth.contract(address=Web3.to_checksum_address(RSETH_TOKEN), abi=rseth_abi)

    decimals = rseth.functions.decimals().call()
    balance = rseth.functions.balanceOf(Web3.to_checksum_address(ATTACKER)).call()
    balance_human = balance / (10 ** decimals)

    print(f"=== Attacker Address: {ATTACKER} ===")
    print(f"Current rsETH balance: {balance_human:,.2f} rsETH")
    print()

    # Get rsETH transfers FROM attacker
    print("=== Tracing rsETH Transfers FROM Attacker ===")
    print("(Scanning recent blocks...)")

    # Scan in chunks to avoid timeout
    transfers = []
    chunk_size = 2000
    start_block = EXPLOIT_BLOCK
    end_block = min(current_block, EXPLOIT_BLOCK + 50000)  # Limit scan range

    attacker_padded = "0x" + ATTACKER[2:].lower().zfill(64)

    for from_block in range(start_block, end_block, chunk_size):
        to_block = min(from_block + chunk_size - 1, end_block)
        try:
            logs = w3.eth.get_logs({
                "address": Web3.to_checksum_address(RSETH_TOKEN),
                "topics": [TRANSFER_TOPIC, attacker_padded],
                "fromBlock": from_block,
                "toBlock": to_block
            })

            for log in logs:
                to_addr = "0x" + log["topics"][2].hex()[-40:]
                amount = int(log["data"].hex(), 16)
                amount_human = amount / (10 ** decimals)

                transfers.append({
                    "block": log["blockNumber"],
                    "tx_hash": log["transactionHash"].hex(),
                    "from": ATTACKER,
                    "to": to_addr,
                    "amount": amount,
                    "amount_human": amount_human
                })

            if logs:
                print(f"  Block {from_block}-{to_block}: Found {len(logs)} transfers")

        except Exception as e:
            print(f"  Block {from_block}-{to_block}: Error - {e}")

    print(f"\nTotal outgoing transfers found: {len(transfers)}")

    # Also get transfers TO attacker (to see full picture)
    print("\n=== Tracing rsETH Transfers TO Attacker ===")

    incoming = []
    for from_block in range(start_block, end_block, chunk_size):
        to_block = min(from_block + chunk_size - 1, end_block)
        try:
            logs = w3.eth.get_logs({
                "address": Web3.to_checksum_address(RSETH_TOKEN),
                "topics": [TRANSFER_TOPIC, None, attacker_padded],
                "fromBlock": from_block,
                "toBlock": to_block
            })

            for log in logs:
                from_addr = "0x" + log["topics"][1].hex()[-40:]
                amount = int(log["data"].hex(), 16)
                amount_human = amount / (10 ** decimals)

                incoming.append({
                    "block": log["blockNumber"],
                    "tx_hash": log["transactionHash"].hex(),
                    "from": from_addr,
                    "to": ATTACKER,
                    "amount": amount,
                    "amount_human": amount_human
                })

        except Exception as e:
            pass

    print(f"Total incoming transfers found: {len(incoming)}")

    # Summary
    print("\n" + "=" * 60)
    print("MONEY FLOW SUMMARY")
    print("=" * 60)

    total_in = sum(t["amount_human"] for t in incoming)
    total_out = sum(t["amount_human"] for t in transfers)

    print(f"\nTotal rsETH received: {total_in:,.2f}")
    print(f"Total rsETH sent out: {total_out:,.2f}")
    print(f"Current balance: {balance_human:,.2f}")
    print(f"Difference: {total_in - total_out - balance_human:,.2f}")

    # Show transfers
    if incoming:
        print("\n--- Incoming Transfers ---")
        for t in incoming[:20]:  # Limit display
            print(f"  Block {t['block']}: {t['amount_human']:,.2f} rsETH from {t['from'][:20]}...")

    if transfers:
        print("\n--- Outgoing Transfers ---")
        for t in transfers[:20]:
            print(f"  Block {t['block']}: {t['amount_human']:,.2f} rsETH to {t['to'][:20]}...")

    # Identify destinations
    if transfers:
        print("\n--- Destination Analysis ---")
        destinations = {}
        for t in transfers:
            dest = t["to"]
            if dest not in destinations:
                destinations[dest] = 0
            destinations[dest] += t["amount_human"]

        for dest, amount in sorted(destinations.items(), key=lambda x: -x[1]):
            # Check if it's a contract
            code = w3.eth.get_code(Web3.to_checksum_address(dest))
            is_contract = len(code) > 0
            label = "Contract" if is_contract else "EOA"
            print(f"  {dest}: {amount:,.2f} rsETH ({label})")

    # Save results
    result = {
        "attacker": ATTACKER,
        "exploit_block": EXPLOIT_BLOCK,
        "current_block": current_block,
        "current_balance": balance_human,
        "total_received": total_in,
        "total_sent": total_out,
        "incoming_transfers": incoming,
        "outgoing_transfers": transfers,
    }

    os.makedirs("artifacts/flow", exist_ok=True)
    with open("artifacts/flow/attacker_money_flow.json", "w") as f:
        json.dump(result, f, indent=2, default=str)
    print(f"\nSaved to artifacts/flow/attacker_money_flow.json")


if __name__ == "__main__":
    main()
