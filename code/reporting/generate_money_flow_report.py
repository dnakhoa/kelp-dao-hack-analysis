from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from common.case import FLOWS_DIR, ROOT  # noqa: E402


REPORT_PATH = ROOT / "money_flow.md"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def fmt_amount(value: float | int, digits: int = 6) -> str:
    text = f"{float(value):,.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def short_addr(address: str) -> str:
    return f"{address[:8]}...{address[-6:]}"


def short_tx(tx_hash: str) -> str:
    return f"{tx_hash[:10]}...{tx_hash[-8:]}"


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    header_line = "| " + " | ".join(headers) + " |"
    divider = "| " + " | ".join("---" for _ in headers) + " |"
    body = ["| " + " | ".join(row) + " |" for row in rows]
    return "\n".join([header_line, divider, *body])


def wallet_note(wallet: dict[str, Any]) -> str:
    notes: list[str] = []
    eth_to_cons = sum(
        tx["value_eth"]
        for tx in wallet["ethereum"]["tx_summary"]["notable_outgoing"]
        if tx["to_label"] == "Consolidation wallet"
    )
    arb_to_cons = sum(
        tx["value_eth"]
        for tx in wallet["arbitrum"]["tx_summary"]["notable_outgoing"]
        if tx["to_label"] == "Consolidation wallet"
    )
    if eth_to_cons:
        notes.append(f"sent {fmt_amount(eth_to_cons)} ETH to mainnet consolidation")
    if arb_to_cons:
        notes.append(f"sent {fmt_amount(arb_to_cons)} ETH to Arbitrum consolidation")
    metabridge = [
        tx
        for tx in wallet["arbitrum"]["tx_summary"]["notable_outgoing"]
        if tx["to_label"] == "MetaBridge Arbitrum"
    ]
    if metabridge:
        notes.append(f"one {fmt_amount(metabridge[0]['value_eth'])} ETH MetaBridge tx")
    return "; ".join(notes) or "no special onward transfer decoded"


def build_wallet_table(current: dict[str, Any]) -> str:
    rows: list[list[str]] = []
    for wallet in current["wallets"]:
        rows.append(
            [
                short_addr(wallet["address"]),
                fmt_amount(wallet["ethereum"]["token_balances"]["aEthrsETH"]),
                fmt_amount(wallet["ethereum"]["token_balances"]["varDebtWETH"]),
                fmt_amount(wallet["arbitrum"]["token_balances"]["aArbrsETH"]),
                fmt_amount(wallet["arbitrum"]["token_balances"]["varDebtArbWETH"]),
                wallet_note(wallet),
            ]
        )
    return md_table(
        [
            "Wallet",
            "Mainnet rsETH Collateral",
            "Mainnet WETH Debt",
            "Arbitrum rsETH Collateral",
            "Arbitrum WETH Debt",
            "Status Note",
        ],
        rows,
    )


