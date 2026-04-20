from __future__ import annotations

import csv
import json
import os
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

import requests
from web3 import Web3


ROOT = Path(__file__).resolve().parents[2]
ARTIFACTS = ROOT / "artifacts"
PACKET_DIR = ARTIFACTS / "packet"
ROUTES_DIR = ARTIFACTS / "routes"
FLOWS_DIR = ARTIFACTS / "flows"
LENDING_DIR = ARTIFACTS / "lending"


@dataclass(frozen=True)
class ChainSpec:
    name: str
    chain_id: int
    eid: int
    rpc_env_var: str | None
    rpc_urls: tuple[str, ...]
    explorer_base: str
    explorer_api: str


ETHEREUM = ChainSpec(
    name="Ethereum",
    chain_id=1,
    eid=30101,
    rpc_env_var="ETH_RPC_URL",
    rpc_urls=(
        "https://ethereum-rpc.publicnode.com",
        "https://eth.llamarpc.com",
        "https://eth.drpc.org",
    ),
    explorer_base="https://etherscan.io",
    explorer_api="https://eth.blockscout.com/api/",
)

UNICHAIN = ChainSpec(
    name="Unichain",
    chain_id=130,
    eid=30320,
    rpc_env_var="UNICHAIN_RPC_URL",
    rpc_urls=(
        "https://unichain-rpc.publicnode.com",
        "https://unichain.api.onfinality.io/public",
        "https://mainnet.unichain.org",
    ),
    explorer_base="https://unichain.blockscout.com",
    explorer_api="https://unichain.blockscout.com/api/",
)

CHAIN_BY_KEY = {
    "ethereum": ETHEREUM,
    "unichain": UNICHAIN,
}

CHAIN_BY_EID = {
    ETHEREUM.eid: ETHEREUM,
    UNICHAIN.eid: UNICHAIN,
}

EID_LABELS = {
    30101: "Ethereum",
    30106: "Avalanche",
    30110: "Arbitrum",
    30111: "Optimism",
    30165: "zkSync",
    30181: "Mantle",
    30183: "Linea",
    30184: "Base",
    30214: "Scroll",
    30217: "Manta",
    30243: "Blast",
    30260: "Mode",
    30274: "X Layer",
    30303: "Berachain",
    30320: "Unichain",
    30332: "Sonic",
    30367: "HyperEVM",
}


EXPLOIT_TX_HASH = "0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222"
EXPLOIT_BLOCK = 24908285
EXPLOIT_TIMESTAMP = 1776533735
EXPLOIT_GUID = "0x3f4510d855cf3a805fec59daafae640d290749b7bf1e5450f91b5fb0018b3b4e"

LZ_ENDPOINT_V2_ETH = "0x1a44076050125825900e736c501f859c50fE728c"
LZ_ENDPOINT_V2_UNICHAIN = "0x6F475642a6e85809B1c36Fa62763669b1b48DD5B"
KELP_ETH_ADAPTER = "0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3"
KELP_UNICHAIN_PEER = "0xc3eACf0612346366Db554C991D7858716db09f58"
ARBITRUM_RSETH_OFT = "0x4186BFC76E2E237523CBC30FD220FE055156b41F"
RSETH_TOKEN = "0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7"
ATTACKER_ROOT = "0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b"
CONSOLIDATION_WALLET = "0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc"

AAVE_POOL = "0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2"
AAVE_DATA_PROVIDER = "0x7B4EB56E7CD4b454BA8ff71E4518426369a138a3"
AAVE_ADDRESSES_PROVIDER = "0x2f39d218133AFaB8F2B819B1066c7E434Ad94E9e"

TOKEN_DECIMALS = {
    RSETH_TOKEN.lower(): 18,
    ARBITRUM_RSETH_OFT.lower(): 18,
    "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2".lower(): 18,
    "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84".lower(): 18,
    "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0".lower(): 18,
}

