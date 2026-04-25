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
                wallet["address"],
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
    eth_exit = load_json(FLOWS_DIR / "ethereum_exit_branch.json")

    generated_dt = datetime.now(UTC)
    generated_at = generated_dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    as_of_date = generated_dt.strftime("%B %-d, %Y")
    summary = current["summary"]
    totals = summary["totals"]
    eth_consolidation = summary["consolidation_wallets"]["ethereum"]
    arb_consolidation = summary["consolidation_wallets"]["arbitrum"]
    arb_frozen = summary["arb_frozen_intermediary_wallet"]
    root_wallet = eth_exit["root_wallet"]
    first_split_wallets = eth_exit["first_split_wallets"]
    active_distribution_wallet = eth_exit["active_distribution_wallet"]
    staged_split_wallet = eth_exit["staged_split_wallet"]
    second_hop_wallets = eth_exit["second_hop_wallets"]
    thorchain_btc_swap_activity = eth_exit["thorchain_btc_swap_activity"]
    umbra_activity = eth_exit["umbra_activity"]
    meta = decodes["arbitrum_metabridge_exit"]
    eth_bridge = decodes["ethereum_lzmulticall_bridge"]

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
        f"`artifacts/flows/ethereum_exit_branch.json`",
        f"`artifacts/flows/money_flow_decodes.json`",
        f"`artifacts/flows/flow_edges.json`",
        f"`artifacts/flows/cluster_summary.json`",
    ]

    second_hop_table = md_table(
        ["Wallet", "Current Balance", "Funded From", "Current Status"],
        [
            [
                wallet["address"],
                fmt_amount(wallet["native_balance"]),
                fmt_amount(wallet["funded_from_split_wallet_eth"]),
                "No outgoing txs yet; looks like fresh parking wallet.",
            ]
            for wallet in second_hop_wallets
        ],
    )

    first_split_table = md_table(
        ["Wallet", "Funded From Root", "Current Balance", "Nonce", "Role"],
        [
            [
                wallet["address"],
                fmt_amount(wallet["funded_from_root_eth"]),
                fmt_amount(wallet["native_balance"]),
                str(wallet["nonce"]),
                (
                    "Active distribution branch"
                    if active_distribution_wallet and wallet["address"].lower() == active_distribution_wallet["address"].lower()
                    else "Intermediate split wallet"
                ),
            ]
            for wallet in first_split_wallets
        ],
    )

    lines = [
        "# rsETH Money Flow Status",
        "",
        f"Generated: {generated_at}",
        "",
        "## Bottom Line",
        "",
        (
            f"As of {as_of_date}, we do not see evidence that the attacker cluster has already cashed out the bulk "
            f"of the Kelp rsETH exploit through a labeled CEX, Tornado Cash, or Railgun path. The dominant pattern is "
            f"split custody plus an active Ethereum exit attempt: still-open Aave positions, a large Arbitrum ETH bucket "
            f"that now appears seized or frozen by Arbitrum, and a freshly split mainnet branch where one path is being "
            f"re-parked while another is dispersing into THORChain-style BTC swap flows."
        ),
        "",
        (
            f"The old mainnet consolidation wallet no longer holds the attacker stash. It was emptied in three transfers, "
            f"moving the full `75,700.768409 ETH` into fresh Ethereum split wallets. One of those branches now sits mostly "
            f"in two new parking wallets holding {fmt_amount(sum(wallet['native_balance'] for wallet in second_hop_wallets))} ETH combined, "
            f"while the active branch wallet `{active_distribution_wallet['address']}` still holds "
            f"{fmt_amount(active_distribution_wallet['native_balance'])} ETH after already distributing "
            f"{fmt_amount(active_distribution_wallet['distributed_eth'])} ETH onward."
        ),
        "",
        (
            f"The strongest live risk totals are still {fmt_amount(combined_collateral)} rsETH posted as Aave collateral, "
            f"{fmt_amount(combined_debt)} WETH still open as Aave debt, and "
            f"{fmt_amount(totals['frozen_eth_arbitrum'])} ETH sitting in the Arbitrum seized/frozen wallet. We still have "
            f"{summary['direct_cashout_signal_count']} direct labeled mixer/CEX signals from the legacy attacker wallets, but "
            f"the new Ethereum branch now shows {thorchain_btc_swap_activity['memo_tx_count']} THORChain-style BTC memo transactions "
            f"totaling {fmt_amount(thorchain_btc_swap_activity['total_eth'])} ETH, plus "
            f"{umbra_activity['tx_count']} direct Umbra sends totaling {fmt_amount(umbra_activity['total_eth'])} ETH."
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
                    "Ethereum consolidation wallet",
                    fmt_amount(totals["parked_eth_mainnet"]),
                    f"{eth_consolidation['address']} is now dust only; nonce {eth_consolidation['nonce']} and {eth_consolidation['outgoing_count']} outbound txs.",
                ],
                [
                    "Ethereum active distribution wallet",
                    fmt_amount(active_distribution_wallet["native_balance"]),
                    f"{active_distribution_wallet['address']} received 25,000 ETH from the root wallet and has already fanned out {fmt_amount(active_distribution_wallet['distributed_eth'])} ETH across {active_distribution_wallet['unique_recipient_count']} recipients.",
                ],
                [
                    "Ethereum parking wallet A",
                    fmt_amount(second_hop_wallets[0]["native_balance"]),
                    f"{second_hop_wallets[0]['address']} currently has nonce {second_hop_wallets[0]['nonce']} and no outgoing txs.",
                ],
                [
                    "Ethereum parking wallet B",
                    fmt_amount(second_hop_wallets[1]["native_balance"]),
                    f"{second_hop_wallets[1]['address']} currently has nonce {second_hop_wallets[1]['nonce']} and no outgoing txs.",
                ],
                [
                    "Arbitrum consolidation wallet remainder",
                    fmt_amount(totals["parked_eth_arbitrum"]),
                    f"{arb_consolidation['address']} now has nonce {arb_consolidation['nonce']} after sending its ETH onward.",
                ],
                [
                    "Arbitrum seized/frozen wallet",
                    fmt_amount(totals["frozen_eth_arbitrum"]),
                    f"{arb_frozen['address']} now holds the transferred Arbitrum ETH; public reporting describes it as the intermediary frozen wallet, and its on-chain footprint is code length {arb_frozen['code_len']}, nonce {arb_frozen['nonce']}.",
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
        "## New Ethereum Exit Activity",
        "",
        (
            f"The mainnet picture changed sharply after the last snapshot. Between "
            f"`{root_wallet['outgoing_transfers'][0]['timestamp_utc']}` and `{root_wallet['outgoing_transfers'][-1]['timestamp_utc']}`, "
            f"the old Ethereum consolidation wallet `{root_wallet['address']}` was emptied from about "
            f"`75,700.768409 ETH` to dust through three plain ETH transfers."
        ),
        "",
        first_split_table,
        "",
        (
            f"The `50,700.768187182747 ETH` branch first landed in `{staged_split_wallet['address']}` and was then split again "
            f"into two fresh holding wallets. Those second-hop wallets still have no outgoing transactions, which makes them "
            f"look like re-parking rather than immediate liquidation."
        ),
        "",
        second_hop_table,
        "",
        (
            f"The `25,000 ETH` branch behaved very differently. The active wallet `{active_distribution_wallet['address']}` "
            f"started rapid fan-out immediately and now shows nonce {active_distribution_wallet['nonce']}, "
            f"{active_distribution_wallet['outgoing_count']} outgoing transfers, and "
            f"{fmt_amount(active_distribution_wallet['distributed_eth'])} ETH already sent onward, while still retaining "
            f"{fmt_amount(active_distribution_wallet['native_balance'])} ETH."
        ),
        "",
        (
            f"The strongest new off-ramp signal is inside that fan-out branch: we found "
            f"{thorchain_btc_swap_activity['memo_tx_count']} Ethereum transactions whose calldata contains THORChain-style "
            f"swap memos targeting native Bitcoin `bc1...` payout addresses. Those memo transactions total "
            f"{fmt_amount(thorchain_btc_swap_activity['total_eth'])} ETH across "
            f"{thorchain_btc_swap_activity['unique_sender_count']} sending wallets and "
            f"{thorchain_btc_swap_activity['unique_btc_destination_count']} distinct Bitcoin destination addresses."
        ),
        "",
        (
            f"We also confirmed direct Umbra activity on Ethereum. In the same fan-out branch, "
            f"{umbra_activity['tx_count']} transactions sent a combined {fmt_amount(umbra_activity['total_eth'])} ETH to the "
            f"Umbra contract `{umbra_activity['contract_address']}`. All of those hits use method id `0xbeb9addf`, which matches "
            f"`sendEth(address,uint256,bytes32,bytes32)`."
        ),
        "",
        (
            f"That does not yet prove final settlement into spendable BTC for every leg, but it is much stronger than a generic "
            f"shuffle pattern. It looks like a live off-ramp mix using THORChain-style BTC routing plus Umbra stealth-transfer "
            f"infrastructure, not just passive parking."
        ),
        "",
        "## Arbitrum Seizure Status",
        "",
        (
            f"The most important new development is a confirmed Arbitrum transfer out of the attacker consolidation wallet. "
            f"At `2026-04-21 03:35:08 UTC`, tx "
            f"`0x5618044241dade84af6c41b7d84496dc9823700f98b79751e257608dac570f6b` moved "
            f"`30,765.667401709008927568 ETH` from `{arb_consolidation['address']}` to "
            f"`{arb_frozen['address']}`."
        ),
        "",
        (
            f"Public reporting on April 21, 2026 described this destination as the intermediary frozen wallet used in "
            f"the Arbitrum security response. The on-chain pattern matches that description: the source wallet now holds "
            f"only `0.000099578656 ETH`, while the destination wallet holds `{fmt_amount(arb_frozen['native_balance'], 12)} ETH`, "
            f"has exactly one transaction in its history, zero contract code, and nonce 0."
        ),
        "",
        (
            f"Our working interpretation is therefore that the `30,765.667401709008927568 ETH` on Arbitrum is no longer "
            f"ordinary attacker-controlled float. It appears seized or frozen pending Arbitrum governance follow-up, "
            f"whereas the Ethereum-side value remains in attacker-linked split wallets absent a comparable intervention."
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
            f"2. Arbitrum MetaBridge example: tx `{meta['tx_hash']}` at {meta['timestamp_utc']} is a verified "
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
            f"6. Destination-side check: the first-hop wallet `0x1B748B680373a1dd70A2319261328cAb2a6F644c` has only two relevant mainnet token-transfer "
            f"records after the exploit, both related to its earlier rsETH bridge in/out, and we did not find a direct "
            f"mainnet token receipt from this MetaBridge leg into either `0x1B748B680373a1dd70A2319261328cAb2a6F644c` "
            f"or the main consolidation wallet `{eth_consolidation['address']}`. We also did not find an exact `1,168.362944 USDC` token-transfer row on the mainnet "
            f"`FastMCTP` address. That keeps the final landing point of this small leg open."
        ),
        "",
        "## Assessment",
        "",
        (
            f"The cleanest answer to 'where is the money now?' is: mostly still in traceable, non-mixer form, not obviously "
            f"cashed out, but split across very different custody states. The big buckets are the re-parked Ethereum split wallets "
            f"`{second_hop_wallets[0]['address']}` and `{second_hop_wallets[1]['address']}`, the active ETH fan-out branch "
            f"`{active_distribution_wallet['address']}`, the apparently seized/frozen Arbitrum wallet `{arb_frozen['address']}`, "
            f"and the still-open Aave collateral/debt structure. The old Ethereum consolidation wallet is no longer the right place "
            f"to look for the main stash."
        ),
        "",
        (
            f"The cluster now looks like a mixed state: part re-parked, part seized, part still pledged on Aave, and part actively "
            f"being pushed through what looks like ETH-to-BTC swap infrastructure. The next best step is destination-side settlement "
            f"matching for the THORChain-style BTC memo branch, followed by the smaller Circle/Mayan leg `{meta['message_sent']['message_hash']}`."
        ),
        "",
        "## Evidence Files",
        "",
        "- `artifacts/flows/current_money_status.json`",
        "- `artifacts/flows/current_money_status.csv`",
        "- `artifacts/flows/ethereum_exit_branch.json`",
        "- `artifacts/flows/money_flow_decodes.json`",
        "- `artifacts/flows/flow_edges.json`",
        "- `artifacts/flows/cluster_summary.json`",
    ]
    return "\n".join(lines).replace("` is a verified", " is a verified")


def main() -> None:
    REPORT_PATH.write_text(build_report(), encoding="utf-8")


if __name__ == "__main__":
    main()
