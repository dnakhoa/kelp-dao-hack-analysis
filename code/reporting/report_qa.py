from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import (  # noqa: E402
    ARTIFACTS,
    CLAIM_CONFIDENCE,
    FLOWS_DIR,
    LENDING_DIR,
    PACKET_DIR,
    ROOT,
    ROUTES_DIR,
)


REPORT_PATH = ROOT / "REPORT_rsETH_Incident_2026.md"
CLAIMS_PATH = ARTIFACTS / "claim_registry.jsonl"
TIMELINE_PATH = ARTIFACTS / "timeline.csv"


def load_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def main() -> None:
    exploit = load_json(PACKET_DIR / "exploit_decode.json")
    packet = load_json(PACKET_DIR / "canonical_packet.json")
    source = load_json(PACKET_DIR / "source_validation.json")
    routes = load_json(ROUTES_DIR / "route_matrix.json")
    config_changes = load_json(ROUTES_DIR / "config_changes.json")
    edges = load_json(FLOWS_DIR / "flow_edges.json")
    cluster = load_json(FLOWS_DIR / "cluster_summary.json")
    lending = load_json(LENDING_DIR / "scenario_exposures.json")
    claims = load_jsonl(CLAIMS_PATH)
    timeline_text = TIMELINE_PATH.read_text(encoding="utf-8")
    report_text = REPORT_PATH.read_text(encoding="utf-8")

    assert exploit["receiver"] == "0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3"
    assert exploit["message"]["payload_amount_raw"] == 116500000000
    assert abs(exploit["message"]["payload_amount_dec"] - 116500.0) < 1e-9
    assert abs(exploit["reconciliation"]["token_transfer_sum_dec"] - 116500.0) < 1e-9

    assert packet["src_eid"] == 30320
    assert packet["src_chain"] == "Unichain"
    assert packet["message_validity_status"] == "source_event_present_but_economically_invalid"

    assert source["status"] in {
        "valid_source_event_present",
        "source_event_missing",
        "source_event_present_but_economically_invalid",
        "insufficient_evidence",
    }
    neighborhood_keys = [
        (row["nonce"], row["block_number"], row["tx_hash"])
        for row in source["nonce_neighborhood"]
    ]
    assert neighborhood_keys == sorted(neighborhood_keys)
    assert len(neighborhood_keys) == len(set(neighborhood_keys))

    directions = [row["direction"] for row in routes]
    assert all(direction for direction in directions)
    assert len(directions) == len(set(directions))
    assert {"Ethereum->Unichain", "Unichain->Ethereum"}.issubset(set(directions))
    assert all("risk_class" in row for row in routes)
    assert next(row for row in routes if row["direction"] == "Ethereum->Unichain")["risk_class"] == "red"
    assert next(row for row in routes if row["direction"] == "Unichain->Ethereum")["risk_class"] == "red"

    oapp_window_changes = [
        row for row in config_changes["config_changes"] if row["event_name"] != "EndpointWindowNote"
    ]
    assert len(oapp_window_changes) == 0

    first_hop_total = sum(
        float(edge["amount_dec"])
        for edge in edges
        if edge["edge_type"] == "internal_transfer"
        and edge["token"] == "rsETH"
        and edge["from_address"].lower() == "0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b"
    )
    assert abs(first_hop_total - 116500.0) < 1e-9

    dedupe_keys = [
        (
            edge["edge_type"],
            edge["tx_hash"],
            edge["from_address"],
            edge["to_address"],
            edge["token"],
            int(edge["amount_raw"]),
        )
        for edge in edges
    ]
    assert len(dedupe_keys) == len(set(dedupe_keys))

    first_hop_wallets = {
        edge["to_address"].lower()
        for edge in edges
        if edge["edge_type"] == "internal_transfer"
        and edge["token"] == "rsETH"
        and edge["from_address"].lower() == "0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b"
    }
    assert len(first_hop_wallets) == 7

    aave_supply_wallets = {
        edge["from_address"].lower() for edge in edges if edge["edge_type"] == "collateral_deposit"
    }
    lending_wallets = {
        row["wallet"].lower() for row in lending["wallet_snapshots"]
    }
    assert aave_supply_wallets == lending_wallets

    assert abs(cluster["totals"]["aave_collateral_rseth_dec"] - 53400.0) < 1e-9
    assert abs(cluster["totals"]["bridged_packet_rseth_dec"] - 39742.795185) < 1e-9
    assert abs(cluster["totals"]["bridged_arrival_confirmed_rseth_dec"] - 39742.795185) < 1e-9

    assert lending["validations"]["health_factor_matches_formula"] is True
    assert lending["validations"]["shortfall_non_negative"] is True
    assert lending["validations"]["scenarios_present"] is True
    assert sorted(lending["scenario_totals"]) == sorted(
        [
            "native_mainnet_full",
            "bridge_claim_full",
            "bridge_claim_50pct",
            "bridge_claim_zero",
            "partial_recap",
        ]
    )
    assert all(
        totals["projected_shortfall_usd"] >= 0
        for totals in lending["scenario_totals"].values()
    )

    assert REPORT_PATH.exists()
    assert "## Part I. Explanation and Evidence" in report_text
    assert "## Part II. Forensic Technical Appendix" in report_text
    assert "2026-04-18" in report_text
    assert "FORGED_PACKET" not in report_text

    claim_ids = [row["claim_id"] for row in claims]
    assert len(claim_ids) == len(set(claim_ids))
    assert all(row["confidence"] in CLAIM_CONFIDENCE for row in claims)

    assert "timestamp_utc" in timeline_text

    print("Report QA passed.")


if __name__ == "__main__":
    main()
