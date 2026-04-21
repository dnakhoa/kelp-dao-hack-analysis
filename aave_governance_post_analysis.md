# Aave Governance Post Analysis: rsETH Incident Report (April 20, 2026)

Source post: https://governance.aave.com/t/rseth-incident-report-april-20-2026/24580

Accessed: April 21, 2026

Note: this file is a structured extraction and analysis of the first governance post, not a verbatim copy of the full post text.

## 1. What the First Post Says

### A. Incident narrative

The post says the exploit happened on April 18, 2026 at 17:35 UTC on Ethereum block `24,908,285`. Its core claim is that the Kelp `Unichain -> Ethereum` rsETH route was configured as a `1-of-1 DVN` path, and that Ethereum accepted an inbound LayerZero packet for `116,500 rsETH` without a matching legitimate source-side economic burn. It frames the event as an external bridge/asset incident, not an Aave smart contract exploit.

The post also says:

- the accepted inbound packet used `srcEid 30320` and nonce `308`
- the Ethereum adapter was `0x85d456...98ef3`
- the adapter balance dropped from roughly `116,723 rsETH` to roughly `223 rsETH`
- a later nonce `309` packet for another `40,000 rsETH` was verified but not successfully executed, because the recipient had already been frozen
- `40,373 rsETH` was later recovered, but allocation of those recovered funds remained undecided at the time of writing

### B. Attacker exposure on Aave

The post says the attacker split the stolen rsETH across seven addresses, then used those addresses mainly to:

- post rsETH as collateral on Aave Ethereum and Arbitrum
- borrow WETH and some wstETH
- keep the positions near liquidation with health factors around `1.01` to `1.03`

Its totals for those positions are:

- `89,567 rsETH` supplied
- `82,650 WETH` borrowed
- `821 wstETH` borrowed

### C. Aave defensive actions

The first post is strongest on Aave’s own response timeline. It says Aave:

- froze rsETH and wrsETH reserves across all listed deployments around `2026-04-18 19:00 UTC`
- adjusted WETH interest-rate parameters on non-Core markets around `2026-04-19 14:30 UTC`
- froze WETH on major affected deployments around `2026-04-20 02:00 UTC`
- adjusted Core WETH parameters around `2026-04-20 05:00 UTC`

It also explicitly says Aave contracts, liquidations, and oracles themselves were not compromised.

### D. Scenario analysis

The post models two bad-debt scenarios:

1. Uniform socialization across all rsETH.
   It estimates a `15.12%` depeg and roughly `$123.7M` bad debt.

2. Losses isolated to remote-chain rsETH.
   It estimates remote rsETH is worth only `26.46%` of prior value and roughly `$230.1M` bad debt.

It also adds:

- affected-instance breakdowns across seven markets
- Umbrella / coverage discussion
- WETH utilization and liquidation-throughput stress discussion
- high-level Aave DAO treasury / support commentary

## 2. What We Independently Have In This Repo

The table below is the most important comparison layer.

| Topic | Aave post claim | What we independently have | Assessment |
| --- | --- | --- | --- |
| Exploit tx identity | Exploit at `2026-04-18 17:35 UTC`, block `24,908,285` | `artifacts/packet/exploit_decode.json` and `artifacts/packet/canonical_packet.json` confirm tx `0x1ae232...4222`, block `24908285`, timestamp `2026-04-18T17:35:35+00:00` | Confirmed independently |
| Route origin | `srcEid 30320`, Unichain | `artifacts/packet/canonical_packet.json` resolves `30320 = Unichain` | Confirmed independently |
| Adapter + amount | `0x85d456...98ef3` released `116,500 rsETH` | `artifacts/packet/exploit_decode.json` confirms adapter, transfer event, and adapter delta of exactly `-116,500 rsETH` | Confirmed independently |
| Route security shape | Relevant route was `1-of-1 DVN` with no optional verifiers | `artifacts/routes/route_matrix.json` shows `required_dvn_count = 1`, `optional_dvn_count = 0`, risk class `red` for the incident directions | Confirmed independently |
| Attacker fan-out | Funds were split across seven wallets | `artifacts/flows/flow_edges.json` and `artifacts/flows/cluster_summary.json` confirm the seven first-hop wallets and the initial split from the attacker root | Confirmed independently |
| Aave attacker positions | `89,567 rsETH`, `82,650 WETH`, `821 wstETH` | Our current money-status artifact shows `89,567.224128 rsETH` still posted as Aave collateral and `82,650.739499 WETH` debt. The difference is consistent with later interest accrual and time drift. | Strong match |
| Current fund location | Aave focuses on protocol exposure, not the later cash-out state | `money_flow.md` and `artifacts/flows/current_money_status.json` show most ETH still parked in consolidation wallets, with no direct Tornado / Railgun / labeled CEX outflow found | We have more detail than the post |
| One later exit-style leg | Not a main focus of the Aave post | `artifacts/flows/money_flow_decodes.json` shows a decoded `0.5 ETH` Arbitrum `MetaBridge -> Mayan -> Circle` path, ending in a `1,168.362944 USDC` burn toward Ethereum domain `1` | Extra repo-specific finding |

## 3. What The Repo Strongly Suggests, But Does Not Fully Close

These are the biggest nuance points.

### A. The exploit packet was economically invalid

