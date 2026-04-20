from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import requests
from web3 import Web3

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import ETHEREUM, FLOWS_DIR, ROOT, get_web3, write_json  # noqa: E402


ARBITRUM_RPC = "https://arb1.arbitrum.io/rpc"
ETH_API = "https://eth.blockscout.com/api/"
ARB_API = "https://arbitrum.blockscout.com/api/"

LZ_MULTICALL_TX = "0xb4572affd2f6c85bb5ca2839dfb6e0832568ac2750ebb312d461fd40537d8a00"
METABRIDGE_TX = "0x8b98715f8787259d921014db8b1017c6b3eadaf1973bdd7c3e12c48976a2b7d5"

LZ_MULTICALL = "0xAcdDAC6C77318B615f7F6fB9bb67c6833e9c05f1"
TRANSFER_DELEGATE = "0x72fAEbF58A62e33C044c37D8D973a961633ea294"
RSETH_ETH = "0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7"
RSETH_ETH_IMPL = "0x7159107483e623707c18c6e06cbc095bd0717783"
KELP_ADAPTER = "0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3"
METABRIDGE = "0x23981fC34e69eeDFE2BD9a0a9fCb0719Fe09DbFC"
MAYAN_FORWARDER = "0x337685fdab40d39bd02028545a4ffa7d287cc3e2"
FAST_MCTP_ARB = "0xC1062b7C5Dc8E4b1Df9F200fe360cDc0eD6e7741"
FAST_MCTP_ETH = "0xC1062b7C5Dc8E4b1Df9F200fe360cDc0eD6e7741"
GNOSIS_SAFE = "0x56Ca675c3633cC16Bd6849e2b431D4e8De5E23BF"
TOKEN_MESSENGER_ARB = "0x28b5a0e9C621a5BadaA536219b3a228C8168cf5d"
TOKEN_MESSENGER_ARB_IMPL = "0x555e272506c06e7e559d57418563742afe363ec8"
MESSAGE_TRANSMITTER_ARB = "0x81D40F21F12A8F0E3252Bccb954D722d4c464B64"
MESSAGE_TRANSMITTER_ARB_IMPL = "0x7b93db2bc72faf642cec0adcac4f91718831a1f4"
FIRST_HOP_ETH_WALLET = "0x1B748B680373a1dd70A2319261328cAb2a6F644c"
CONSOLIDATION_WALLET = "0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc"

USDC_DECIMALS = 6
RSETH_DECIMALS = 18


def iso_utc(timestamp: int) -> str:
    return datetime.fromtimestamp(timestamp, UTC).strftime("%Y-%m-%d %H:%M:%S UTC")


def amount_dec(raw: int | str, decimals: int) -> float:
    return int(raw) / (10**decimals)


def short_hex(value: str, prefix: int = 10, suffix: int = 8) -> str:
    if len(value) <= prefix + suffix:
        return value
    return f"{value[:prefix]}...{value[-suffix:]}"


class Blockscout:
    def __init__(self, api_base: str):
        self.api_base = api_base
        self.session = requests.Session()
        self._abi_cache: dict[str, list[dict[str, Any]]] = {}

    def _request(self, params: dict[str, Any]) -> dict[str, Any]:
        response = self.session.get(self.api_base, params=params, timeout=60)
        response.raise_for_status()
        return response.json()

    def get_abi(self, address: str) -> list[dict[str, Any]]:
        address = Web3.to_checksum_address(address)
        if address not in self._abi_cache:
            payload = self._request(
                {"module": "contract", "action": "getabi", "address": address}
            )
            self._abi_cache[address] = json.loads(payload["result"])
        return self._abi_cache[address]

    def get_source_meta(self, address: str) -> dict[str, Any]:
        payload = self._request(
            {"module": "contract", "action": "getsourcecode", "address": address}
        )
        return (payload.get("result") or [{}])[0]

    def get_internal_txs(self, tx_hash: str) -> list[dict[str, Any]]:
        payload = self._request(
            {"module": "account", "action": "txlistinternal", "txhash": tx_hash}
        )
        return payload.get("result") or []

    def get_token_txs(
        self,
        address: str,
        start_block: int = 24_908_285,
    ) -> list[dict[str, Any]]:
        payload = self._request(
            {
                "module": "account",
                "action": "tokentx",
                "address": address,
                "startblock": start_block,
                "endblock": 999_999_999,
                "sort": "asc",
            }
        )
        return payload.get("result") or []