TOKEN_SYMBOLS = {
    RSETH_TOKEN.lower(): "rsETH",
    ARBITRUM_RSETH_OFT.lower(): "rsETH",
    "0xC02aaA39b223FE8D0A0e5C4F27eAD9083C756Cc2".lower(): "WETH",
    "0xae7ab96520DE3A18E5e111B5EaAb095312D7fE84".lower(): "stETH",
    "0x7f39C581F595B53c5cb19bD0b3f8dA6c935E2Ca0".lower(): "wstETH",
    "0x0000000000000000000000000000000000000000": "ETH",
}

FIRST_HOP_WALLETS = {
    "0x1f4c1c2e610f089d6914c4448e6f21cb0db3adef",
    "0xeba786c9517a4823a5cfd9c72e4e80bf8168129b",
    "0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc",
    "0xbb6a6006eb71205e977eceb19fcad1c8d631c787",
    "0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49",
    "0x1b748b680373a1dd70a2319261328cab2a6f644c",
    "0xe9e2f48bb0018276391aec240abb46e8c3cad181",
}

KNOWN_PROTOCOL_LABELS = {
    AAVE_POOL.lower(): ("lending", "Aave V3 Pool"),
    "0xA17581A9E3356d9A858b789D68B4d866e593aE94".lower(): ("lending", "Compound V3 WETH"),
    "0x3d0BB1CcAb520A66e607822fC55bc921738faFe3".lower(): ("lending", "Compound V3 wstETH"),
    "0x1924D7FaB80d0623f0836cBF5258A7Fa734Ee9d9".lower(): ("lending", "Euler Vault ersETH-4"),
    "0xE592427A0AEce92De3Edee1F18E0157C05861564".lower(): ("swap", "Uniswap V3 Router"),
    "0x3fC91A3afd70395Cd496C647d5a6CC9D4B2b7FAD".lower(): ("swap", "Uniswap Universal Router"),
    "0xDC24316b9AE028F1497c275EB9192a3Ea0f67022".lower(): ("swap", "Curve stETH Pool"),
    "0xdf0770dF86a8034b3EFEf0A1Bb3c889B8332FF56".lower(): ("bridge_out", "Stargate ETH"),
    "0x5c7BCd6E7De5423a257D81B442095A1a6ced35C5".lower(): ("bridge_out", "Across"),
    "0xb8901acB165ed027E32754E0FFe830802919727f".lower(): ("bridge_out", "Hop ETH"),
    "0xA160cdAB225685dA1d56aa342Ad8841c3b53f291".lower(): ("mixer_in", "Tornado 100 ETH"),
    "0x47CE0C6eD5B0Ce3d3A51fdb1C52DC66a7c3c2936".lower(): ("mixer_in", "Tornado 0.1 ETH"),
    "0xfa7093cdd9ee6932b4eb2c9e1cde7ce00b1fa4b9".lower(): ("mixer_in", "Railgun"),
}

CLAIM_CONFIDENCE = {"confirmed", "strong_inference", "open"}

SCENARIO_NAMES = (
    "native_mainnet_full",
    "bridge_claim_full",
    "bridge_claim_50pct",
    "bridge_claim_zero",
    "partial_recap",
)

EVENT_TOPICS = {
    "transfer": "0x" + Web3.keccak(text="Transfer(address,address,uint256)").hex(),
    "packet_sent": "0x" + Web3.keccak(text="PacketSent(bytes,bytes,address)").hex(),
    "packet_delivered": "0x" + Web3.keccak(text="PacketDelivered((uint32,bytes32,uint64),address)").hex(),
    "oft_sent": "0x" + Web3.keccak(text="OFTSent(bytes32,uint32,address,uint256,uint256)").hex(),
    "oft_received": "0x" + Web3.keccak(text="OFTReceived(bytes32,uint32,address,uint256)").hex(),
    "peer_set": "0x" + Web3.keccak(text="PeerSet(uint32,bytes32)").hex(),
    "ownership_transferred": "0x" + Web3.keccak(text="OwnershipTransferred(address,address)").hex(),
    "delegate_set": "0x" + Web3.keccak(text="DelegateSet(address,address)").hex(),
    "aave_supply": "0x" + Web3.keccak(text="Supply(address,address,address,uint256,uint16)").hex(),
    "aave_borrow": "0x" + Web3.keccak(text="Borrow(address,address,address,uint256,uint8,uint256,uint16)").hex(),
}


