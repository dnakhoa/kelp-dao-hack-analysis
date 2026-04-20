from __future__ import annotations

import json
import sys
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (  # noqa: E402
    ARTIFACTS,
    CLAIM_CONFIDENCE,
    FLOWS_DIR,
    LENDING_DIR,
    PACKET_DIR,
    ROOT,
    ROUTES_DIR,
    write_csv,
    write_jsonl,
)


TEMPLATE_PATH = Path(__file__).with_name("report_template.md")
REPORT_PATH = ROOT / "REPORT_rsETH_Incident_2026.md"
CLAIMS_PATH = ARTIFACTS / "claim_registry.jsonl"
TIMELINE_PATH = ARTIFACTS / "timeline.csv"

ATTACKER_ROOT = "0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b"
CONSOLIDATION_WALLET = "0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fmt_amount(value: float | int, digits: int = 6) -> str:
    text = f"{float(value):,.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def fmt_usd(value: float | int) -> str:
    return f"${float(value):,.2f}"


def short_addr(address: str) -> str:
    return f"{address[:8]}...{address[-6:]}"


def short_tx(tx_hash: str) -> str:
    return f"{tx_hash[:10]}...{tx_hash[-8:]}"


def human_delta(seconds: int) -> str:
    remaining = abs(int(seconds))
    hours, remaining = divmod(remaining, 3600)
    minutes, seconds = divmod(remaining, 60)
    sign = "-" if int(seconds) < 0 else ""
    return f"{sign}{hours}h {minutes}m {seconds}s"


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    header_line = "| " + " | ".join(headers) + " |"
    divider = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([header_line, divider, *body])


def appendix_footer(
    conclusion: str,
    evidence_ids: list[str],
    confidence: str,
    remaining_gap: str | None = None,
) -> str:
    lines = [
        f"Conclusion: {conclusion}",
        f"Evidence: {', '.join(evidence_ids)}",
        f"Confidence: {confidence}",
    ]
    if remaining_gap:
        lines.append(f"Remaining gap: {remaining_gap}")
    return "\n".join(lines)


def event_description(edge: dict[str, Any]) -> str:
    edge_type = edge["edge_type"]
    if edge_type == "lockbox_release":
        return (
            f"Ethereum lockbox release delivered {fmt_amount(edge['amount_dec'])} rsETH to "
            f"{edge['to_address']}."
        )
    if edge_type == "internal_transfer" and edge["token"] == "rsETH":
        return (
            f"Exploit recipient split {fmt_amount(edge['amount_dec'])} rsETH to "
            f"{edge['to_address']}."
        )
    if edge_type == "internal_transfer" and edge["token"] == "ETH":
        return (
            f"{edge['from_address']} consolidated {fmt_amount(edge['amount_dec'])} ETH into "
            f"{CONSOLIDATION_WALLET}."
        )
    if edge_type == "collateral_deposit":
        return (
            f"{edge['from_address']} supplied {fmt_amount(edge['amount_dec'])} {edge['token']} "
            f"to Aave V3."
        )
    if edge_type == "borrow":
        return (
            f"{edge['to_address']} borrowed {fmt_amount(edge['amount_dec'])} {edge['token']} "
            f"from Aave V3."
        )
    if edge_type == "bridge_out":
        return (
            f"{edge['from_address']} bridged {fmt_amount(edge['amount_dec'])} rsETH out of Ethereum; "
            f"packet amount was {fmt_amount(edge.get('packet_amount_dec', edge['amount_dec']))} rsETH."
        )
    if edge_type == "swap":
        return (
            f"{edge['from_address']} swapped {fmt_amount(edge['amount_dec'])} {edge['token']} via MetaSwap."
        )
    return f"{edge_type}: {edge['tx_hash']}"