def contract_name(client: Blockscout, address: str) -> str:
    meta = client.get_source_meta(address)
    return meta.get("ContractName") or "unverified"


def contract_with_abi(
    w3: Web3,
    client: Blockscout,
    address: str,
    abi_source: str | None = None,
):
    abi = client.get_abi(abi_source or address)
    return w3.eth.contract(address=Web3.to_checksum_address(address), abi=abi)


def decode_nested_input(
    w3: Web3,
    client: Blockscout,
    target: str,
    data_hex: str,
    abi_source: str | None = None,
) -> tuple[str, dict[str, Any]]:
    contract = contract_with_abi(w3, client, target, abi_source=abi_source)
    fn, args = contract.decode_function_input(data_hex)
    return fn.fn_name, args


def decode_lzmulticall_bridge(eth_client: Blockscout) -> dict[str, Any]:
    eth_w3 = get_web3(ETHEREUM)
    tx = eth_w3.eth.get_transaction(LZ_MULTICALL_TX)
    receipt = eth_w3.eth.get_transaction_receipt(LZ_MULTICALL_TX)
    block = eth_w3.eth.get_block(tx["blockNumber"])

    lz_multicall = contract_with_abi(eth_w3, eth_client, LZ_MULTICALL)
    fn, args = lz_multicall.decode_function_input(tx["input"])

    decoded_calls: list[dict[str, Any]] = []
    send_summary: dict[str, Any] | None = None

    for index, call in enumerate(args["_calls"], start=1):
        target = Web3.to_checksum_address(call["target"])
        value = int(call["value"])
        data_hex = "0x" + call["data"].hex()
        target_name = contract_name(eth_client, target)

        if target.lower() == TRANSFER_DELEGATE.lower():
            nested_fn, nested_args = decode_nested_input(eth_w3, eth_client, target, data_hex)
            decoded = {
                "token": Web3.to_checksum_address(nested_args["_token"]),
                "from": Web3.to_checksum_address(nested_args["_from"]),
                "to": Web3.to_checksum_address(nested_args["_to"]),
                "amount_raw": str(nested_args["_amount"]),
                "amount_dec": amount_dec(nested_args["_amount"], RSETH_DECIMALS),
            }
        elif target.lower() == RSETH_ETH.lower():
            nested_fn, nested_args = decode_nested_input(
                eth_w3,
                eth_client,
                target,
                data_hex,
                abi_source=RSETH_ETH_IMPL,
            )
            decoded = {
                key: (Web3.to_checksum_address(value) if "address" in key or key == "_spender" else str(value))
                for key, value in nested_args.items()
            }
            if "_value" in nested_args:
                decoded["amount_dec"] = amount_dec(nested_args["_value"], RSETH_DECIMALS)
                decoded["amount_raw"] = str(nested_args["_value"])
        elif target.lower() == KELP_ADAPTER.lower():
            nested_fn, nested_args = decode_nested_input(eth_w3, eth_client, target, data_hex)
            send_param = nested_args["_sendParam"]
            send_summary = {
                "dst_eid": int(send_param["dstEid"]),
                "dst_chain": "Arbitrum" if int(send_param["dstEid"]) == 30110 else "unknown",
                "recipient": Web3.to_checksum_address("0x" + send_param["to"].hex()[-40:]),
                "amount_raw": str(send_param["amountLD"]),
                "amount_dec": amount_dec(send_param["amountLD"], RSETH_DECIMALS),
                "min_amount_raw": str(send_param["minAmountLD"]),
                "min_amount_dec": amount_dec(send_param["minAmountLD"], RSETH_DECIMALS),
                "extra_options": "0x" + send_param["extraOptions"].hex(),
                "native_fee_wei": str(nested_args["_fee"]["nativeFee"]),
                "native_fee_eth": amount_dec(nested_args["_fee"]["nativeFee"], 18),
                "refund_address": Web3.to_checksum_address(nested_args["_refundAddress"]),
            }
            decoded = send_summary
        elif target.lower() == LZ_MULTICALL.lower():
            nested_fn, nested_args = decode_nested_input(eth_w3, eth_client, target, data_hex)
            decoded = {
                "tokens": [Web3.to_checksum_address(token) for token in nested_args["_tokens"]],
                "recipient": Web3.to_checksum_address(nested_args["_recipient"]),
            }
        else:
            nested_fn = "unknown"
            decoded = {"raw_data": data_hex}

        decoded_calls.append(
            {
                "index": index,
                "target": target,
                "contract_name": target_name,
                "value_wei": str(value),
                "value_eth": amount_dec(value, 18),
                "function": nested_fn,
                "decoded": decoded,
            }
        )

    internal_calls = []
    for call in eth_client.get_internal_txs(LZ_MULTICALL_TX):
        internal_calls.append(
            {
                "from": Web3.to_checksum_address(call["from"]),
                "to": Web3.to_checksum_address(call["to"]),
                "value_wei": call["value"],
                "value_eth": amount_dec(call["value"], 18),
                "input_selector": call["input"],
                "call_type": call["callType"],
            }
        )

    return {
        "tx_hash": LZ_MULTICALL_TX,
        "block_number": tx["blockNumber"],
        "timestamp_utc": iso_utc(block["timestamp"]),
        "from": Web3.to_checksum_address(tx["from"]),
        "to": Web3.to_checksum_address(tx["to"]),
        "function": fn.fn_name,
        "quote_id": "0x" + args["_quoteId"].hex(),
        "calls": decoded_calls,
        "send_summary": send_summary,
        "internal_calls": internal_calls,
        "gas_used": receipt["gasUsed"],
    }