def build_report() -> str:
    current = load_json(FLOWS_DIR / "current_money_status.json")
    decodes = load_json(FLOWS_DIR / "money_flow_decodes.json")
    cluster = load_json(FLOWS_DIR / "cluster_summary.json")

    generated_at = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    summary = current["summary"]
    totals = summary["totals"]
    meta = decodes["arbitrum_metabridge_exit"]
    eth_bridge = decodes["ethereum_lzmulticall_bridge"]

    combined_parked = totals["parked_eth_combined"]
    combined_collateral = totals["open_aave_collateral_mainnet_rseth"] + totals["open_aave_collateral_arbitrum_rseth"]
    combined_debt = totals["open_aave_debt_mainnet_weth"] + totals["open_aave_debt_arbitrum_weth"]

    swap_rows = [
        [
            swap["pool"],
            fmt_amount(swap["weth_in"]),
            fmt_amount(swap["usdc_out"]),
        ]
        for swap in meta["swap_breakdown"]
    ]

    evidence_lines = [
        f"`artifacts/flows/current_money_status.json`",
        f"`artifacts/flows/money_flow_decodes.json`",
        f"`artifacts/flows/flow_edges.json`",
        f"`artifacts/flows/cluster_summary.json`",
    ]

    lines = [
        "# rsETH Money Flow Status",
        "",
        f"Generated: {generated_at}",
        "",
        "## Bottom Line",
        "",
        (
            f"As of April 20, 2026, we do not see evidence that the attacker cluster has already cashed out the bulk "
            f"of the Kelp rsETH exploit through a labeled CEX, Tornado Cash, or Railgun path. The dominant pattern is "
            f"still-open Aave positions plus parked native ETH in the two consolidation wallets, not final exit."
        ),
        "",
        (
            f"The strongest current-state totals are: {fmt_amount(combined_parked)} ETH parked in the Ethereum and "
            f"Arbitrum consolidation wallets, {fmt_amount(combined_collateral)} rsETH still posted as Aave collateral, "
            f"and {fmt_amount(combined_debt)} WETH still open as Aave debt. The current-status scan found "
            f"{summary['direct_cashout_signal_count']} direct mixer/CEX signals across the seven first-hop wallets and "
            f"the two consolidation wallets."
        ),
        "",
        (
            f"The main unresolved tail is one small Arbitrum `MetaBridge` transaction for {fmt_amount(meta['top_level']['amount_eth'])} ETH. "
            f"That leg is fully decoded on the source side: it went through Mayan/Circle infrastructure and burned "
            f"{fmt_amount(meta['deposit_for_burn']['amount_dec'])} USDC toward Circle destination domain "
            f"{meta['deposit_for_burn']['destination_domain']} ({meta['deposit_for_burn']['destination_domain_name']}). "
            f"We did not isolate a matching receipt of that exact amount into the attacker cluster on mainnet."
        ),
        "",
        f"Evidence: {', '.join(evidence_lines)}",
        "",
        "## Current Position",
        "",
        md_table(
            ["Bucket", "Amount", "What It Means"],
            [
                [
                    "Parked ETH on Ethereum",
                    fmt_amount(totals["parked_eth_mainnet"]),
                    "Mainnet consolidation wallet `0x5d3919...` still has nonce 0 and no outbound txs.",
                ],
                [
                    "Parked ETH on Arbitrum",
                    fmt_amount(totals["parked_eth_arbitrum"]),
                    "Arbitrum consolidation wallet `0x5d3919...` also still has nonce 0 and no outbound txs.",
                ],
                [
                    "Open Aave collateral on Ethereum",
                    fmt_amount(totals["open_aave_collateral_mainnet_rseth"]),
                    "rsETH still posted against WETH debt on mainnet.",
                ],
                [
                    "Open Aave collateral on Arbitrum",
                    fmt_amount(totals["open_aave_collateral_arbitrum_rseth"]),
                    "rsETH still posted against WETH debt on Arbitrum.",
                ],
                [
                    "Direct mixer/CEX signals",
                    str(summary["direct_cashout_signal_count"]),
                    "No direct labeled Tornado, Railgun, Coinbase, Kraken, or Binance deposits found in this pass.",
                ],
                [
                    "Confirmed bridge-out from first hops",
                    fmt_amount(cluster["totals"]["bridged_arrival_confirmed_rseth_dec"]),
                    "rsETH bridged from Ethereum into Arbitrum with packet arrivals confirmed.",
                ],
            ],
        ),
        "",
        "## Wallet State",
        "",
        build_wallet_table(current),
        "",
        "## Fully Decoded Onward Moves",
        "",
        (
            f"1. Ethereum bridge example: tx `{eth_bridge['tx_hash']}` at {eth_bridge['timestamp_utc']} is a verified "
            f"`LZMultiCall.execute(...)` bundle from `0xe9e2...`. It first pulls {fmt_amount(eth_bridge['send_summary']['amount_dec'])} rsETH "
            f"from the wallet with `TransferDelegate.delegateTransferFrom`, approves the Kelp OFT adapter, sends the "
            f"tokens to LayerZero destination EID {eth_bridge['send_summary']['dst_eid']} (Arbitrum) back to the same "
            f"wallet address, and then sweeps leftovers. The LayerZero fee was "
            f"{fmt_amount(eth_bridge['send_summary']['native_fee_eth'], 12)} ETH."
        ),
        "",
        (
            f"2. Arbitrum MetaBridge example: tx `{meta['tx_hash']}` at {meta['timestamp_utc']}` is a verified "
            f"`MetaBridge.bridge(\"{meta['top_level']['adapter_id']}\", ETH, {fmt_amount(meta['top_level']['amount_eth'])}, bytes)` "
            f"call from `0x1b748...`. The bridge stack resolves on-chain to `MetaBridge -> spender -> adapter -> MayanForwarder2`."
        ),
        "",
        (
            f"3. The value split inside that MetaBridge tx is visible in internal calls: "
            f"{fmt_amount(meta['internal_value_split']['fee_eth'])} ETH went to `0x56Ca...` (a Gnosis Safe proxy), and "
            f"{fmt_amount(meta['internal_value_split']['forwarded_eth'])} ETH continued into `MayanForwarder2.swapAndForwardEth`."
        ),
        "",
        md_table(
            ["Swap Venue", "WETH In", "USDC Out"],
            swap_rows,
        ),
        "",
        (
            f"4. The forwarder event confirms that the Arbitrum leg converted the {fmt_amount(meta['internal_value_split']['forwarded_eth'])} ETH "
            f"into exactly {fmt_amount(meta['forwarder_event']['middle_amount_dec'])} USDC before handing that USDC to "
            f"`FastMCTP`."
        ),
        "",
        (
            f"5. The Circle burn is explicit in the `DepositForBurn` event: "
            f"{fmt_amount(meta['deposit_for_burn']['amount_dec'])} USDC burned, destination domain "
            f"{meta['deposit_for_burn']['destination_domain']} ({meta['deposit_for_burn']['destination_domain_name']}), "
            f"mint recipient `{meta['deposit_for_burn']['mint_recipient']}`, max fee "
            f"{fmt_amount(meta['deposit_for_burn']['max_fee_dec'])} USDC. The hook data also still contains the first-hop "
            f"wallet `0x1b748...`, which preserves attribution through the bridge path."
        ),
        "",
        (
            f"6. Destination-side check: the first-hop wallet `0x1b748...` has only two relevant mainnet token-transfer "
            f"records after the exploit, both related to its earlier rsETH bridge in/out, and we did not find a direct "
            f"mainnet token receipt from this MetaBridge leg into either `0x1b748...` or the main consolidation wallet "
            f"`0x5d3919...`. We also did not find an exact `1,168.362944 USDC` token-transfer row on the mainnet "
            f"`FastMCTP` address. That keeps the final landing point of this small leg open."
        ),
        "",
        "## Assessment",
        "",
        (
            f"The cleanest answer to 'where is the money now?' is: mostly still in the attacker system, not obviously cashed out. "
            f"The big buckets are the two parked ETH wallets and the still-open Aave collateral/debt structure. The only confirmed "
            f"non-trivial exit-style route we found is the {fmt_amount(meta['top_level']['amount_eth'])} ETH Mayan/Circle leg, and "
            f"even that one is only confirmed up to a Circle burn toward Ethereum, not to a final attacker-owned spend destination."
        ),
        "",
        (
            f"This means the cluster still looks more like an active position-management operation than a completed off-ramp. "
            f"If we want to push this further, the next best step is destination-side Circle/Mayan message matching for "
            f"`{meta['message_sent']['message_hash']}` and then tracing any follow-on settlement tx on Ethereum."
        ),
        "",
        "## Evidence Files",
        "",
        "- `artifacts/flows/current_money_status.json`",
        "- `artifacts/flows/current_money_status.csv`",
        "- `artifacts/flows/money_flow_decodes.json`",
        "- `artifacts/flows/flow_edges.json`",
        "- `artifacts/flows/cluster_summary.json`",
    ]
    return "\n".join(lines).replace("` is a verified", " is a verified")


def main() -> None:
    REPORT_PATH.write_text(build_report(), encoding="utf-8")


if __name__ == "__main__":
    main()