ENDPOINT_RECEIVE_ABI = [
    {
        "name": "lzReceive",
        "type": "function",
        "inputs": [
            {
                "name": "_origin",
                "type": "tuple",
                "components": [
                    {"name": "srcEid", "type": "uint32"},
                    {"name": "sender", "type": "bytes32"},
                    {"name": "nonce", "type": "uint64"},
                ],
            },
            {"name": "_receiver", "type": "address"},
            {"name": "_guid", "type": "bytes32"},
            {"name": "_message", "type": "bytes"},
            {"name": "_extraData", "type": "bytes"},
        ],
    }
]

ERC20_ABI = [
    {
        "name": "balanceOf",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "account", "type": "address"}],
        "outputs": [{"name": "", "type": "uint256"}],
    },
    {
        "name": "decimals",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"name": "", "type": "uint8"}],
    },
]

KELP_ADAPTER_ABI = [
    {"name": "owner", "type": "function", "stateMutability": "view", "inputs": [], "outputs": [{"type": "address"}]},
    {"name": "token", "type": "function", "stateMutability": "view", "inputs": [], "outputs": [{"type": "address"}]},
    {"name": "endpoint", "type": "function", "stateMutability": "view", "inputs": [], "outputs": [{"type": "address"}]},
    {"name": "sharedDecimals", "type": "function", "stateMutability": "view", "inputs": [], "outputs": [{"type": "uint8"}]},
    {"name": "peers", "type": "function", "stateMutability": "view", "inputs": [{"name": "eid", "type": "uint32"}], "outputs": [{"type": "bytes32"}]},
]

ENDPOINT_CONFIG_ABI = [
    {
        "name": "getReceiveLibrary",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "_receiver", "type": "address"}, {"name": "_eid", "type": "uint32"}],
        "outputs": [{"type": "address"}, {"type": "bool"}],
    },
    {
        "name": "getSendLibrary",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "_sender", "type": "address"}, {"name": "_eid", "type": "uint32"}],
        "outputs": [{"type": "address"}],
    },
    {
        "name": "getConfig",
        "type": "function",
        "stateMutability": "view",
        "inputs": [
            {"name": "_oapp", "type": "address"},
            {"name": "_lib", "type": "address"},
            {"name": "_eid", "type": "uint32"},
            {"name": "_configType", "type": "uint32"},
        ],
        "outputs": [{"type": "bytes"}],
    },
]

AAVE_DATA_PROVIDER_ABI = [
    {
        "name": "getReserveTokensAddresses",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "asset", "type": "address"}],
        "outputs": [
            {"name": "aTokenAddress", "type": "address"},
            {"name": "stableDebtTokenAddress", "type": "address"},
            {"name": "variableDebtTokenAddress", "type": "address"},
        ],
    },
    {
        "name": "getReserveConfigurationData",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "asset", "type": "address"}],
        "outputs": [
            {"name": "decimals", "type": "uint256"},
            {"name": "ltv", "type": "uint256"},
            {"name": "liquidationThreshold", "type": "uint256"},
            {"name": "liquidationBonus", "type": "uint256"},
            {"name": "reserveFactor", "type": "uint256"},
            {"name": "usageAsCollateralEnabled", "type": "bool"},
            {"name": "borrowingEnabled", "type": "bool"},
            {"name": "stableBorrowRateEnabled", "type": "bool"},
            {"name": "isActive", "type": "bool"},
            {"name": "isFrozen", "type": "bool"},
        ],
    },
]

AAVE_POOL_ABI = [
    {
        "name": "getUserAccountData",
        "type": "function",
        "stateMutability": "view",
        "inputs": [{"name": "user", "type": "address"}],
        "outputs": [
            {"name": "totalCollateralBase", "type": "uint256"},
            {"name": "totalDebtBase", "type": "uint256"},
            {"name": "availableBorrowsBase", "type": "uint256"},
            {"name": "currentLiquidationThreshold", "type": "uint256"},
            {"name": "ltv", "type": "uint256"},
            {"name": "healthFactor", "type": "uint256"},
        ],
    }
]