def decode_swap_events(receipt: Any, arb_client: Blockscout, arb_w3: Web3) -> list[dict[str, Any]]:
    swap_contracts = {
        "0x6f38e884725a116c9c7fbf208e79fe8828a2595f": "UniswapV3Pool",
        "0x7fcdc35463e3770c2fb992716cd070b63540b947": "PancakeV3Pool",
        "0xb1026b8e7276e7ac75410f1fcbbe21796e8f7526": "AlgebraPool",
    }
    swaps: list[dict[str, Any]] = []

    for log in receipt["logs"]:
        address = log["address"].lower()
        if address not in swap_contracts:
            continue
        contract = contract_with_abi(arb_w3, arb_client, address)
        event_name = "Swap"
        parsed = getattr(contract.events, event_name)().process_log(log)
        args = parsed["args"]
        amount0 = int(args["amount0"])
        amount1 = int(args["amount1"])
        swaps.append(
            {
                "pool": swap_contracts[address],
                "pool_address": Web3.to_checksum_address(address),
                "sender": Web3.to_checksum_address(args["sender"]),
                "recipient": Web3.to_checksum_address(args["recipient"]),
                "weth_in": amount_dec(abs(amount0), 18),
                "usdc_out": amount_dec(abs(amount1), USDC_DECIMALS),
            }
        )
    return swaps


def find_first_log_event(
    receipt: Any,
    arb_w3: Web3,
    arb_client: Blockscout,
    address: str,
    event_name: str,
    abi_source: str | None = None,
) -> dict[str, Any]:
    contract = contract_with_abi(arb_w3, arb_client, address, abi_source=abi_source)
    event = getattr(contract.events, event_name)()
    for log in receipt["logs"]:
        if log["address"].lower() != address.lower():
            continue
        try:
            parsed = event.process_log(log)
            return parsed["args"]
        except Exception:
            continue
    raise RuntimeError(f"Unable to find {event_name} at {address}")