This is the strongest independent conclusion we have.

`artifacts/packet/source_validation.json` shows:

- status: `source_event_present_but_economically_invalid`
- same GUID found on Unichain later
- same nonce `308`
- same sender and receiver pair
- but different payload hash
- different recipient
- different amount: `0.001 rsETH`, not `116,500 rsETH`
- and it appears about `45,490` seconds later, not before the exploit

So we can say:

- Ethereum definitely accepted and delivered the `116,500 rsETH` exploit packet
- we do not have a legitimate economically matching Unichain source event that explains that unlock

That strongly supports Aave’s direction of travel. But it is still not the same thing as full independent cryptographic proof of the exact forgery / validation-failure mechanism.

### B. The route was weak by design

Our route matrix independently confirms the most important configuration fact behind the incident:

- `Unichain -> Ethereum` was a `1 required DVN / 0 optional DVN` route
- the matching `Ethereum -> Unichain` corridor is also red

So Aave’s statement that the incident route was materially under-secured is strongly supported by our own artifacts.

## 4. What We Do Not Yet Have

This is the most important gap list.

### A. We do not have full independent proof of the exact verification failure path

We do not currently have:

- raw DVN attestation data for the exploit packet
- signer-level or quorum-level verification artifacts
- off-chain DVN worker logs
- RPC failover / poisoning logs
- endpoint-internal proof that explains exactly why Ethereum accepted the exploit packet before the later same-GUID Unichain tx appeared on-chain

So if someone asks, "Did we independently prove the exact LayerZero / DVN failure mode end-to-end?" the answer is still no.

### B. We do not currently have a canonical artifact proving the exact pre-exploit Unichain outbound nonce state

The Aave post says Unichain outbound nonce stayed at `307` while Ethereum accepted `308`.

Our repo currently proves:

- Ethereum accepted exploit nonce `308`
- the later same-GUID source-side event is economically invalid

But our authoritative artifact set does not yet include a dedicated proof artifact for:

- "the Unichain outbound nonce was exactly `307` at exploit time"

That is very plausible and consistent with the public narrative, but it is not yet one of our closed local proofs.

### C. We do not independently reproduce all of Aave’s protocol-wide scenario tables

Our current lending pipeline is incident-focused and attacker-position focused. It does not yet independently reproduce the entire Aave first-post modeling surface, including:

- the full `119` user-position scenario sweep cited by Aave
- all seven-market bad-debt tables in the exact same methodology
- the Umbrella coverage sizing / cooldown analysis
- the WETH 100% utilization liquidation-throughput tables
- the Aave DAO treasury and ecosystem-support numbers

Those may all be correct, but today they remain Aave/public-claim layer rather than closed by our own artifact pipeline.

### D. We do not have an official Kelp resolution

The Aave post is explicit that the final result depends on decisions outside Aave. We also still do not have:

- official Kelp loss-allocation policy
- official treatment of the recovered `40,373 rsETH`
- official redemption / re-rate mechanism
- official statement resolving L1 vs L2 holder treatment

This means the final economic loss distribution is still open.

### E. We do not know the final landing point of every attacker dollar

Our repo goes further than Aave on money flow, but even now one part remains open:

- most value still looks parked or tied up in open Aave positions
- we decoded one small Mayan / Circle leg
- but we did not yet trace that leg to a final attacker-owned settlement spend on Ethereum

So "fully cashed out" is not currently supported.

## 5. Net Assessment

The Aave governance post is useful, but it is strongest on:

- Aave’s own response timeline
- Aave’s own protocol containment logic
- Aave’s market-level scenario planning

Our repo is strongest on:

- exploit tx decode
- source-chain mismatch nuance
- route-security proof
- attacker flow reconstruction
- current money-location status

The two biggest joint conclusions that are well supported after combining both sources are:

1. Ethereum really did accept and execute a `116,500 rsETH` inbound message from the Unichain corridor on a red `1-of-1 DVN` route.
2. We still do not have a legitimate economically matching Unichain source event that explains that unlock.

The biggest remaining unresolved question is not whether something went wrong. It clearly did. The unresolved question is exactly how the verification path failed internally, and whether the later same-GUID `0.001 rsETH` Unichain tx is a delayed artifact, a replay artifact, or something else in the LayerZero / worker / endpoint path.

## 6. Practical Readout

If we are strict about evidence:

- We have strong independent evidence for the exploit packet, the weak route, the seven-wallet split, the attacker Aave positions, and the current parked-funds picture.
- We do not yet have full independent closure on the precise DVN / RPC / verification internals.
- We also do not yet have full independent reproduction of Aave’s system-wide bad-debt and Umbrella modeling.

That means the post is valuable, but it should be treated as:

- partly independently corroborated
- partly still public-claim layer
- and not the final forensic word on root cause

## 7. Most Important Files To Compare Next

- `artifacts/packet/exploit_decode.json`
- `artifacts/packet/canonical_packet.json`
- `artifacts/packet/source_validation.json`
- `artifacts/routes/route_matrix.json`
- `artifacts/routes/config_changes.json`
- `artifacts/flows/flow_edges.json`
- `artifacts/flows/current_money_status.json`
- `artifacts/flows/money_flow_decodes.json`
- `artifacts/lending/scenario_exposures.json`
- `money_flow.md`