AAVE_ADDRESSES_PROVIDER_ABI = [
    {
        "name": "getPriceOracle",
        "type": "function",
        "stateMutability": "view",
        "inputs": [],
        "outputs": [{"type": "address"}],
    }
]

AAVE_ORACLE_ABI = [
    {"name": "getAssetPrice", "type": "function", "stateMutability": "view", "inputs": [{"name": "asset", "type": "address"}], "outputs": [{"type": "uint256"}]},
    {"name": "BASE_CURRENCY_UNIT", "type": "function", "stateMutability": "view", "inputs": [], "outputs": [{"type": "uint256"}]},
]


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def ensure_artifact_dirs() -> None:
    for path in (PACKET_DIR, ROUTES_DIR, FLOWS_DIR, LENDING_DIR):
        ensure_dir(path)


def to_iso_utc(timestamp: int | float | None) -> str | None:
    if timestamp is None:
        return None
    return datetime.fromtimestamp(int(timestamp), UTC).isoformat()


def lower_address(address: str | None) -> str | None:
    if address is None:
        return None
    return address.lower()


def checksum(address: str) -> str:
    return Web3.to_checksum_address(address)


def padded_topic(address: str) -> str:
    return "0x" + "0" * 24 + address.lower().replace("0x", "")


def decode_topic_address(topic_hex: str) -> str:
    clean = topic_hex.replace("0x", "")
    return "0x" + clean[-40:]


def chain_name_from_eid(eid: int) -> str:
    return EID_LABELS.get(eid, f"EID {eid}")


def token_symbol(address: str) -> str:
    return TOKEN_SYMBOLS.get(address.lower(), address[:10])


def token_decimals(address: str) -> int:
    return TOKEN_DECIMALS.get(address.lower(), 18)


def blockscout_get(chain: ChainSpec, params: dict[str, Any], sleep_seconds: float = 0.0) -> Any:
    response = requests.get(chain.explorer_api, params=params, timeout=60)
    response.raise_for_status()
    if sleep_seconds:
        time.sleep(sleep_seconds)
    payload = response.json()
    if payload.get("result") is None and payload.get("status") not in (None, "0"):
        raise RuntimeError(f"Unexpected Blockscout response: {payload}")
    return payload


def fetch_contract_abi(chain: ChainSpec, address: str) -> list[dict[str, Any]]:
    payload = blockscout_get(
        chain,
        {"module": "contract", "action": "getabi", "address": address},
    )
    result = payload.get("result")
    if not result or result == "Contract source code not verified":
        raise RuntimeError(f"ABI unavailable for {address} on {chain.name}")
    return json.loads(result)


def get_web3(chain: ChainSpec) -> Web3:
    urls: list[str] = []
    if chain.rpc_env_var and os.environ.get(chain.rpc_env_var):
        urls.append(os.environ[chain.rpc_env_var])
    urls.extend(chain.rpc_urls)

    last_error: Exception | None = None
    for rpc_url in urls:
        try:
            w3 = Web3(Web3.HTTPProvider(rpc_url, request_kwargs={"timeout": 30}))
            _ = w3.eth.block_number
            return w3
        except Exception as exc:
            last_error = exc
    raise RuntimeError(f"Unable to connect to {chain.name}") from last_error


def get_logs_chunked(
    w3: Web3,
    filter_params: dict[str, Any],
    start_block: int,
    end_block: int,
    max_block_span: int = 50_000,
) -> list[Any]:
    all_logs: list[Any] = []
    for chunk_start in range(start_block, end_block + 1, max_block_span):
        chunk_end = min(chunk_start + max_block_span - 1, end_block)
        params = dict(filter_params)
        params["fromBlock"] = chunk_start
        params["toBlock"] = chunk_end
        all_logs.extend(w3.eth.get_logs(params))
    return all_logs


def write_json(path: Path, payload: Any) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=False, default=str)


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, default=str))
            handle.write("\n")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    ensure_dir(path.parent)
    fieldnames: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row:
            if key not in seen:
                fieldnames.append(key)
                seen.add(key)

    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def maybe_int(value: str | int | None) -> int | None:
    if value is None:
        return None
    if isinstance(value, int):
        return value
    if value.startswith("0x"):
        return int(value, 16)
    return int(value)