def build_timeline(
    exploit: dict[str, Any],
    source: dict[str, Any],
    edges: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = [
        {
            "timestamp": exploit["timestamp"],
            "timestamp_utc": exploit["timestamp_utc"],
            "chain": "Ethereum",
            "category": "exploit",
            "description": (
                f"EndpointV2.lzReceive executed tx {exploit['tx_hash']} and released "
                f"{fmt_amount(exploit['message']['payload_amount_dec'])} rsETH to {exploit['message']['payload_to']}."
            ),
            "tx_hash": exploit["tx_hash"],
            "block_number": exploit["block_number"],
            "evidence_id": "E-PACKET-001",
        }
    ]

    for edge in edges:
        rows.append(
            {
                "timestamp": edge["timestamp"],
                "timestamp_utc": edge["timestamp_utc"],
                "chain": edge["chain"],
                "category": edge["edge_type"],
                "description": event_description(edge),
                "tx_hash": edge["tx_hash"],
                "block_number": edge["block_number"],
                "evidence_id": "E-FLOW-001",
            }
        )

    source_packet = source.get("source_packet")
    if source_packet:
        rows.append(
            {
                "timestamp": source_packet["timestamp"],
                "timestamp_utc": source_packet["timestamp_utc"],
                "chain": "Unichain",
                "category": "source_validation",
                "description": (
                    f"Matching GUID source tx {source_packet['tx_hash']} appeared on Unichain with "
                    f"payload {fmt_amount(source_packet['payload_amount_dec'])} rsETH to "
                    f"{source_packet['payload_to']}."
                ),
                "tx_hash": source_packet["tx_hash"],
                "block_number": source_packet["block_number"],
                "evidence_id": "E-SOURCE-001",
            }
        )

    for row in source.get("nonce_neighborhood", []):
        if row["nonce"] == source_packet["nonce"]:
            continue
        rows.append(
            {
                "timestamp": row["timestamp"],
                "timestamp_utc": row["timestamp_utc"],
                "chain": "Unichain",
                "category": "nonce_neighborhood",
                "description": (
                    f"Nearby sender nonce {row['nonce']} carried {fmt_amount(row['payload_amount_dec'])} rsETH "
                    f"to {row['payload_to']}."
                ),
                "tx_hash": row["tx_hash"],
                "block_number": row["block_number"],
                "evidence_id": "E-SOURCE-001",
            }
        )

    return sorted(rows, key=lambda row: (row["timestamp"], row["chain"], row["category"], row["tx_hash"]))


def build_claim_registry(
    generated_at: str,
    packet: dict[str, Any],
    source: dict[str, Any],
    routes: list[dict[str, Any]],
    config_changes: dict[str, Any],
    edges: list[dict[str, Any]],
    cluster: dict[str, Any],
    lending: dict[str, Any],
) -> list[dict[str, Any]]:
    first_hops = [
        edge
        for edge in edges
        if edge["edge_type"] == "internal_transfer"
        and edge["token"] == "rsETH"
        and edge["from_address"].lower() == ATTACKER_ROOT.lower()
    ]
    aave_collateral = [edge for edge in edges if edge["edge_type"] == "collateral_deposit"]
    aave_borrows = [edge for edge in edges if edge["edge_type"] == "borrow"]
    bridge_edges = [edge for edge in edges if edge["edge_type"] == "bridge_out"]
    consolidation_edges = [
        edge
        for edge in edges
        if edge["edge_type"] == "internal_transfer"
        and edge["token"] == "ETH"
        and edge["to_address"].lower() == CONSOLIDATION_WALLET.lower()
    ]

    zero_shortfall = lending["scenario_totals"]["bridge_claim_zero"]["projected_shortfall_usd"]
    half_shortfall = lending["scenario_totals"]["bridge_claim_50pct"]["projected_shortfall_usd"]
    partial_shortfall = lending["scenario_totals"]["partial_recap"]["projected_shortfall_usd"]

    claims = [
        {
            "claim_id": "CLM-001",
            "claim_text": "Exploit tx 0x1ae232da... released 116,500 canonical Ethereum rsETH from the Kelp adapter to the attacker root address.",
            "confidence": "confirmed",
            "evidence_ids": ["E-PACKET-001", "E-PACKET-002"],
            "owner_stage": "packet_decode",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-002",
            "claim_text": "The inbound origin EID for the exploit was 30320, which the canonical case metadata resolves to Unichain.",
            "confidence": "confirmed",
            "evidence_ids": ["E-PACKET-001", "E-PACKET-002"],
            "owner_stage": "packet_decode",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-003",
            "claim_text": "The authoritative source-message status is source_event_present_but_economically_invalid.",
            "confidence": "confirmed",
            "evidence_ids": ["E-PACKET-002", "E-SOURCE-001"],
            "owner_stage": "source_validation",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-004",
            "claim_text": "A same-GUID Unichain tx exists, but it occurred 12h 38m 10s after the exploit and carried 0.001 rsETH to a different recipient.",
            "confidence": "confirmed",
            "evidence_ids": ["E-SOURCE-001"],
            "owner_stage": "source_validation",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-005",
            "claim_text": "Both exploit-direction routes, Ethereum->Unichain and Unichain->Ethereum, currently classify as red because each has one required DVN and zero optional DVNs.",
            "confidence": "confirmed",
            "evidence_ids": ["E-ROUTE-001"],
            "owner_stage": "route_security",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-006",
            "claim_text": "The focused exploit-window scan found no peer or ownership changes on the two local OApps, but endpoint-global delegate and library history was not exhaustively scanned.",
            "confidence": "confirmed",
            "evidence_ids": ["E-ROUTE-002"],
            "owner_stage": "config_change_scan",
            "open_dependencies": ["Endpoint-global delegate/library history remains intentionally out of scope for the fast canonical pipeline."],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-007",
            "claim_text": f"The attacker split exactly {fmt_amount(cluster['totals']['first_hop_rseth_dec'])} rsETH across seven first-hop wallets.",
            "confidence": "confirmed",
            "evidence_ids": ["E-FLOW-001", "E-FLOW-002"],
            "owner_stage": "flow_reconstruction",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-008",
            "claim_text": (
                f"Aave V3 Ethereum received {fmt_amount(cluster['totals']['aave_collateral_rseth_dec'])} rsETH of attacker collateral and emitted "
                f"{fmt_amount(sum(edge['amount_dec'] for edge in aave_borrows))} WETH borrow events."
            ),
            "confidence": "confirmed",
            "evidence_ids": ["E-FLOW-001", "E-FLOW-002", "E-LEND-001"],
            "owner_stage": "flow_reconstruction",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-009",
            "claim_text": (
                f"Six bridge-out transactions moved {fmt_amount(cluster['totals']['bridged_rseth_dec'])} rsETH out of the first-hop wallets; "
                f"their LayerZero packet amounts sum to {fmt_amount(cluster['totals'].get('bridged_packet_rseth_dec', cluster['totals']['bridged_rseth_dec']))} rsETH."
            ),
            "confidence": "confirmed",
            "evidence_ids": ["E-FLOW-001", "E-FLOW-002"],
            "owner_stage": "flow_reconstruction",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-010",
            "claim_text": f"{fmt_amount(cluster['totals']['consolidated_eth_dec'])} ETH was consolidated into 0x5d3919... from first-hop wallets.",
            "confidence": "confirmed",
            "evidence_ids": ["E-FLOW-001", "E-FLOW-002"],
            "owner_stage": "flow_reconstruction",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-011",
            "claim_text": (
                f"At snapshot block 24908370, projected Aave shortfall ranges from {fmt_usd(0)} under the full-recovery scenarios "
                f"to {fmt_usd(zero_shortfall)} under bridge_claim_zero."
            ),
            "confidence": "confirmed",
            "evidence_ids": ["E-LEND-001"],
            "owner_stage": "lending_scenarios",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-012",
            "claim_text": (
                f"Scenario sensitivity remains steep: bridge_claim_50pct implies {fmt_usd(half_shortfall)} projected shortfall, "
                f"while partial_recap implies {fmt_usd(partial_shortfall)}."
            ),
            "confidence": "confirmed",
            "evidence_ids": ["E-LEND-001"],
            "owner_stage": "lending_scenarios",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-013",
            "claim_text": "The current artifacts do not support the simpler narrative that no source-side event existed at all.",
            "confidence": "confirmed",
            "evidence_ids": ["E-SOURCE-001"],
            "owner_stage": "source_validation",
            "open_dependencies": [],
            "last_checked_at": generated_at,
        },
        {
            "claim_id": "CLM-014",
            "claim_text": "The exact reason Ethereum accepted a message that predates the later same-GUID Unichain tx cannot be resolved from public on-chain artifacts alone.",
            "confidence": "open",
            "evidence_ids": ["E-SOURCE-001", "E-ROUTE-001", "E-ROUTE-002"],
            "owner_stage": "report_generation",
            "open_dependencies": ["Need verifier-worker, DVN, executor, or operator-side logs to close the packet-ordering gap."],
            "last_checked_at": generated_at,
        },
    ]

    for claim in claims:
        if claim["confidence"] not in CLAIM_CONFIDENCE:
            raise ValueError(f"Invalid claim confidence: {claim}")

    return claims


def main() -> None:
    generated_at = datetime.now(UTC).replace(microsecond=0).isoformat()

    exploit = load_json(PACKET_DIR / "exploit_decode.json")
    packet = load_json(PACKET_DIR / "canonical_packet.json")
    source = load_json(PACKET_DIR / "source_validation.json")
    routes = load_json(ROUTES_DIR / "route_matrix.json")
    config_changes = load_json(ROUTES_DIR / "config_changes.json")
    edges = load_json(FLOWS_DIR / "flow_edges.json")
    cluster = load_json(FLOWS_DIR / "cluster_summary.json")
    lending = load_json(LENDING_DIR / "scenario_exposures.json")

    timeline_rows = build_timeline(exploit, source, edges)
    write_csv(TIMELINE_PATH, timeline_rows)

    claims = build_claim_registry(
        generated_at,
        packet,
        source,
        routes,
        config_changes,
        edges,
        cluster,
        lending,
    )
    write_jsonl(CLAIMS_PATH, claims)

    route_by_direction = {row["direction"]: row for row in routes}
    eth_uni = route_by_direction["Ethereum->Unichain"]
    uni_eth = route_by_direction["Unichain->Ethereum"]
    eth_arb = route_by_direction["Ethereum->Arbitrum"]

    first_hops = sorted(
        [
            edge
            for edge in edges
            if edge["edge_type"] == "internal_transfer"
            and edge["token"] == "rsETH"
            and edge["from_address"].lower() == ATTACKER_ROOT.lower()
        ],
        key=lambda edge: (-float(edge["amount_dec"]), edge["to_address"]),
    )
    aave_supply_edges = [edge for edge in edges if edge["edge_type"] == "collateral_deposit"]
    aave_borrow_edges = [edge for edge in edges if edge["edge_type"] == "borrow"]
    bridge_edges = [edge for edge in edges if edge["edge_type"] == "bridge_out"]
    consolidation_edges = sorted(
        [
            edge
            for edge in edges
            if edge["edge_type"] == "internal_transfer"
            and edge["token"] == "ETH"
            and edge["to_address"].lower() == CONSOLIDATION_WALLET.lower()
        ],
        key=lambda edge: (-float(edge["amount_dec"]), edge["from_address"]),
    )
    swap_edges = [edge for edge in edges if edge["edge_type"] == "swap"]

    aave_supply_by_wallet: dict[str, float] = defaultdict(float)
    aave_borrow_by_wallet: dict[str, float] = defaultdict(float)
    for edge in aave_supply_edges:
        aave_supply_by_wallet[edge["from_address"]] += float(edge["amount_dec"])
    for edge in aave_borrow_edges:
        aave_borrow_by_wallet[edge["to_address"]] += float(edge["amount_dec"])

    snapshot_by_wallet = {
        row["wallet"].lower(): row for row in lending["wallet_snapshots"]
    }
    lending_row_by_wallet_and_scenario = {
        (row["user_address"].lower(), row["scenario_name"]): row
        for row in lending["rows"]
    }

    report_timeline = md_table(
        ["UTC timestamp", "Event", "Evidence"],
        [
            [
                exploit["timestamp_utc"],
                "Ethereum EndpointV2 accepted the exploit message and released 116,500 rsETH to the attacker root.",
                "E-PACKET-001",
            ],
            [
                f"{first_hops[0]['timestamp_utc']} to {first_hops[-1]['timestamp_utc']}",
                "The attacker split the released rsETH across seven first-hop wallets.",
                "E-FLOW-001",
            ],
            [
                f"{aave_supply_edges[0]['timestamp_utc']} to {aave_supply_edges[-1]['timestamp_utc']}",
                "Two first-hop wallets supplied 53,400 rsETH to Aave V3 Ethereum.",
                "E-FLOW-001, E-LEND-001",
            ],
            [
                f"{aave_borrow_edges[0]['timestamp_utc']} to {aave_borrow_edges[-1]['timestamp_utc']}",
                "Those wallets borrowed 52,834.498769 WETH in five borrow events.",
                "E-FLOW-001",
            ],
            [
                f"{bridge_edges[0]['timestamp_utc']} to {bridge_edges[-1]['timestamp_utc']}",
                "Six bridge-out transactions moved 39,742.795185625677 rsETH out of the first-hop wallets.",
                "E-FLOW-001, E-FLOW-002",
            ],
            [
                f"{consolidation_edges[0]['timestamp_utc']} to {consolidation_edges[-1]['timestamp_utc']}",
                "75,700.74742353575 ETH was consolidated into the shared post-borrow wallet.",
                "E-FLOW-001, E-FLOW-002",
            ],
            [
                swap_edges[0]["timestamp_utc"],
                "One confirmed MetaSwap transaction exchanged 3,905.849046033 wstETH.",
                "E-FLOW-001",
            ],
            [
                source["source_packet"]["timestamp_utc"],
                "A same-GUID source tx appeared later on Unichain with a 0.001 rsETH payload to a different recipient.",
                "E-SOURCE-001",
            ],
            [
                source["nonce_neighborhood"][-1]["timestamp_utc"],
                "Nonce 309 shows the sender remained active after the same-GUID tx.",
                "E-SOURCE-001",
            ],
        ],
    )

    first_hop_table = md_table(
        ["Wallet", "rsETH", "Tx hash"],
        [
            [row["to_address"], fmt_amount(row["amount_dec"]), row["tx_hash"]]
            for row in first_hops
        ],
    )

    route_table = md_table(
        [
            "Direction",
            "Local OApp",
            "Remote peer",
            "Required / optional DVNs",
            "Confirmations",
            "Executor",
            "Risk",
        ],
        [
            [
                row["direction"],
                row["local_oapp"],
                row["remote_peer"],
                f"{row['required_dvn_count']} / {row['optional_dvn_count']}",
                str(row["confirmations"]),
                row["executor"],
                row["risk_class"],
            ]
            for row in routes
        ],
    )

    config_change_rows = [
        [
            row["chain"],
            row["target"],
            row["event_name"],
            str(row["block_number"]),
            row["tx_hash"] or "-",
            row["timestamp_utc"] or "-",
        ]
        for row in config_changes["config_changes"]
    ]
    config_change_table = md_table(
        ["Chain", "Target", "Event", "Block", "Tx hash", "Timestamp UTC"],
        config_change_rows,
    )

    aave_wallet_table = md_table(
        [
            "Wallet",
            "Supplied rsETH",
            "Borrow events WETH",
            "Snapshot debt WETH",
            "Health factor",
        ],
        [
            [
                snapshot_by_wallet[wallet.lower()]["wallet"],
                fmt_amount(aave_supply_by_wallet[wallet]),
                fmt_amount(aave_borrow_by_wallet[wallet]),
                fmt_amount(
                    lending_row_by_wallet_and_scenario[(wallet.lower(), "bridge_claim_zero")]["debt_amount"]
                ),
                fmt_amount(snapshot_by_wallet[wallet.lower()]["health_factor_onchain"], 9),
            ]
            for wallet in sorted(aave_supply_by_wallet)
        ],
    )

    bridge_table = md_table(
        [
            "Wallet",
            "Wallet outflow rsETH",
            "Packet amount rsETH",
            "Arrival tx",
            "Ethereum tx",
        ],
        [
            [
                row["from_address"],
                fmt_amount(row["amount_dec"]),
                fmt_amount(row.get("packet_amount_dec", row["amount_dec"])),
                row.get("arrival_tx_hash") or "unresolved",
                row["tx_hash"],
            ]
            for row in bridge_edges
        ],
    )

    consolidation_table = md_table(
        ["From wallet", "ETH", "Tx hash"],
        [
            [row["from_address"], fmt_amount(row["amount_dec"]), row["tx_hash"]]
            for row in consolidation_edges
        ],
    )

    scenario_table = md_table(
        ["Scenario", "Recoverable collateral USD", "Projected shortfall USD"],
        [
            [
                name,
                fmt_usd(lending["scenario_totals"][name]["recoverable_collateral_value_usd"]),
                fmt_usd(lending["scenario_totals"][name]["projected_shortfall_usd"]),
            ]
            for name in (
                "native_mainnet_full",
                "bridge_claim_full",
                "bridge_claim_50pct",
                "bridge_claim_zero",
                "partial_recap",
            )
        ],
    )

    evidence_index = md_table(
        ["Evidence ID", "Path", "Purpose"],
        [
            ["E-PACKET-001", "artifacts/packet/exploit_decode.json", "Decoded Ethereum exploit receive, event table, and adapter reconciliation."],
            ["E-PACKET-002", "artifacts/packet/canonical_packet.json", "Canonical packet row used for report top-line facts."],
            ["E-SOURCE-001", "artifacts/packet/source_validation.json", "Unichain source search, comparison matrix, and nonce neighborhood."],
            ["E-ROUTE-001", "artifacts/routes/route_matrix.json", "Directional route security matrix with DVNs, libraries, executor, and risk class."],
            ["E-ROUTE-002", "artifacts/routes/config_changes.json", "Focused peer and ownership window scan plus endpoint scan limitation notes."],
            ["E-FLOW-001", "artifacts/flows/flow_edges.json", "Canonical attacker flow edges, including Aave, bridge, swap, and consolidation paths."],
            ["E-FLOW-002", "artifacts/flows/cluster_summary.json", "Cluster rules and totals used in the readable narrative."],
            ["E-LEND-001", "artifacts/lending/scenario_exposures.json", "Snapshot wallet states, health-factor validation, and scenario shortfall math."],
            ["E-TIME-001", "artifacts/timeline.csv", "Machine-readable timeline assembled from canonical packet and flow artifacts."],
            ["E-CLAIM-001", "artifacts/claim_registry.jsonl", "Claim registry for the report's top-line factual statements."],
        ],
    )

    snippet_packet = """```python
def decode_lz_message(message: bytes, shared_decimals: int) -> dict[str, object]:
    return {
        "payload_to": "0x" + message[:32][-20:].hex(),
        "payload_amount_raw": int.from_bytes(message[32:40], "big"),
        "payload_amount_dec": int.from_bytes(message[32:40], "big") / (10**shared_decimals),
        "payload_hex": "0x" + message.hex(),
    }
```"""

    snippet_source = """```python
comparisons = {
    "payload_hash_match": source_packet.payload_hash.lower() == exploit_payload_hash.lower(),
    "payload_to_match": source_packet.payload_to.lower() == exploit["message"]["payload_to"].lower(),
    "payload_amount_match": source_packet.payload_amount_raw == exploit["message"]["payload_amount_raw"],
    "source_precedes_destination": source_packet.timestamp <= exploit["timestamp"],
    "economic_debit_match": source_packet.amount_sent_ld_raw == exploit["message"]["payload_amount_raw"] * 10**12,
}

if comparisons["guid_match"] and comparisons["nonce_match"] and comparisons["sender_match"]:
    if comparisons["payload_hash_match"] and comparisons["payload_to_match"] and comparisons["payload_amount_match"] and comparisons["source_precedes_destination"]:
        status = "valid_source_event_present"
    else:
        status = "source_event_present_but_economically_invalid"
```"""

    snippet_route = """```python
def classify_risk(required_count: int, optional_count: int) -> str:
    if required_count == 1 and optional_count == 0:
        return "red"
    if required_count == 1:
        return "orange"
    if required_count == 2 and optional_count == 0:
        return "yellow"
    return "green"
```"""

    snippet_flow = """```python
packet_amount_raw = int.from_bytes(message[32:40], "big")
packet_amount_ld_raw = packet_amount_raw * 10**12
if dst_eid == 30110:
    arrival_tx_hash, arrival_block = arbitrum_arrival_lookup(wallet, packet_amount_ld_raw)
```"""

    snippet_lending = """```python
recomputed_hf = (
    (total_collateral_base / 1e8)
    * (current_liquidation_threshold / 10_000)
    / (total_debt_base / 1e8)
)
recoverable_collateral_value_usd = collateral_value_usd * recovery_factor / liquidation_bonus_multiplier
projected_shortfall_usd = max(0.0, debt_value_usd - recoverable_collateral_value_usd)
```"""

    part_one = f"""## Part I. Explanation and Evidence

### Executive Summary

On **2026-04-18 17:35:35 UTC**, Ethereum tx `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222` called LayerZero `EndpointV2.lzReceive` and released **116,500 canonical rsETH** from Kelp's Ethereum adapter `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` to attacker root `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b`. The adapter's balance dropped from **116,723.5206355 rsETH** to **223.5206355 rsETH**, and the ERC20 transfer log matches the same amount. This was a real lockbox release on Ethereum, not just a notional message decode.  
Evidence: E-PACKET-001, E-PACKET-002

The most important correction to the earlier deep-dive narrative is on the source side. The canonical source search now finds a real Unichain tx with the same GUID and nonce, but it appears **12h 38m 10s after** the Ethereum exploit and carries only **0.001 rsETH** to a different recipient. That combination makes the authoritative status `source_event_present_but_economically_invalid`. In other words, the current artifact set does **not** support the simpler story that no source-side event existed at all, but it also does **not** validate the exploit delivery as a legitimate source-chain send.  
Evidence: E-SOURCE-001, E-PACKET-002

The route-security proof is still severe. The relevant Ethereum and Unichain directions both resolve to **red** because each currently shows **1 required DVN, 0 optional DVNs, and 42 confirmations**. That route shape helps explain how a single acceptance failure could move directly into a lockbox release. Downstream, Aave turned the bridge failure into lender exposure when the attacker posted **53,400 rsETH** as collateral and borrowed **52,834.498769 WETH** through five borrow events.  
Evidence: E-ROUTE-001, E-FLOW-001, E-FLOW-002, E-LEND-001

### Timeline

{report_timeline}

Evidence: E-TIME-001

### What Happened On Chain

At the field level, the exploit message claimed `src_eid = 30320`, `sender = 0xc3eacf0612346366db554c991d7858716db09f58`, `nonce = 308`, and `receiver = 0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3`. Its payload decoded to recipient `0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b` and raw packet amount `116500000000`, which is **116,500.0** at six shared decimals. The actual ERC20 transfer emitted **116500000000000000000000** wei-style token units, again equal to **116,500 rsETH** at 18 token decimals. Keeping those two amount domains separate matters: `amountSD` proved what the packet asked for, while the ERC20 transfer proved what the lockbox really released.  
Evidence: E-PACKET-001

The attacker immediately fanned the released rsETH out across seven first-hop wallets. Two of those wallets then deposited collateral into Aave, five borrow events drew WETH, six bridge-out transactions pushed rsETH toward Arbitrum, and six ETH consolidation transfers routed proceeds into shared wallet `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc`. One additional confirmed MetaSwap transaction exchanged **3,905.849046033 wstETH**.  
Evidence: E-FLOW-001, E-FLOW-002

### Exploit Mechanism

The route proof shows that the exploit corridor was not a generic multi-verifier path. `Ethereum->Unichain` and `Unichain->Ethereum` both point to Kelp-controlled peers, both use a single required DVN and zero optional DVNs, and both classify as red under the deterministic route-risk rules baked into the canonical collector. That is the strongest on-chain explanation for why one accepted message could become one lockbox release.  
Evidence: E-ROUTE-001

What the current on-chain evidence cannot do by itself is explain the packet-ordering anomaly. The later Unichain tx matches the exploit GUID, sender, nonce, and destination receiver, but it fails the payload hash, recipient, amount, timing, and economic-debit checks. So the disciplined conclusion is narrower than the prevailing public shorthand: the report can confirm a destination-side release and a same-GUID later source artifact, but it cannot yet close the gap between them without off-chain verifier or operator logs.  
Evidence: E-SOURCE-001  
Confidence: strong_inference

### Where Value Moved

The first-hop split was exact and exhaustive:

{first_hop_table}

From there, the attacker used three main value paths. First, **53,400 rsETH** entered Aave and supported **52,834.498769 WETH** of borrow events. Second, six Ethereum bridge-out transactions moved **39,742.795185625677 rsETH** out of first-hop wallets, while the corresponding LayerZero packet amounts summed to **39,742.795185 rsETH**. The difference is sub-shared-decimal dust, not a contradiction. Third, **75,700.74742353575 ETH** was consolidated into the shared wallet, which is the clearest post-borrow aggregation point in the regenerated flow graph.  
Evidence: E-FLOW-001, E-FLOW-002, E-LEND-001

### Who Is Exposed / Who Likely Bears Loss

At snapshot block **24908370**, the two attacker-controlled Aave accounts held **53,400.00000000087 rsETH** of collateral against **52,834.52102047175 WETH** of variable debt, with health factors still just above 1.0 because the collateral had not yet been haircut in the scenario model. Under `native_mainnet_full` and `bridge_claim_full`, modeled projected shortfall is **$0.00**. Under `bridge_claim_50pct`, projected shortfall rises to **$62,117,637.09**. Under `bridge_claim_zero`, it reaches **$124,939,376.89**. Under `partial_recap`, it lands at **$30,706,767.19**.  
Evidence: E-LEND-001

The strongest evidence-backed exposure statement is therefore: **Aave lenders were the immediate balance-sheet shock absorber, while final loss allocation still depends on how bridge claims are honored.** If native mainnet backing is honored in full, the modeled Aave shortfall closes. If the affected bridge inventory is not made whole, the loss concentrates in the downstream lender stack and any holders relying on bridged recoverability.  
Evidence: E-LEND-001, E-FLOW-001  
Confidence: strong_inference

### Responsibility Map

{md_table(
    ["Actor", "Evidence-backed role", "Confidence"],
    [
        ["Attacker cluster", "Executed the exploit receive, seven-wallet split, Aave collateralization, WETH borrows, Arbitrum bridge-outs, and ETH consolidation.", "confirmed"],
        ["Kelp rsETH route owners", "Owned the local OApps, peer mappings, and the single-required-DVN route shape visible in the canonical route matrix.", "confirmed"],
        ["LayerZero verification path", "Accepted the exploit delivery on a red corridor; the on-chain artifacts do not explain the later same-GUID Unichain mismatch without off-chain logs.", "strong_inference"],
        ["Aave V3 Ethereum", "Did not originate the exploit, but supplied the borrow surface that converted released rsETH into good assets.", "strong_inference"],
    ],
)}

Evidence: E-ROUTE-001, E-FLOW-001, E-LEND-001

### Open Questions

- Why does a same-GUID Unichain tx appear **after** the Ethereum exploit with a different recipient and amount?
- Was the later Unichain tx a replay, a delayed emission, or a distinct operational artifact that reused the same GUID?
- Are there verifier-worker, DVN, executor, or operator-side logs that can explain why the Ethereum destination accepted the exploit delivery before the later same-GUID Unichain tx exists on chain?
- How will Kelp, bridge counterparties, and downstream protocols allocate recovery between native mainnet rsETH and bridged rsETH claimants?
- Would a broader endpoint-global event scan uncover delegate, library, or ULN changes outside the focused window that matter for this incident?

Evidence: E-SOURCE-001, E-ROUTE-002  
Confidence: open
"""

    part_two = f"""## Part II. Forensic Technical Appendix

### Exact Exploit Tx Decode And Event Reconciliation

{md_table(
    ["Field", "Value"],
    [
        ["Ethereum tx hash", exploit["tx_hash"]],
        ["Block / UTC", f"{exploit['block_number']} / {exploit['timestamp_utc']}"],
        ["Endpoint", "0x1a44076050125825900e736c501f859c50fE728c"],
        ["Origin src_eid / src_chain", f"{exploit['origin']['src_eid']} / {exploit['origin']['src_chain']}"],
        ["Origin sender", exploit["origin"]["sender_address"]],
        ["Origin nonce", str(exploit["origin"]["nonce"])],
        ["Receiver", exploit["receiver"]],
        ["GUID", exploit["guid"]],
        ["Payload recipient", exploit["message"]["payload_to"]],
        ["Payload amount raw", str(exploit["message"]["payload_amount_raw"])],
        ["Payload amount display", fmt_amount(exploit["message"]["payload_amount_dec"]) + " rsETH"],
        ["Adapter balance before", fmt_amount(exploit["reconciliation"]["adapter_balance_before_raw"] / 1e18) + " rsETH"],
        ["Adapter balance after", fmt_amount(exploit["reconciliation"]["adapter_balance_after_raw"] / 1e18) + " rsETH"],
        ["Adapter balance delta", fmt_amount(exploit["reconciliation"]["adapter_balance_delta_dec"]) + " rsETH"],
        ["Transfer sum", fmt_amount(exploit["reconciliation"]["token_transfer_sum_dec"]) + " rsETH"],
    ],
)}

{md_table(
    ["Log index", "Emitter", "Event", "Details"],
    [
        [
            str(row["log_index"]),
            row["address"],
            row["event_name"],
            (
                f"from={row['from_address']}, to={row['to_address']}, amount={fmt_amount(row['amount_dec'])} rsETH"
                if row["event_name"] == "Transfer"
                else "-"
            ),
        ]
        for row in exploit["event_table"]
    ],
)}

{appendix_footer(
    "The Ethereum exploit execution is fully reconciled: one inbound message decode, one lockbox transfer, and a 116,500 rsETH adapter balance drop all line up in the same receipt.",
    ["E-PACKET-001", "E-PACKET-002"],
    "confirmed",
)}

### Source-Chain Validation Workflow And Result

Validation workflow:

1. Search Unichain logs for `OFTSent` rows keyed by the exploit GUID.
2. Build a source-packet object from the matching tx by decoding `PacketSent` and `OFTSent`.
3. Compare GUID, nonce, sender, receiver, payload hash, payload recipient, payload amount, packet ordering, and economic debit.
4. Classify the result as `valid_source_event_present`, `source_event_missing`, `source_event_present_but_economically_invalid`, or `insufficient_evidence`.

{md_table(
    ["Comparison", "Result"],
    [
        ["GUID match", str(source["comparisons"]["guid_match"]).lower()],
        ["Nonce match", str(source["comparisons"]["nonce_match"]).lower()],
        ["Sender match", str(source["comparisons"]["sender_match"]).lower()],
        ["Receiver match", str(source["comparisons"]["receiver_match"]).lower()],
        ["Payload hash match", str(source["comparisons"]["payload_hash_match"]).lower()],
        ["Payload recipient match", str(source["comparisons"]["payload_to_match"]).lower()],
        ["Payload amount match", str(source["comparisons"]["payload_amount_match"]).lower()],
        ["Source precedes destination", str(source["comparisons"]["source_precedes_destination"]).lower()],
        ["Economic debit match", str(source["comparisons"]["economic_debit_match"]).lower()],
        ["Time delta", f"{source['comparisons']['time_delta_seconds']} seconds"],
    ],
)}

{md_table(
    ["Source field", "Value"],
    [
        ["Status", source["status"]],
        ["Source tx hash", source["source_packet"]["tx_hash"]],
        ["Source block / UTC", f"{source['source_packet']['block_number']} / {source['source_packet']['timestamp_utc']}"],
        ["GUID", source["source_packet"]["guid"]],
        ["Nonce", str(source["source_packet"]["nonce"])],
        ["Payload recipient", source["source_packet"]["payload_to"]],
        ["Payload amount", fmt_amount(source["source_packet"]["payload_amount_dec"]) + " rsETH"],
        ["Economic debit", fmt_amount(source["source_packet"]["amount_sent_ld_dec"]) + " rsETH"],
        ["Ethereum exploit delta", human_delta(source["comparisons"]["time_delta_seconds"]) + " later"],
    ],
)}

{appendix_footer(
    "A same-GUID source event exists on Unichain, but it is later, smaller, and semantically different from the exploit delivery, so the only supported classification is source_event_present_but_economically_invalid.",
    ["E-SOURCE-001", "E-PACKET-002"],
    "confirmed",
    "Explaining the ordering mismatch requires off-chain worker or operator logs.",
)}

### Full Kelp Route-Security Proof

{route_table}

Key route facts:

- `30320` resolves to **Unichain**, not Sei.
- The exploit corridor is `Unichain -> Ethereum`, with local OApp `0xc3eACf0612346366Db554C991D7858716db09f58` on Unichain and remote peer `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` on Ethereum.
- The reverse maintenance corridor `Ethereum -> Unichain` is also red and uses one required DVN with no optional DVNs.
- The same red pattern appears on the observed `Ethereum -> Arbitrum` route as well.

{appendix_footer(
    "The canonical route matrix proves the relevant Kelp rsETH directions are all single-required-DVN routes with no optional fallback, which deterministically classifies them as red.",
    ["E-ROUTE-001"],
    "confirmed",
)}

### Config-Change Analysis

Focused exploit-window rows:

{config_change_table}

Interpretation:

- The collector found no ownership or peer changes on the two incident OApps inside the focused exploit windows.
- The endpoint rows are explicit limitation notes, not historical change events.
- Historical endpoint-global delegate, library, and ULN event scans were intentionally not expanded into the canonical fast pipeline because those endpoint contracts emit very high-volume global events.

{appendix_footer(
    "No OApp-level peer or ownership change was found in the focused exploit windows, but the endpoint-global change history is still an open perimeter rather than a closed proof of no change.",
    ["E-ROUTE-002"],
    "confirmed",
    "An exhaustive endpoint-global event backfill would be needed to fully close delegate and library history.",
)}

### Attacker Cluster And Flow-Edge Reconstruction

First-hop rsETH distribution:

{first_hop_table}

Aave usage by wallet:

{aave_wallet_table}

Bridge-out reconstruction:

{bridge_table}

ETH consolidation:

{consolidation_table}

Confirmed swap:

{md_table(
    ["Wallet", "Token", "Amount", "Tx hash"],
    [[swap_edges[0]["from_address"], swap_edges[0]["token"], fmt_amount(swap_edges[0]["amount_dec"]), swap_edges[0]["tx_hash"]]],
)}

Cluster rules enforced by the canonical flow stage:

- A first-hop wallet joins the attacker cluster only if it received a non-zero rsETH transfer directly from the exploit root.
- The consolidation wallet joins only because first-hop wallets sent it native ETH directly.
- A bridge-out edge is recorded only when the Ethereum receipt contains both the token transfer out of the first-hop wallet and a LayerZero `PacketSent` log.

{appendix_footer(
    "The reconstructed attacker path is now specific: seven first hops, two Aave collateral accounts, six bridge-outs, one confirmed swap, and one shared ETH consolidation wallet.",
    ["E-FLOW-001", "E-FLOW-002", "E-LEND-001"],
    "confirmed",
)}

### Aave Reserve And Shortfall Math

Snapshot reserve inputs:

- Snapshot block: `24908370`
- Oracle prices: rsETH = `{fmt_amount(lending['validations']['oracle_prices_usd']['rsETH'], 8)} USD`, WETH = `{fmt_amount(lending['validations']['oracle_prices_usd']['WETH'], 8)} USD`
- Liquidation bonus: `{lending['validations']['liquidation_bonus_bps']} bps` -> multiplier `{fmt_amount(lending['validations']['liquidation_bonus_bps'] / 10_000, 6)}`
- Health-factor validation passed: `{str(lending['validations']['health_factor_matches_formula']).lower()}`

Shortfall formula used by the canonical analyzer:

```text
recoverable_collateral_value_usd = collateral_value_usd * recovery_factor / liquidation_bonus_multiplier
projected_shortfall_usd = max(0, debt_value_usd - recoverable_collateral_value_usd)
```

Scenario matrix:

{scenario_table}

{appendix_footer(
    "At the chosen snapshot, Aave has no modeled shortfall if full collateral value is honored, but the shortfall scales rapidly as bridge recovery falls: 50% recovery implies roughly $62.12M and zero recovery implies roughly $124.94M.",
    ["E-LEND-001"],
    "confirmed",
)}

### Selected Runnable Code Snippets And Formulas

Snippet source: `code/decoders/canonical_packet.py`

{snippet_packet}

Snippet source: `code/collectors/canonical_source_validation.py`

{snippet_source}

Snippet source: `code/collectors/canonical_routes.py`

{snippet_route}

Snippet source: `code/analyzers/canonical_flows.py`

{snippet_flow}

Snippet source: `code/analyzers/canonical_lending.py`

{snippet_lending}

{appendix_footer(
    "The selected snippets are enough to reproduce the report's key conclusions: packet decoding, source classification, red-route tagging, bridge arrival reconciliation, and Aave shortfall math.",
    ["E-PACKET-001", "E-SOURCE-001", "E-ROUTE-001", "E-FLOW-001", "E-LEND-001"],
    "confirmed",
)}

### Artifact Index With Paths And Evidence IDs

{evidence_index}

Code paths most directly used in this report:

- `code/decoders/canonical_packet.py`
- `code/collectors/canonical_source_validation.py`
- `code/collectors/canonical_routes.py`
- `code/analyzers/canonical_flows.py`
- `code/analyzers/canonical_lending.py`
- `code/reporting/generate_incident_report.py`
- `code/reporting/report_qa.py`

{appendix_footer(
    "The report is fully anchored to the canonical artifacts listed above, and the claim registry ties top-line statements back to those evidence IDs.",
    ["E-PACKET-001", "E-SOURCE-001", "E-ROUTE-001", "E-FLOW-001", "E-LEND-001", "E-TIME-001", "E-CLAIM-001"],
    "confirmed",
)}
"""

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    rendered = (
        template.replace("{{GENERATED_AT_UTC}}", generated_at)
        .replace("{{MESSAGE_STATUS}}", packet["message_validity_status"])
        .replace("{{PART_I}}", part_one)
        .replace("{{PART_II}}", part_two)
    )
    REPORT_PATH.write_text(rendered.rstrip() + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