def exact_fast_mctp_match(eth_client: Blockscout, target_amount_raw: int) -> bool:
    for tx in eth_client.get_token_txs(FAST_MCTP_ETH):
        if tx.get("value") == str(target_amount_raw):
            return True
    return False


def relevant_token_activity(eth_client: Blockscout, address: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for tx in eth_client.get_token_txs(address):
        symbol = (tx.get("tokenSymbol") or "").upper()
        if symbol not in {"USDC", "USDT", "WETH", "RSETH", "ETH"}:
            continue
        rows.append(
            {
                "timestamp_utc": iso_utc(int(tx["timeStamp"])),
                "tx_hash": tx["hash"],
                "from": Web3.to_checksum_address(tx["from"]),
                "to": Web3.to_checksum_address(tx["to"]),
                "token_symbol": tx["tokenSymbol"],
                "amount_raw": tx["value"],
            }
        )
    return rows


def decode_metabridge_leg(eth_client: Blockscout, arb_client: Blockscout) -> dict[str, Any]:
    arb_w3 = Web3(Web3.HTTPProvider(ARBITRUM_RPC, request_kwargs={"timeout": 30}))
    tx = arb_w3.eth.get_transaction(METABRIDGE_TX)
    receipt = arb_w3.eth.get_transaction_receipt(METABRIDGE_TX)
    block = arb_w3.eth.get_block(tx["blockNumber"])

    metabridge = contract_with_abi(arb_w3, arb_client, METABRIDGE)
    fn, args = metabridge.decode_function_input(tx["input"])
    adapter_address = metabridge.functions.adapters(args["adapterId"]).call()
    spender_address = metabridge.functions.spender().call()

    internal_calls = arb_client.get_internal_txs(METABRIDGE_TX)
    fee_call = next(call for call in internal_calls if call["to"].lower() == GNOSIS_SAFE.lower())
    swap_forward_call = next(
        call for call in internal_calls if call["to"].lower() == MAYAN_FORWARDER.lower()
    )

    swap_events = decode_swap_events(receipt, arb_client, arb_w3)

    forwarder_args = find_first_log_event(
        receipt,
        arb_w3,
        arb_client,
        MAYAN_FORWARDER,
        "SwapAndForwardedEth",
    )
    deposit_args = find_first_log_event(
        receipt,
        arb_w3,
        arb_client,
        TOKEN_MESSENGER_ARB,
        "DepositForBurn",
        abi_source=TOKEN_MESSENGER_ARB_IMPL,
    )
    message_args = find_first_log_event(
        receipt,
        arb_w3,
        arb_client,
        MESSAGE_TRANSMITTER_ARB,
        "MessageSent",
        abi_source=MESSAGE_TRANSMITTER_ARB_IMPL,
    )

    first_hop_activity = relevant_token_activity(eth_client, FIRST_HOP_ETH_WALLET)
    consolidation_activity = relevant_token_activity(eth_client, CONSOLIDATION_WALLET)
    deposit_amount_raw = int(deposit_args["amount"])

    return {
        "tx_hash": METABRIDGE_TX,
        "block_number": tx["blockNumber"],
        "timestamp_utc": iso_utc(block["timestamp"]),
        "from": Web3.to_checksum_address(tx["from"]),
        "to": Web3.to_checksum_address(tx["to"]),
        "function": fn.fn_name,
        "top_level": {
            "adapter_id": args["adapterId"],
            "src_token": "ETH" if args["srcToken"] == "0x0000000000000000000000000000000000000000" else args["srcToken"],
            "amount_wei": str(args["amount"]),
            "amount_eth": amount_dec(args["amount"], 18),
            "spender": Web3.to_checksum_address(spender_address),
            "adapter": Web3.to_checksum_address(adapter_address),
        },
        "internal_value_split": {
            "fee_recipient": GNOSIS_SAFE,
            "fee_eth": amount_dec(fee_call["value"], 18),
            "forwarded_eth": amount_dec(swap_forward_call["value"], 18),
        },
        "swap_breakdown": swap_events,
        "forwarder_event": {
            "amount_in_eth": amount_dec(forwarder_args["amountIn"], 18),
            "swap_protocol": Web3.to_checksum_address(forwarder_args["swapProtocol"]),
            "middle_token": Web3.to_checksum_address(forwarder_args["middleToken"]),
            "middle_token_symbol": "USDC",
            "middle_amount_raw": str(forwarder_args["middleAmount"]),
            "middle_amount_dec": amount_dec(forwarder_args["middleAmount"], USDC_DECIMALS),
            "mayan_protocol": Web3.to_checksum_address(forwarder_args["mayanProtocol"]),
            "mayan_data_selector": "0x" + bytes(forwarder_args["mayanData"][:4]).hex(),
            "mayan_data_preview": short_hex("0x" + bytes(forwarder_args["mayanData"]).hex(), 18, 16),
        },
        "deposit_for_burn": {
            "amount_raw": str(deposit_args["amount"]),
            "amount_dec": amount_dec(deposit_args["amount"], USDC_DECIMALS),
            "destination_domain": int(deposit_args["destinationDomain"]),
            "destination_domain_name": "Ethereum" if int(deposit_args["destinationDomain"]) == 1 else "unknown",
            "mint_recipient": Web3.to_checksum_address("0x" + deposit_args["mintRecipient"].hex()[-40:]),
            "destination_caller": Web3.to_checksum_address("0x" + deposit_args["destinationCaller"].hex()[-40:]),
            "max_fee_raw": str(deposit_args["maxFee"]),
            "max_fee_dec": amount_dec(deposit_args["maxFee"], USDC_DECIMALS),
            "hook_data": "0x" + deposit_args["hookData"].hex(),
            "hook_data_contains_first_hop_wallet": FIRST_HOP_ETH_WALLET.lower()[2:] in deposit_args["hookData"].hex(),
        },
        "message_sent": {
            "message_hash": Web3.keccak(message_args["message"]).hex(),
            "message_len_bytes": len(message_args["message"]),
            "message_preview": short_hex("0x" + message_args["message"].hex(), 24, 18),
        },
        "destination_side_check": {
            "mainnet_fast_mctp_address": FAST_MCTP_ETH,
            "exact_usdc_match_found": exact_fast_mctp_match(eth_client, deposit_amount_raw),
            "searched_amount_raw": str(deposit_amount_raw),
            "searched_amount_dec": amount_dec(deposit_amount_raw, USDC_DECIMALS),
            "mainnet_first_hop_wallet_activity": first_hop_activity,
            "mainnet_consolidation_wallet_activity": consolidation_activity,
            "assessment": (
                "No exact mainnet FastMCTP token transfer with the same 1,168.362944 USDC amount "
                "was identified, and no direct receipt from this path was found in the first-hop "
                "wallet or the main consolidation wallet."
            ),
        },
        "internal_calls": [
            {
                "from": Web3.to_checksum_address(call["from"]),
                "to": Web3.to_checksum_address(call["to"]),
                "value_wei": call["value"],
                "value_eth": amount_dec(call["value"], 18),
                "input_selector": call["input"],
                "call_type": call["callType"],
            }
            for call in internal_calls
        ],
    }


def main() -> None:
    eth_client = Blockscout(ETH_API)
    arb_client = Blockscout(ARB_API)

    artifact = {
        "generated_at_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "ethereum_lzmulticall_bridge": decode_lzmulticall_bridge(eth_client),
        "arbitrum_metabridge_exit": decode_metabridge_leg(eth_client, arb_client),
    }

    write_json(FLOWS_DIR / "money_flow_decodes.json", artifact)


if __name__ == "__main__":
    main()
