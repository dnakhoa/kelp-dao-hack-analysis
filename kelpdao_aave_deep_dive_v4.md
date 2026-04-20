# KelpDAO rsETH / LayerZero DVN / downstream Aave incident — revised deep dive (v4)

Prepared: 2026-04-20  
Scope: public-source analysis only  
Revision status: this version incorporates the new LayerZero Labs incident note released on X and relayed by multiple outlets, Aave’s latest update on rsETH backing, and the broader protocol response across the LayerZero OFT ecosystem. [S27][S28][S36]
Second revision status: this version adds a systemic-risk extension based on public route spot checks, the expanding protocol response wave, and the possibility that raw 2/2 or 3/3 DVN counts may still overstate safety where required verifiers share hidden RPC, failover, or orchestration dependencies. The key analytical change is to distinguish nominal DVN count from the number of truly independent failure domains protecting each directional route. [S30][S43][S44][S59]
Final revision status: this version is hardened as a baseline document for an agent system. It adds an implementation-grade technical and on-chain workflow, explicit data contracts, run-order, quality gates, escalation rules, and artifact definitions so autonomous or semi-autonomous agents can code, run, and update the investigation without drifting into unsupported conclusions.

Terminology note: calling this the “Kelp DAO, Aave hack” is understandable shorthand, but still technically imprecise. The best available evidence continues to indicate that **Aave itself was not exploited at the smart-contract level**. The originating failure sits in the **KelpDAO rsETH omnichain / LayerZero security path**, while Aave became one of the largest downstream balance-sheet stress points. [S3][S4][S14]

---

## Executive summary

This incident is best described as a **DVN operational compromise plus single-verifier topology failure** that became a **bridge lockbox release** and then a **collateral-laundering event through DeFi lenders**.

The new information materially changes the root-cause section relative to the prior report. Earlier, the public case for a **1-of-1 DVN** pathway was strong analyst inference. After LayerZero Labs’ updated note, the working explanation is much firmer: according to LayerZero, the attack path involved **poisoning the DVN’s downstream RPC infrastructure**, control of some RPC nodes, and **DDoS pressure that redirected the system to malicious nodes**, enabling forged cross-chain transactions. LayerZero also says the affected KelpDAO application was running a **1/1 DVN configuration**, so one compromised verification lane was enough to pass a bad packet. [S27][S28]

That bad packet reached Ethereum, hit LayerZero `EndpointV2`, and caused KelpDAO’s Ethereum `RSETH_OFTAdapter` lockbox to release **116,500 canonical rsETH** to the attacker in a single transaction. The attacker then used that rsETH as collateral, mainly on Aave, to borrow good assets such as `WETH` / `ETH`. That is why the incident looked like an “Aave hack” in market terms even though Aave’s code was not the origin of the exploit. [S3][S14][S19]

The most important revision to the risk framing is this:

1. **This is no longer just a Kelp misconfiguration story.**  
   It is now a **shared-failure story** involving:
   - KelpDAO’s choice to run a production, high-value pathway with only one required DVN;
   - a LayerZero Labs DVN / RPC-dependent operational path that LayerZero itself now says was manipulated;
   - downstream lenders, especially Aave, that allowed high-capacity `rsETH/WETH` leverage loops. [S5][S6][S27][S28][S42]

2. **“LayerZero core wasn’t hacked” and “LayerZero had a major DVN issue” can both be true.**  
   LayerZero’s architecture explicitly separates the immutable protocol interface from app-chosen verification and off-chain operations. If the failure happened in the DVN / RPC / verifier path, that still represents a real LayerZero-path security failure for users and applications that trusted it, even if the immutable core contracts behaved as designed. [S8][S9][S27][S42]

3. **The user and protocol risk is broader than Kelp.**  
   LayerZero’s own integration checklist says production pathways should use **more than one DVN** and explicitly says not to treat a one-DVN pathway as production-ready. At the same time, LayerZero’s developer quickstarts and config examples visibly show one-DVN patterns such as `[['LayerZero Labs'], []]`. That gap between the formal recommendation and the practical developer path matters from a risk-governance perspective. [S30][S31][S32]

4. **The ultimate loss-bearing class is still not final.**  
   Aave now says that **rsETH on Ethereum mainnet is fully backed**, which means the final hole may sit more at the **bridge / OFT corridor / bridged-asset layer** than at the native mainnet rsETH layer. That is a crucial distinction. It implies that the first-loss class may be bridged/L2 rsETH users and protocols, or a wider set of stakeholders only if Kelp chooses to socialize the hole more broadly. Aave suppliers still absorbed the immediate liquidity and balance-sheet shock regardless. [S36][S37]

My bottom-line revision is:

> **This incident should be modeled as a verifier-stack / infrastructure compromise on a single-DVN LayerZero pathway, not as an Aave code exploit. The biggest new systemic insight is that a subset of LayerZero-connected protocols was carrying hidden common-mode risk through concentrated DVN and RPC dependencies, and the market is already reacting to that in the form of widespread bridge pauses, freezes, and security reconfiguration.**

---

## 0) What changed in this revision

The original report remains directionally right on the exploit flow, but four parts need to be updated.

### 0.1 Root cause status changed

Previously:
- “1/1 DVN” was a strong analyst hypothesis.

Now:
- LayerZero’s updated note, as relayed by multiple outlets and visible in X snippets, says the affected KelpDAO app used **1/1 DVN**, and the attack path involved **poisoned downstream RPC infra + malicious-node steering under DDoS pressure**. [S27][S28]

That means the report should no longer treat “single DVN” as merely a community guess.

### 0.2 Risk classification changed

Previously:
- the safest framing was “Kelp bridge-path failure.”

Now:
- the better framing is **Kelp application configuration failure plus LayerZero verifier-ops failure plus downstream lender amplification**.  
This is not narrower; it is broader and more uncomfortable. [S27][S28][S42]

### 0.3 Solvency framing changed

Previously:
- the adapter lockbox drain suggested severe redemption impairment and possible broad undercollateralization.

Now:
- Aave’s statement that native Ethereum mainnet `rsETH` remains fully backed forces a more nuanced split between:
  1. **native Ethereum rsETH**,  
  2. **bridge / escrow / OFT corridor solvency**, and  
  3. **downstream lender balance sheets**. [S36]

That is a better framework for answering “who actually lost money?”

### 0.4 Ecosystem response matters more than the exact protocol count

The specific user prompt mentioned “32 protocols.” I can confirm a compiled report naming **more than 15 protocols** that paused LayerZero OFT functions, and there are additional public reports and X tallies that push the visible response count into the **dozens**, depending on whether one counts bridge pauses, vault freezes, market freezes, or security upgrades. I do **not** have a primary-source master list proving exactly `32` at the time of writing, so this revision uses the safer phrase **“dozens of protocol responses.”** [S33][S34][S35]

That does not weaken the conclusion. The exact count is less important than the fact that the response surface is already broad enough to signal a real ecosystem trust shock.

---

## 1) Mechanism: the updated full explanation

### 1.1 The normal architecture

KelpDAO’s public deployment repo shows an Ethereum `RSETH_OFTAdapter` at `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3`, with multiple non-Ethereum rsETH-related deployments around it. LayerZero’s docs explain that an `OFTAdapter` for an existing token acts as a **lockbox**: the canonical token is locked on the hub chain and corresponding representations are credited on remote chains; when a legitimate return message arrives, the hub-chain lockbox unlocks the canonical token. [S11][S12][S13]

LayerZero’s message flow is modular:

1. the source application sends a message through the source `Endpoint`;
2. the message is assigned to the configured **DVNs** and an `Executor`;
3. the required verification threshold is satisfied;
4. the destination `Executor` calls `Endpoint.lzReceive`;
5. the destination OApp or OFT adapter processes the message. [S8][S9]

Crucially, LayerZero’s security model is **application-owned**. The whitepaper and docs make clear that the protocol gives applications control over their own security stack. That includes the number of required DVNs, optional DVNs, confirmation depth, and related parameters. In other words, applications do not inherit one fixed security profile; they choose one. [S9][S10][S42]

So for a production OFT bridge carrying high-value collateral, there are three trust surfaces:

- the **on-chain Endpoint and adapter contracts**,
- the **app-selected DVN threshold and composition**,
- the **off-chain infrastructure that the verifier path depends on**, including RPC access, operational nodes, and routing/failover behavior.

The new LayerZero note changes the third layer from a theoretical concern into the central mechanism.

### 1.2 The hard on-chain exploit fact pattern

The anchor transaction remains:

- **TX hash:** `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222`
- **Time:** `2026-04-18 17:35:35 UTC`
- **Called contract:** LayerZero `EndpointV2` on Ethereum, `0x1a44076050125825900e736c501f859c50fE728c`
- **Function:** `lzReceive(tuple _origin, address _receiver, bytes32 _guid, bytes _message, bytes _extraData)` [S14]

Etherscan decodes the relevant fields as:

- `srcEid = 30320`
- `sender = 0xc3eACf0612346366Db554C991D7858716db09f58`
- `nonce = 308`
- `receiver = 0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` (the Kelp Ethereum adapter)
- payload recipient = `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b`
- payload amount = `116,500 rsETH` [S14]

The same transaction emitted:

- `PacketDelivered(...)`
- `OFTReceived(...)`
- `Transfer` of `116,500 rsETH` from `KernelDAO: Bridge` to the attacker address [S14]

This proves something specific and important:

> The exploit was not simply “someone minted fake rsETH in the token contract.”  
> The destination pathway accepted a cross-chain receive and caused the Ethereum lockbox to release real canonical `rsETH`.

### 1.3 The updated acceptance-failure mechanism after LayerZero’s note

The new LayerZero note is the biggest update in this revision.

According to LayerZero Labs’ account, as relayed by Binance/BlockBeats and visible in X snippets, the attackers:

- **poisoned the downstream RPC infrastructure** used by the DVN,
- **controlled some RPC nodes**,
- used **DDoS pressure** to redirect or induce the system to rely on malicious nodes,
- and thereby **forged cross-chain transactions** that the verification path accepted. [S27][S28]

LayerZero also says:

- the incident was limited to the affected KelpDAO application configuration,
- KelpDAO was using a **single-DVN (1/1) architecture**,
- affected RPC nodes have been taken offline and replaced,
- the DVN has returned to operation,
- LayerZero is pushing all single-DVN applications toward **multi-DVN migration**, and
- signature / verification services for `1/1` configured applications have been suspended. [S27][S28]

Put differently, the updated causal chain is:

1. **A sole verifier path existed.**  
   KelpDAO’s rsETH production pathway relied on one required DVN — LayerZero Labs’ own DVN — with no second independent verifier in the acceptance path. [S27][S28][S30]

2. **The verifier’s operational input path was manipulated.**  
   The attacker did not need to break Ethereum consensus or Aave. They needed to compromise or poison the data / routing path that the sole verifier trusted strongly enough to attest a false cross-chain event. LayerZero now says that happened through downstream RPC compromise and DDoS-driven malicious-node steering. [S27][S28]

3. **That false attestation was sufficient.**  
   Because the pathway was 1/1, there was no second independent verifier to reject or dispute the invalid packet. The sole verifier’s acceptance became the whole security boundary. [S27][S28][S30]

4. **The destination Endpoint processed the message.**  
   Ethereum `EndpointV2` accepted the verified packet and delivered it to the Kelp adapter through `lzReceive`. [S14]

5. **The adapter unlocked canonical Ethereum rsETH.**  
   The adapter / lockbox transferred `116,500 rsETH` to the attacker. [S14]

6. **The attacker converted impaired bridge inventory into good assets.**  
   The attacker deposited the rsETH as collateral and borrowed good assets on Aave and elsewhere. [S19][S26]

This is the updated mechanism in one sentence:

> **A compromised or poisoned verifier-input path convinced the sole DVN on a 1/1 LayerZero pathway to validate an inbound packet that should not have passed, and the destination adapter unlocked real Ethereum rsETH as a result.**

### 1.4 Why this is both a Kelp problem and a LayerZero problem

This is the part that matters most from a governance and risk standpoint.

#### Why it is a KelpDAO problem

Because:

- it was **KelpDAO’s asset**,
- **KelpDAO’s OApp / OFT deployment**,
- **KelpDAO’s chosen production security stack**, and
- **KelpDAO’s acceptance of a 1/1 verifier topology** for a token that had already become large and widely integrated. [S13][S27][S28][S42]

LayerZero’s model intentionally gives the application owner security sovereignty. That means Kelp owns real responsibility for how little redundancy it chose.

#### Why it is also a LayerZero problem

Because the new note does **not** say merely “Kelp picked a weak threshold and nothing else failed.”  
It says the attack path involved poisoning **the DVN’s downstream RPC infrastructure** and manipulating verifier operations. [S27][S28]

If the only verifier on the path is a LayerZero Labs DVN and that verifier’s operational trust chain is what was manipulated, then users and protocols are justified in saying:

> “The LayerZero path we trusted failed.”

That does not require the immutable core contracts to be buggy. It only requires the operative verification path to fail in production.

#### Why both statements can be true at once

- **LayerZero core protocol not intrinsically bugged**  
  and  
- **LayerZero DVN / worker path suffered a major security failure on a production route**

are not mutually exclusive.

This incident is a classic example of modular architecture shifting risk out of the immutable core and into the configurable / operational layers. For users, that distinction is academically important but economically secondary. They care that the route they trusted failed.

### 1.5 The uncomfortable documentation / defaults issue

LayerZero’s official integration checklist now reads like a direct warning against what happened:

- **Do:** use more than one DVN for each production pathway.
- **Don’t:** configure only one DVN and treat it as production-ready. [S30]

That is clear.

But LayerZero’s quickstart and pathway-configuration examples also visibly normalize one-DVN patterns. The public docs include examples with configurations like:

```text
[['LayerZero Labs'], []]
```

which means one required DVN and no optional DVNs. [S31]

The deeper risk lesson is not “the docs caused the exploit.”  
The lesson is:

> **The formal safety recommendation existed, but the practical developer experience still made weak verifier concentration look normal enough to ship.**

That is a control-governance issue, not just a coding issue.

From a protocol-risk perspective, this should trigger a question across the ecosystem:

- How many teams read the tutorial path,
- saw single-DVN examples,
- and then shipped them or something operationally equivalent to production?

That question is exactly why the user’s concern about “32 protocols responding” matters. The market is not just reacting to Kelp; it is reacting to the possibility that many teams were carrying similar hidden verifier concentration.

### 1.6 Why Aave became the downstream damage sink

Aave’s official incident thread is still explicit: the incident did not originate from an Aave code vulnerability. [S3]

But Aave had deliberately made `rsETH` a highly efficient collateral asset:

- risk processes had raised `rsETH` E-Mode parameters to high LTV / LT levels; [S5]
- governance later added `WETH` debt to `rsETH` E-Mode to enable capital-efficient `rsETH/WETH` loops; [S6]
- public risk framing was focused on slashing, composition, depeg, and liquidity, not on bridge-verification compromise. [S5][S6][S7]

So once the attacker had canonical `rsETH`, Aave was the perfect extraction venue:

1. post `rsETH` as collateral;
2. borrow `WETH`, `ETH`, or other good assets;
3. externalize the impairment onto lenders and suppliers.

That is why this incident is better narrated as **collateral laundering through composability** rather than as a simple theft or a simple price depeg.

### 1.7 The new solvency nuance: native Ethereum rsETH is not the same thing as bridge solvency

This revision needs to correct a subtle but important over-simplification from the first report.

Aave’s latest statement says:

- `rsETH` on **Ethereum mainnet is fully backed**,
- `rsETH` remains frozen on Aave V3 and V4 as a precaution,
- `WETH` reserves remain frozen on affected markets while solutions are assessed. [S36]

That means the right solvency model is layered:

#### Layer 1 — native mainnet rsETH
These tokens may still be backed by KelpDAO’s restaking / node-delegator assets.  
That is what Aave is talking about. [S36][S26]

#### Layer 2 — bridge escrow / OFT corridor
This is the lockbox inventory and redemption infrastructure used to support non-Ethereum representations.  
This is where the exploit visibly fired and where the bridge solvency hole sits. [S11][S12][S14]

#### Layer 3 — downstream DeFi integrations
Aave and others accepted native or bridged rsETH as collateral and must now manage the difference between “backed in principle,” “redeemable through the bridge,” and “liquid enough to support borrowing power right now.” [S3][S4][S36]

This distinction changes how we answer “who lost money?”  
It is increasingly plausible that the **bridge corridor and L2/bridged claimants** are the natural first-loss / first-impairment class, unless Kelp chooses to socialize the loss more broadly or recapitalize the bridge directly.

That is a materially different risk picture from saying “all rsETH everywhere is broken.”

---

## 2) Current impact

### 2.1 Immediate protocol actions

#### KelpDAO
Kelp paused `rsETH` contracts across Ethereum mainnet and several L2s while investigating suspicious cross-chain activity. [S1]

#### LayerZero
LayerZero first said it was aware of the incident and that other applications remained secure. [S2]  
In the later updated note, LayerZero went much further by saying:

- the incident was limited to KelpDAO’s application configuration,
- the attack path involved poisoned downstream RPC infra and malicious-node steering,
- affected RPC nodes have been replaced,
- the impacted DVN is back online,
- all single-DVN applications are being pushed toward multi-DVN migration,
- signature and verification services for `1/1` apps have been suspended. [S27][S28]

That is the new and strategically important information.

#### Aave
Aave’s incident thread and follow-up updates show a sequence of containment actions:

- freeze `rsETH` and `wrsETH` markets across relevant deployments; [S3]
- later freeze `WETH` on several affected markets; [S4]
- later adjust rate parameters to stabilize extremely stressed reserves; [S25]
- finally state that native Ethereum mainnet `rsETH` appears fully backed, while keeping markets frozen and exposure capped. [S36]

### 2.2 Ecosystem-wide protocol response

The ecosystem response is now one of the most important risk signals in the entire incident.

A compiled Foresight/Binance report says that **more than 15 protocols** paused LayerZero OFT bridging or related functionality after the incident, naming:

- Ethena
- TRON DAO
- ApeCoin / ApeChain
- ether.fi
- mETH Protocol
- Solv Protocol
- MOCA Foundation
- River
- f(x) Protocol
- Re
- cap
- Agora
- Avant
- Flare
- Euler Labs [S33]

Additional public responses and security updates show the reaction surface going beyond that first list:

- `ether.fi` paused LayerZero bridging for `weETH` and `eETH` and froze related teller paths. [S34]
- `Curve` temporarily suspended parts of its LayerZero infrastructure, including CRV bridging routes and `crvUSD` fast bridging. [S35]
- `Orderly` reportedly upgraded its cross-chain security setup to a **3/3 DVN configuration** after the incident. [S35]
- `BitGo` / `BiTGlobalTrust` reportedly suspended LayerZero OFT DVNs for WrappedBTC review. [S35]

This is why I am comfortable saying the response surface is now **in the dozens**, even though I am not independently asserting the exact number `32`.

### 2.3 Why the ecosystem response matters more than the exact count

From a market-structure perspective, a protocol response count is not just a vanity metric. It signals three things:

1. **Hidden dependency realization**  
   Teams are recognizing that “we are not exposed to rsETH” is not enough if they share the same verifier topology or DVN concentration pattern.

2. **Configuration uncertainty**  
   Many teams likely do not have a continuously maintained inventory of every live LayerZero pathway, every required DVN, and every effective operator cluster behind those DVNs.

3. **User trust shock**  
   Once users see many teams pausing unrelated bridges “out of caution,” the market stops thinking in protocol-by-protocol silos and starts pricing an ecosystem-wide operational risk premium.

Technically, LayerZero says there is no systemic risk for multi-DVN apps. [S28]  
Market-wise, there is already systemic **trust contagion**.

Both statements can be true simultaneously.

### 2.4 Market and balance-sheet impact

The immediate balance-sheet impact has two layers: visible lending stress and broader confidence flight.

Public reporting now describes:

- a sharp Aave TVL drop from roughly `26.4B` toward `20B` shortly after the exploit; [S18]
- later reporting that Aave lost about **$8B+** in TVL over a roughly day-to-two-day window; [S37]
- broader DeFi deleveraging and withdrawal behavior following the incident. [S18][S37]

The exact TVL number is less important than the shape of the reaction:

- large suppliers withdrew;
- utilization spiked in frozen or stressed reserves;
- Aave governance discussions moved from incident containment to debt-resolution and utilization-management concerns. [S3][S4][S25]

From a risk perspective, the market already priced the event as more than “one exploit on one protocol.”

### 2.5 Stakeholder risk map

| Stakeholder | Current risk type | My current assessment |
|---|---|---|
| **Native Ethereum rsETH holders** | freeze / confidence / governance risk | Better than first feared if Aave’s “fully backed” assessment holds, but not out of danger because final resolution design still matters. [S36] |
| **Bridged / L2 rsETH holders** | bridge-solvency and redemption-path risk | Highest structural uncertainty. This is the most natural location for a persistent hole if native mainnet rsETH is ring-fenced. [S11][S12][S14][S36] |
| **Aave suppliers and reserve users** | utilization stress, bad debt, governance socialization risk | Still one of the most exposed downstream groups, even if not all feared bad debt ultimately crystallizes. [S3][S4][S25][S37] |
| **Other LayerZero OFT users** | hidden topology / verifier concentration risk | Elevated until each app proves it is not 1/1 or equivalently concentrated. [S30][S31][S33][S35] |
| **LayerZero-integrated protocols generally** | trust and run-risk | Massive from a user-behavior perspective even if not all apps are technically vulnerable. [S28][S33][S35] |

---

## 3) Information gathering and the analyst landscape

This section separates **confirmed facts**, **quasi-official updates**, **strong inferences**, and **open questions**.

### 3.1 Confirmed or quasi-official facts after the new note

| Item | Status | Why it matters |
|---|---|---|
| Aave itself was not the origin of the exploit | Confirmed | Aave’s own incident thread scopes the issue to `rsETH`, not Aave code. [S3] |
| The exploit tx called `EndpointV2.lzReceive(...)` and released `116,500 rsETH` to the attacker | Confirmed | Etherscan gives the exact call and logs. [S14] |
| Kelp paused rsETH contracts across mainnet and several L2s | Confirmed | Kelp official statement. [S1] |
| LayerZero says the affected application used a **1/1 DVN** architecture | Quasi-official but strong | Present in LayerZero’s updated note as relayed by multiple outlets and X snippets. [S27][S28] |
| LayerZero says the attack path involved **downstream RPC poisoning + DDoS-driven malicious-node steering** | Quasi-official but strong | Same updated note. [S27][S28] |
| LayerZero says affected RPC nodes were replaced and the DVN is back online | Quasi-official but strong | Same updated note. [S27][S28] |
| LayerZero says `1/1` services are suspended and single-DVN apps are being moved to multi-DVN | Quasi-official but strong | Same updated note. [S27][S28] |
| Aave now says Ethereum mainnet `rsETH` is fully backed | Confirmed | Aave official X update. [S36] |

The reason I label parts of this “quasi-official” rather than “fully official” is simple: the newest LayerZero explanation is presently easiest to verify through X snippets and mirrored outlet summaries rather than a long-form native postmortem page. That is still enough to materially update the report, but it is fair to acknowledge the source-distribution reality.

### 3.2 What remains strong inference rather than fully closed fact

| Item | Assessment | Why still open |
|---|---|---|
| Exact exploited source-destination corridor | Strong inference, not fully closed | Several public alerts point to a specific route, often described as `Unichain -> Ethereum`, but the joint long-form postmortem is still pending. |
| Exact current bad debt on Aave | Still moving / not final | Depends on market state, collateral bucket, recovery assumptions, and how native vs bridged rsETH are treated. [S3][S4][S36][S37] |
| Final first-loss bearer | Open | Depends on Kelp recapitalization and whether losses stay ring-fenced to bridge/L2 claimants or get socialized. [S36][S26] |
| Attacker attribution to Lazarus / TraderTraitor | Preliminary | LayerZero’s early language, as relayed publicly, treats this as preliminary. [S27] |

### 3.3 The best current analytical framing

The best analytical framing now has five components.

#### 1. This was not an Aave smart-contract exploit
Still true. [S3]

#### 2. This was not a simple “someone stole one key” story either
The new LayerZero note points to a more operationally complex path: RPC poisoning, malicious-node control, and DDoS-induced steering. That is a broader failure mode than the market’s initial “maybe a compromised key” guess. [S27][S28]

#### 3. This was a **single-verifier topology failure**
The 1/1 architecture is not an incidental detail. It is the reason the operational compromise had no independent second gate to stop it. [S27][S28][S30]

#### 4. This is a layered shared-failure event
- **Kelp** chose the weak topology.
- **LayerZero’s DVN / infra path** is now implicated by LayerZero’s own account.
- **Aave** amplified the impact by giving rsETH large borrowing power and loopability. [S5][S6][S27][S28]

#### 5. The systemic risk is about correlation, not universality
This incident does **not** prove every LayerZero app is broken.  
It **does** prove that a cluster of apps may share a hidden common-mode failure if they:
- rely on one DVN,
- rely on one operator cluster,
- or rely on one RPC / infra trust chain that nobody had properly stress-tested.

That is the risk perspective the market is suddenly repricing.

### 3.4 The docs-versus-practice problem

One of the most important pieces of analyst interpretation is not strictly on-chain, but it is central to governance risk.

LayerZero’s **integration checklist** contains the right warning:
- use more than one DVN in production,
- do not treat one-DVN configs as production-ready. [S30]

But public quickstarts and example wiring still show one-DVN forms such as `[['LayerZero Labs'], []]`. [S31]

That creates a bad operational equilibrium:

- the security team says “don’t do this in production,”
- the developer surface says “this is a normal enough way to get started,”
- and some teams clearly shipped it or something operationally close to it.

For a billion-dollar token bridge, that gap is unacceptable.

### 3.5 The new correlated-risk update: why `2/2` or `3/3` may still be insufficient

The latest risk upgrade is this: the ecosystem should stop using raw `requiredDVNCount` as a standalone safety signal.

LayerZero’s docs describe each DVN as an **independent verification service** and position the X-of-Y-of-N model as a composition of distinct verifier networks with different trust models and verification methods. USDT0’s own docs likewise describe its dual-DVN design as independent verification by LayerZero DVN plus a USDT0-specific DVN. [S43][S44][S48][S49]

After the Kelp incident, however, the operative failure mode is no longer just “single signer bad.” According to LayerZero’s updated note, the attack path involved poisoned downstream RPC infrastructure, malicious-node control, and DDoS-driven steering. [S27][S28]

That means the correct question is now:

> **How many independent failure domains must an attacker subvert, not how many DVN addresses appear in the config?**

So a route can be safer than Kelp’s `1/1` and still not be safe enough. A nominal `2/2` or `3/3` can collapse toward a single effective failure domain if the required DVNs share:
- the same RPC vendor or same compromised node fleet,
- the same cloud control plane or network perimeter,
- the same signer / HSM or orchestration layer,
- the same load balancer or failover controller,
- the same client bug or data-normalization bug,
- or the same DDoS mitigation layer that can be steered into the same malicious backend.

This is why the user’s screenshot matters. It appears to show route-level `getUlnConfig` checks where selected pathways for ether.fi, Ethena, USDT0, and even ZRO use `2` or `3` required DVNs rather than `1`. That is clearly better than Kelp’s topology. But it is **not** enough to close the risk question, because the unresolved issue is whether those required DVNs are genuinely independent in operator, data-plane, and control-plane terms. USDT0’s official docs confirm a dual-DVN design, which is helpful, but still leaves the deeper dependency question open. [S48][S49][S50]

The right analyst framing is therefore:

- `1/1` is an obvious red flag.
- `2/2` or `3/3` is an improvement, not a proof of safety.
- what matters most is **effective verifier independence**.

### 3.6 Resolution scenarios

This is the part most users care about, and on-chain data alone cannot settle it. But the scenarios can still be framed clearly.

#### Scenario A — mainnet ring-fenced, bridge claimants absorb the hole
Native Ethereum `rsETH` stays whole.  
Bridge/L2 rsETH holders and protocols depending on the OFT corridor absorb or wait out the impairment.  
This is increasingly plausible if Aave’s “mainnet fully backed” assessment is correct and Kelp chooses not to socialize losses across all native holders. [S36]

#### Scenario B — whole-system socialization
The deficit is spread across the entire `rsETH` system in some haircut, delayed redemption, or recapitalization structure.  
This would protect bridge users more but spread pain wider.

#### Scenario C — treasury / partner / external recapitalization
Kelp, affiliated treasuries, partner protocols, or negotiated support absorb part of the bridge deficit.  
This is the cleanest market outcome but depends on capacity and incentives.

#### Scenario D — hybrid
Native holders remain largely whole, bridge users get partial recapitalization, and lenders absorb the remainder through negotiated or governance-mediated resolution.

The important point is that **on-chain data tells you where the hole opened; it does not by itself tell you how governance will allocate the repair bill.**

---

## 4) Deeper on-chain analysis: what to do next

The new information expands the investigation scope. The original report focused heavily on the packet and the lending outflows. That remains necessary, but it is no longer sufficient. You now also need an **ecosystem-wide DVN topology and operational-dependency review**.

### 4.1 Investigation objectives

A proper deep dive now has to answer ten questions:

1. Was there a legitimate source-side event matching the delivered packet?
2. Which exact Kelp pathway accepted the bad packet?
3. Was the failure limited to one pathway or were multiple Kelp paths equivalently weak?
4. How many other live LayerZero OFT/OApp pathways are still `1/1` or effectively single-failure-domain routes despite nominal multi-DVN counts?
5. Which of those routes secure the most TVL?
6. Which of those routes are used in lending, margin, vault, or stablecoin systems?
7. What exact good assets were extracted by the attacker, where, and in what sequence?
8. Which reserves / lenders have already crystallized shortfall versus just temporary stress?
9. What off-chain operational dependencies sat behind the affected DVN?
10. What loss-allocation scenarios are implied by native-vs-bridged backing distinctions?

That is the updated deep-dive agenda.

### 4.2 Phase A — Packet proof

This remains step one.

You need a packet-level determination of whether the destination-side delivered message had a legitimate economic source event.

Do the following:

1. Decode the exploit `lzReceive(...)` input from the Ethereum transaction.  
2. Extract the origin tuple, nonce, GUID, payload recipient, and amount.  
3. Search the claimed source chain for:
   - `PacketSent`,
   - OFT burn / debit events,
   - source-side nonce continuity,
   - matching GUID or payload hash.  
4. Compare against adjacent nonces and legitimate neighboring packets.  
5. Determine whether:
   - no legitimate source event existed, or
   - a compromised source peer / poisoned verifier path caused a valid-looking but unauthorized message.

**Deliverable:** a packet-proof memo:  
`destination delivered -> source event exists / does not exist -> economic validity = yes / no`

This is still the most important single technical artifact in the case.

### 4.3 Phase B — Kelp pathway configuration proof

The original report already said this mattered. The new LayerZero note makes it mandatory.

For every Kelp rsETH pathway, enumerate:

- required DVNs,
- optional DVNs,
- thresholds,
- confirmation depths,
- executor settings,
- peer mappings,
- receive and send libraries,
- delegate / owner / admin addresses,
- recent config changes,
- rate limiters and circuit breakers.

Then classify each route as:

- **red:** 1/1 or operationally equivalent to 1/1,
- **orange:** multi-DVN on paper but concentrated in one operator cluster,
- **yellow:** better redundancy but weak pause / rate-limit controls,
- **green:** multi-DVN, independent operators, sane limits, explicit monitoring.

**Deliverable:** a Kelp route matrix.

### 4.4 Phase C — Ecosystem-wide 1/1 DVN census

This is the new major workstream.

The user explicitly asked for deeper on-chain analysis using tools, code, and AI agents. The best next move is not just more attacker tracing. It is an **ecosystem census**.

#### What to scan
- live LayerZero OFT deployments,
- major OApps that move assets or collateral,
- protocols where the asset is used in lending, vaults, stablecoins, or leverage.

#### What to flag
- `requiredDVNCount == 1`
- `optionalDVNCount == 0`
- all required DVNs controlled by one operator family
- public or weak RPC dependence
- no rate limits
- no pause or circuit-breaker mechanisms
- large TVL on top of weak configurations

#### Why this matters
The deepest risk question after this incident is not “what happened to Kelp?”  
It is:

> **How many other protocols are one infrastructure incident away from the same class of failure?**

That is the right portfolio-level question.

### 4.5 Phase D — Attacker money-flow map

This remains essential, but the narrative should focus on **good-asset extraction**, not just rsETH movements.

Track:

- exploit recipient,
- collateral deposits,
- Aave / Euler / Compound / other borrows,
- swaps into `WETH`, `ETH`, `wstETH`, or stables,
- cross-chain bridges,
- mixer deposits,
- exchange deposit addresses,
- gas funding and wallet-cluster relationships.

**Deliverable:** a graph of:
`bridge unlock -> collateral deposit -> borrow -> swap / bridge / launder`

### 4.6 Phase E — Lender damage decomposition

Do not treat “Aave bad debt” as one number.

Split by:

- chain,
- collateral form (native Ethereum rsETH vs bridged representation),
- borrowed asset,
- freeze timestamp,
- liquidation feasibility,
- realized vs projected shortfall.

Then scenario-model each bucket under:

- native mainnet rsETH full backing,
- bridge/L2 haircuts,
- partial Kelp recapitalization,
- full Kelp recapitalization.

**Deliverable:** a reserve-by-reserve and chain-by-chain shortfall table.

### 4.7 Phase F — Operational dependency review

This is the biggest addition driven by the new LayerZero note.

Public chain analysis alone will not answer it, but any serious internal deep dive must inspect:

- DVN RPC providers,
- quorum and fallback logic,
- load balancers and reverse proxies,
- DDoS protections,
- WAF / anti-bot layers,
- operator-key isolation,
- node diversity,
- stale-data and quorum-integrity checks,
- whether node disagreement would have failed closed,
- whether the system preferred liveness over security in a way that became exploitable.

This is where “internal code check” and “auto AI agents” become truly useful, because the critical path now includes off-chain code, infra config, and control-plane logic.

### 4.8 Recommended agent architecture

Below is the upgraded agent plan.

#### Agent 1 — `PacketAgent`
**Goal:** prove whether the delivered packet had a legitimate economic source.

**Outputs**
- decoded destination packet,
- neighboring nonce table,
- source-side search result,
- GUID / payload match report,
- confidence on forgery vs compromised-source-peer.

#### Agent 2 — `ConfigAgent`
**Goal:** enumerate Kelp route security.

**Outputs**
- per-path DVN threshold matrix,
- admin / delegate inventory,
- change timeline,
- path security classification.

#### Agent 3 — `PathwayCensusAgent`
**Goal:** scan the broader LayerZero ecosystem for concentrated verifier setups.

**Outputs**
- list of candidate 1/1 or equivalent protocols,
- TVL ranking,
- integration risk ranking,
- “highest urgency to review today” queue.

#### Agent 4 — `OpsDependencyAgent`
**Goal:** analyze non-chain operational dependencies behind each DVN / route.

**Outputs**
- RPC-provider map,
- concentration score,
- failover topology,
- liveness-vs-safety policy assessment,
- likely common-mode failure clusters.

#### Agent 5 — `FlowAgent`
**Goal:** cluster attacker wallets and trace good-asset outflows.

**Outputs**
- address cluster graph,
- borrower map,
- mixer / bridge / exchange touchpoints,
- recoverable vs likely-lost fund estimates.

#### Agent 6 — `LenderImpactAgent`
**Goal:** calculate protocol shortfall under different recovery assumptions.

**Outputs**
- current collateral and debt states,
- bad-debt scenarios by chain and reserve,
- supplier exposure map,
- sensitivity to Kelp recapitalization.

#### Agent 7 — `NarrativeAgent`
**Goal:** force every conclusion into a disciplined format:

`claim -> evidence -> confidence -> unresolved assumptions`

This matters because incidents like this create a lot of overconfident discourse. The right memo should state what is known, what is inferred, and what remains contingent.

### 4.9 Concrete code and workflow suggestions

#### A. Packet decoding
Use archive RPC + verified ABI to decode the exploit tx and source its logs.  
The Python skeleton from the original report still applies. [S14]

#### B. Kelp route and config extraction
For internally controlled or reproducible environments, LayerZero’s tooling supports path inspection through OApp config utilities. The docs explicitly mention commands like:

```bash
npx hardhat lz:oapp:config:get --oapp-config layerzero.config.ts
```

and pathway inspection workflows. [S31][S32]

For third-party live deployments, combine:

- LayerZero Scan / config checkers,
- verified contracts,
- Endpoint reads,
- event logs for config changes,
- repo deployment manifests.

#### C. Ecosystem risk scoring
Build a table like:

| protocol | token | chains | required_dvns | optional_dvns | operator_concentration | rate_limit | pause | TVL | lending_use | risk_score |
|---|---|---|---|---|---|---|---|---|---|---|

Then define a simple first-pass scoring function:

```python
def score_path(required_dvns, optional_dvns, same_operator_cluster, rate_limit, pause, lending_use, tvl):
    score = 0
    if len(required_dvns) == 1 and len(optional_dvns) == 0:
        score += 50
    if same_operator_cluster:
        score += 20
    if not rate_limit:
        score += 10
    if not pause:
        score += 10
    if lending_use:
        score += 10
    if tvl > 100_000_000:
        score += 20
    return score
```

This is not a final risk model. It is a triage tool.

#### D. Operational-dependency review
Have one internal agent read:
- infra-as-code,
- RPC-provider lists,
- failover configs,
- node health logic,
- WAF / anti-DDoS config,
- incident logs,
- verifier-service code paths.

Then have a second agent challenge its conclusions for:
- hidden single points,
- implicit trust assumptions,
- preference for liveness over security,
- gaps between documentation and runtime behavior.

#### E. Narrative synthesis
Never let one agent write the final memo by itself.  
Use a contradiction pass:
- Agent A writes the incident story.
- Agent B tries to falsify it.
- Agent C resolves only the claims that survive evidence checking.

That structure is much more reliable than a single “smart” summarizer.

---

## 5) Final on-chain narrative: implied impact, loss bearers, responsibility, and future risk

### 5.1 The cleanest one-paragraph narrative

The most accurate current narrative is:

> **KelpDAO’s rsETH LayerZero pathway was running a production 1/1 verifier topology. LayerZero now says attackers manipulated the sole verifier’s downstream RPC path and steered it toward malicious nodes under DDoS pressure, allowing a forged cross-chain packet to be treated as valid. Ethereum then accepted the packet and Kelp’s adapter released 116,500 canonical rsETH from its lockbox. The attacker used that rsETH as collateral, mainly on Aave, to borrow good assets. So the exploit origin was a bridge/verifier-stack failure; the biggest downstream financial stress showed up on lenders because composability turned the bridge failure into borrowed-asset losses and liquidity stress.** [S3][S14][S27][S28][S36]

That is the updated story in one paragraph.

### 5.2 Who lost money?

The answer is now more layered than it looked during the first hours.

#### A. The bridge / OFT corridor definitely lost solvency
The Ethereum adapter released `116,500 rsETH` that should not have been released through a valid bridge flow. That is the primary on-chain deficit. [S14]

#### B. The attacker extracted good assets from lenders
Aave and potentially other lenders allowed the attacker to transform that collateral into borrowed good assets. Whether every dollar of early estimated “bad debt” remains final is still open, but the balance-sheet shock was real. [S3][S4][S19][S37]

#### C. Bridged / L2 rsETH users are now central to the loss-allocation question
If Aave is right that native Ethereum mainnet rsETH remains fully backed, then the most natural location for persistent impairment is the **bridge and bridged-asset layer**, not necessarily all native rsETH holders. [S36]

That means the likely first-loss or first-uncertainty class is:
- bridged rsETH holders,
- L2 users,
- protocols holding or integrating non-mainnet rsETH forms,
- and lenders exposed to those forms.

#### D. Aave suppliers still took immediate damage even if not all losses are final
Even if native mainnet collateral proves sound enough to mitigate part of the feared bad debt, Aave suppliers already took:
- liquidity stress,
- reserve freezes,
- utilization shock,
- governance and confidence risk,
- and potentially still some crystallized shortfall on the bridged / impaired side. [S3][S4][S25][S37]

So the correct answer is not “Aave lost nothing because mainnet rsETH is backed.”  
The correct answer is:

> **Aave definitely absorbed the immediate second-order impact; the remaining question is how much of that becomes permanent bad debt after the bridge-hole allocation is decided.**

### 5.3 Where did the money go?

At a high level:

1. canonical `rsETH` moved from the Ethereum adapter to the attacker; [S14]
2. the attacker posted it as collateral; [S19][S26]
3. the attacker borrowed good assets (`WETH`, `ETH`, some `wstETH`, etc.); [S19][S26]
4. those good assets became the real extracted value;
5. further tracing should focus on swaps, bridges, mixers, and exchange exits. [S22]

This is important because it means the main victim set is not simply “who bought rsETH after a dump.”  
The main victim set is closer to:

- bridge / escrow solvency,
- lenders and suppliers,
- and whichever stakeholder class ultimately gets assigned the bridge deficit.

### 5.4 Who should take responsibility?

This has two parts: **causal responsibility** and **financial-loss responsibility**.

#### Causal responsibility

**Primary:** **KelpDAO**  
Because the asset, bridge topology, and application security choice were Kelp’s. It chose to secure a major production token route with a 1/1 DVN design. [S13][S27][S28][S42]

**Shared and materially higher than before:** **LayerZero / LayerZero Labs verifier operations**  
Because the new note says the attack path involved the DVN’s downstream RPC infrastructure and malicious-node steering. If the sole validator path that failed was a LayerZero Labs DVN and its off-chain trust chain was compromised, then LayerZero’s responsibility is not merely reputational. It is part of the direct causal chain. [S27][S28]

**Downstream but real:** **Aave governance / risk process**  
Aave did not cause the exploit. But it did make rsETH a large, loopable collateral asset and therefore magnified the extractable value available once the bridge path broke. [S5][S6]

#### Financial-loss responsibility

This is not fully determined by on-chain evidence. It depends on what the involved teams decide to do.

Still, the public-data view suggests:

- **KelpDAO** is under the strongest remediation pressure because the asset and bridge failed there.
- **LayerZero** is under more responsibility pressure than in the first report because its own note now implicates its DVN / RPC path.
- **Aave** may still have to protect suppliers or socialize some losses even though Aave was not the exploit origin.
- **Users** should not be treated as the cause of the problem.

My revised view is:

> **KelpDAO remains the primary remediation center; LayerZero now appears to bear meaningful shared operational responsibility; Aave bears downstream risk-management responsibility but not exploit-origin responsibility.**

### 5.5 Could there be further crash, hack, or linked-protocol impact?

Yes. The risk is now broader than one drained bridge.

#### 1. More 1/1 or effectively concentrated pathways may still be live
This is the main systemic concern. Until protocols prove their routes are multi-DVN and operationally independent, the incident cannot be treated as fully isolated. [S30][S31][S33][S35]

#### 2. Other protocols may face user runs even without direct technical exposure
The pause wave already proves this. Users do not neatly distinguish “same asset” from “same cross-chain trust surface.”

#### 3. Bridged-asset repricing may continue
Even if native mainnet rsETH remains whole, bridged forms and bridge-dependent strategies can still reprice lower or remain frozen while resolution is negotiated.

#### 4. Aave and other lenders may face prolonged governance stress
Frozen reserves, utilization problems, and unresolved shortfall discussions can create slow-burning damage even after the attacker has moved on. [S25][S37]

#### 5. Market narratives may overcorrect against all LayerZero apps
This is already happening to some extent. The correct message is not “every LayerZero app is broken”; the correct message is “every LayerZero app now needs a verifiable security-topology audit.”

### 5.6 What is *not* currently supported by the evidence

The evidence does **not** currently support any of the following broad claims:

- Ethereum consensus was hacked.
- Aave’s core lending contracts were hacked.
- EigenLayer core restaking logic was hacked.
- Every LayerZero-connected application is broken.
- Every native mainnet rsETH holder is definitely insolvent.

Those are overstatements.

### 5.7 The board-style bottom line

If this were being presented to an investment committee, risk committee, or protocol foundation board, my summary would be:

1. **Incident class:** verifier-stack / bridge-ops compromise on a production single-DVN path.  
2. **Exploit origin:** KelpDAO rsETH LayerZero pathway, not Aave code.  
3. **Exploit mechanism:** sole verifier accepted a forged message after RPC-path manipulation; Ethereum adapter unlocked canonical rsETH.  
4. **Immediate extracted value:** good assets borrowed against that rsETH, mainly through Aave.  
5. **Primary risk lesson:** application-chosen modular security is only as strong as its weakest verifier and the operational path behind it.  
6. **Current first-priority task:** ecosystem-wide census of LayerZero 1/1 and operator-concentrated pathways.  
7. **Most likely loss-allocation battleground:** bridge/L2 claimants vs wider socialization vs external recapitalization.  
8. **Responsibility view:** Kelp primary, LayerZero shared and materially implicated, Aave downstream amplifier.  

---

## 6) Updated answers to the user’s five core questions

### 1. What’s the mechanism?

The updated mechanism is:

- KelpDAO ran a production LayerZero route for rsETH with a **1/1 DVN** setup.
- LayerZero now says attackers **poisoned the DVN’s downstream RPC infrastructure**, controlled some RPC nodes, and used **DDoS pressure** to steer the system toward malicious nodes.
- That let the sole verifier accept a forged or economically invalid cross-chain packet.
- Ethereum `EndpointV2` delivered it to the Kelp adapter.
- The Ethereum lockbox released **116,500 canonical rsETH** to the attacker.
- The attacker used that rsETH as collateral to borrow real assets from Aave and others. [S14][S27][S28]

### 2. What’s the current impact?

- Kelp paused rsETH contracts across mainnet and several L2s. [S1]
- LayerZero says other multi-DVN apps are unaffected, replaced compromised RPC nodes, and suspended services for `1/1` apps while forcing migration toward multi-DVN. [S27][S28]
- Aave froze rsETH / wrsETH and then WETH on affected markets, later said Ethereum mainnet rsETH remains fully backed, and is still evaluating resolutions. [S3][S4][S36]
- Dozens of protocols responded with pauses, freezes, or reconfiguration, with at least 15 named public bridge suspensions in one compiled list. [S33][S34][S35]
- The market experienced a real trust and liquidity shock, including major Aave TVL outflows. [S18][S37]

### 3. What does the analyst landscape say now?

The best current analyst synthesis is:

- not an Aave code exploit,
- not a simple token-contract mint bug,
- not just a Kelp config error,
- but a **shared failure between application security choices and verifier operational infrastructure**,
- amplified by lending composability.

The risk lens has widened from “one hacked protocol” to “how much hidden common-mode verifier concentration exists across LayerZero-based applications?”

### 4. What deeper on-chain / tooling / AI-agent analysis should we do next?

In order:

1. **Packet proof** — prove whether the delivered message had a legitimate source event.  
2. **Kelp route proof** — enumerate every rsETH pathway and verify whether only one or many were 1/1.  
3. **Ecosystem 1/1 census** — scan other LayerZero apps for concentrated verifier setups.  
4. **Money-flow map** — track all good-asset extraction and laundering routes.  
5. **Lender-debt decomposition** — split native-vs-bridged collateral, chain by chain.  
6. **Operational review** — inspect DVN RPC dependencies, failover logic, and DDoS resilience.  
7. **Narrative synthesis** — present conclusions as `claim -> evidence -> confidence -> assumptions`.

### 5. From on-chain information, how should we narrate the final information?

Narrate it as:

> **a verifier-stack compromise on a single-DVN LayerZero route caused a bridge lockbox release, which the attacker then converted into borrowed good assets through DeFi lenders.**

Then answer the stakeholder questions this way:

- **Who lost money first?** The bridge/OFT corridor definitely lost solvency; lenders took immediate second-order damage.  
- **Who may ultimately absorb the loss?** Still unresolved — likely some mix of bridge claimants, Kelp remediation, and downstream lender governance, depending on recapitalization design.  
- **Where did the money go?** From the adapter to the attacker, then into collateral deposits and out as borrowed good assets.  
- **Who should take responsibility?** Kelp primarily, LayerZero meaningfully and more directly than before, Aave for downstream risk management but not exploit origin.  
- **Could there be further linked impact?** Yes, especially for protocols still running one-DVN or operationally concentrated LayerZero routes.

---

## Appendix A — Why the DVN issue is massive from a risk perspective

This appendix is the biggest strategic addition to the report.

### A.1 User risk

For users, the new information is massive because it reveals that:

- “I hold a bridged asset” is not just token risk; it is **verifier topology risk**.
- “Mainnet fully backed” may not mean “my bridged representation is fully redeemable right now.”
- a protocol can appear technically unaffected but still pause service because it shares the same operational trust surface.

In practical terms, users now need to ask of any omnichain asset:
- How many verifiers protect it?
- Are they independent?
- What infrastructure do they depend on?
- What happens if the bridge is paused but the mainnet token stays whole?
- Where do I rank in the loss waterfall?

### A.2 Protocol risk

For protocols, the incident is massive because it shows how easy it is to carry hidden **common-mode infrastructure risk**.

A protocol may think:
- “we do not list rsETH,”
- “we are not exposed to Kelp,”
- “we are safe.”

But if it runs:
- the same one-DVN pattern,
- the same operator cluster,
- or the same un-audited RPC / failover trust chain,

then its risk is correlated even if its asset is different.

That is exactly why the ecosystem response wave matters.

### A.3 Lending-protocol risk

For lenders, the incident shows that bridge risk should not be modeled merely as:
- price volatility,
- slashing risk,
- or liquidity risk.

It must also be modeled as:
- **message-verification failure risk**,
- **bridge solvency risk**,
- **redemption-path impairment risk**, and
- **cross-chain claim seniority ambiguity**.

That is a different and harder risk class.

### A.4 Governance and legal risk

Another under-discussed issue is claim priority.

If native mainnet rsETH stays whole but bridge claimants are impaired, questions arise:

- Are bridged holders junior to native holders?
- Is the bridge a separate solvency bucket or implicitly socialized with the whole token system?
- Did protocol docs make that hierarchy clear?
- If not, what legal or reputational pressure follows?

This is where a “technical exploit report” meets real governance and legal risk.

---

## Appendix B — Important addresses and transaction

- **Exploit tx:** `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222`
- **LayerZero EndpointV2 (Ethereum):** `0x1a44076050125825900e736c501f859c50fE728c`
- **Kelp Ethereum RSETH_OFTAdapter:** `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3`
- **Exploit recipient / attacker address:** `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b`
- **Origin tuple decoded in exploit tx:** `srcEid=30320`, `sender=0xc3eACf0612346366Db554C991D7858716db09f58`, `nonce=308`
- **Canonical rsETH token:** `0xa1290d69c65a6fe4df752f95823fae25cb99e5a7`

---

## Appendix C — Source list

### Official / protocol / primary technical sources
- **[S1] Kelp official incident statement (X):** https://x.com/KelpDAO/status/2045595819035046148
- **[S2] LayerZero initial incident statement (X):** https://x.com/LayerZero_Core/status/2045702138521870481
- **[S3] Aave official incident thread:** https://governance.aave.com/t/rseth-incident-2026-04-18/24481
- **[S4] Aave official WETH freeze update:** https://governance.aave.com/t/rseth-incident-2026-04-18/24481/3
- **[S5] Aave / Chaos Labs rsETH LT/LTV update:** https://governance.aave.com/t/arfc-rseth-ltv-lt-update/21305
- **[S6] Aave proposal adding WETH to rsETH E-Mode:** https://governance.aave.com/t/direct-to-aip-add-weth-to-the-rseth-lst-e-mode-on-aave-core-instance/23425
- **[S7] Aave LRT and wstETH unification / rsETH risk assumptions:** https://governance.aave.com/t/arfc-lrt-and-wsteth-unification/21739
- **[S8] LayerZero protocol overview:** https://docs.layerzero.network/v2/developers/evm/protocol-contracts-overview
- **[S9] LayerZero DVN overview:** https://docs.layerzero.network/v2/workers/off-chain/dvn-overview
- **[S10] LayerZero message security:** https://docs.layerzero.network/v2/concepts/protocol/message-security
- **[S11] LayerZero glossary (OFT Adapter lockbox model):** https://docs.layerzero.network/v2/concepts/glossary
- **[S12] LayerZero issue-asset overview (lockbox and BurnMint trade-off):** https://docs.layerzero.network/crosschain/issue-asset/overview
- **[S13] Kelp public rsETH repo / deployments:** https://github.com/Kelp-DAO/LRT-rsETH
- **[S14] Etherscan exploit tx:** https://etherscan.io/tx/0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222
- **[S25] Aave rate-model adjustment update:** https://governance.aave.com/t/rseth-incident-2026-04-18/24481/32
- **[S27] LayerZero updated note (X):** https://x.com/LayerZero_Core/status/2046081551574983137
- **[S30] LayerZero Integration Checklist:** https://docs.layerzero.network/v2/tools/integration-checklist
- **[S31] LayerZero example quickstart showing one-DVN config:** https://docs.layerzero.network/v2/deployments/evm-chains/bsc-testnet-oft-quickstart
- **[S32] LayerZero OFT Quickstart:** https://docs.layerzero.network/v2/developers/evm/oft/quickstart
- **[S36] Aave latest rsETH backing update (X):** https://x.com/aave/status/2045944827510939696
- **[S42] LayerZero whitepaper v2.1.1:** https://layerzero.network/publications/LayerZero_Whitepaper_V2.1.1.pdf

### Secondary reporting / relays of official statements / analyst synthesis
- **[S18] CoinDesk on early Aave TVL drop:** https://www.coindesk.com/tech/2026/04/19/aave-records-usd6-billion-tvl-drop-as-kelp-hack-exposes-structural-risk-at-defi-lender
- **[S19] Lookonchain estimate of Aave borrow / bad debt:** https://x.com/lookonchain/status/2045829961655984335/photo/2
- **[S22] ZachXBT on attacker and Tornado-linked funding paths:** https://x.com/zachxbt/with_replies
- **[S26] DefiPrime synthesis / bridge-centric framing:** https://defiprime.com/kelpdao-rseth-exploit
- **[S28] Binance / BlockBeats summary of LayerZero’s updated note:** https://www.binance.com/en/square/post/314441048711377
- **[S33] Foresight / Binance report listing 15+ protocol pauses:** https://www.binance.com/en/square/post/314113980774098
- **[S34] ether.fi pause report:** https://www.binance.com/en/square/post/04-19-2026-etherfi-layerzero-314078683660497
- **[S35] CertiK Pulse updates on Curve, Orderly, BitGo / BiTGlobalTrust responses:** https://skynet.certik.com/pulse
- **[S37] TradingView / Cointelegraph on Aave TVL drop and current freeze state:** https://www.tradingview.com/news/cointelegraph:b8de970cb094b:0-aave-s-tvl-tanks-8b-a-day-after-293m-kelp-dao-hack/


### Additional sources added in v3 (systemic / route-level risk)
- **[S43] LayerZero Worker Services:** https://docs.layerzero.network/v2/concepts/verification-execution-services
- **[S44] LayerZero Configuring Pathways:** https://docs.layerzero.network/v2/get-started/create-lz-oapp/configuring-pathways
- **[S46] WBTC official pause statement (X):** https://x.com/WrappedBTC/status/2045890094008316154
- **[S47] WBTC Medium statement on pausing LayerZero transfers and taking the DVN offline:** https://medium.com/%40wbtc-network/wbtc-temporarily-pauses-layerzero-cross-chain-transfers-following-rseth-incident-09b3069d8cf4
- **[S48] ether.fi official pause statement (X):** https://x.com/ether_fi/status/2045642195991179750
- **[S49] Ethena official pause statement (X):** https://x.com/ethena/status/2045604492239159793
- **[S50] Ethena pause-extension report / mirror:** https://www.techflowpost.com/en-US/newsletter/120290
- **[S51] Euler pause report / mirror:** https://www.binance.com/en/square/post/04-19-2026-euler-labs-eul-rseth-314042844065537
- **[S52] Kamino pause report / mirror:** https://www.binance.com/en/square/post/314079737123905
- **[S53] LayerZero Scan snippet — weETH route showing Nethermind + LayerZero Labs + Canary (3 required DVNs):** https://layerzeroscan.com/tx/0x5bd1ccaefbf81717ec421d8b1e4c26b168c9fa81df3883a6675a1b31e638e38a
- **[S54] LayerZero Scan snippet — weETH route showing LayerZero Labs + Nethermind (2 required DVNs):** https://layerzeroscan.com/tx/0x7b9f66d5b2d52f8c6fbc5e975f1ea1c4f6264dcf3a12bf9531a053eeffa11ee4
- **[S55] LayerZero Scan snippet — Ethena route showing requiredDVNCount = 2:** https://layerzeroscan.com/tx/0x7eb65e6d1b095dacf6e854d88b6c91317d94d59c63f069c2cf51f19b759fd99d
- **[S56] LayerZero Scan snippet — USDT0 route showing USDT0 + LayerZero Labs (2 required DVNs):** https://layerzeroscan.com/tx/0xe918e75dcaf29c7461916d68cb3eef2ba8e97269d30e0957023b07fa773b7260
- **[S57] LayerZero Scan snippet — WBTC route showing BitGo as sole required DVN (1 required DVN):** https://layerzeroscan.com/tx/0xb94f7a7119e9e4cc630fedad5f4df863af051a97cbdf28a6911db22f9e36bbd8
- **[S58] LayerZero Scan snippet — WBTC route showing Nethermind + LayerZero Labs (2 required DVNs):** https://layerzeroscan.com/tx/0x0eee1b13a2a9c0ae7e7ea937ae2a487394785f8e65443ef97b5dbddf859a7940
- **[S59] LlamaRisk — LayerZero OFT Standard: DeFi Exposure & Risk:** https://www.llamarisk.com/research/layerzero-oft-standard-defi-exposure-risk
- **[S61] LayerZero Scan snippet — LayerZero Labs + Google (2 required DVNs):** https://layerzeroscan.com/tx/0x3691542f3f64cef3920b803dd36fe8ae90b82739497a9895e26738653972745e
- **[S62] LayerZero Scan snippet — Horizen + LayerZero Labs (2 required DVNs):** https://layerzeroscan.com/tx/0x7370aae369ba0a887e230d0e9e9b63ae9ee82efb17616d6df957fc10f1ad5107
- **[S63] LayerZero Scan snippet — LayerZero Labs + Canary (2 required DVNs):** https://layerzeroscan.com/tx/0xda7b589ee7003f93a13eaa8e7fefcf87e10a0704a9ec3a51f2c3378fc90981db
- **[S64] LayerZero Scan snippet — Horizen + Canary + Nethermind (3 required DVNs):** https://layerzeroscan.com/tx/0x00fcececb6e99668d0a5e6b269d99aa88cd1ce21727eea80e936cdd80a2bbd53
- **[S65] LayerZero Scan snippet — Frax + LayerZero Labs + Horizen (3 required DVNs):** https://layerzeroscan.com/tx/0x3f230c5731e96bab160d6ed6159880722b3e8b7eadf28106ece033b76ac20884


---

## Appendix D — v3 systemic-risk addendum: why raw DVN count is not enough

### D.1 New conclusion in one line

The new risk frame is: **route security = independent failure domains, not raw DVN count**.

LayerZero’s own docs describe DVNs as “independent verification services” and say worker services are off-chain infrastructure. The official incident note says the rsETH exploit involved poisoned downstream RPC infrastructure, malicious-node control, and DDoS-driven steering of verifier behavior. Taken together, the lesson is not only “1/1 is bad.” The lesson is that **2/2 or 3/3 only helps if the verifiers are operationally independent in the places that mattered in this exploit.** [S27][S28][S43][S59]

What changed here is not a new confirmed second exploit. It is the **threat model**. Once the reported root cause includes shared off-chain chain-data infrastructure, the correct audit question becomes: “How many truly independent data-and-verification paths protect a given route?” rather than “How many DVNs are listed in `requiredDVNs`?” [S27][S28][S43][S59]

### D.2 Why the effective threshold can be lower than the nominal threshold

For a given LayerZero route, the on-chain `requiredDVNCount` is only the **nominal threshold**. The **effective threshold** is the smallest shared dependency set whose compromise can make all required verifiers agree on a false packet.

A useful mental model is:

- **nominal threshold:** the number written in the ULN config;
- **effective threshold:** the minimum number of *independent failure domains* an attacker must compromise to force verification.

In a healthy 3/3 design, an attacker should need to break three genuinely independent trust domains. But if those three DVNs all depend on the same chain-data vendor, the same failover RPC pool, the same CDN / routing layer, the same proof normalizer, or the same outsourced signing / orchestration layer, then the effective threshold can collapse sharply. That is an inference from the architecture and the incident note, not yet a protocol-wide proven fact. Still, it is the right hypothesis to test next. [S27][S28][S43][S59]

The practical common-mode dependencies to check first are:

1. shared RPC vendor or shared private fullnode / archive-node cluster;
2. shared automatic failover logic that can be pushed toward malicious nodes under DDoS;
3. shared cloud region / network edge / CDN / BGP path;
4. shared signer orchestration, key custody, or HSM provider;
5. shared parser / proof-normalizer / event-indexing pipeline;
6. shared human operator or affiliated operator running nominally “different” DVNs;
7. identical client implementations with a common parser or consensus-view bug.

That is why the statement “this route uses 2 DVNs” is incomplete. The right statement is “this route uses 2 DVNs that are or are not independent across chain-data, failover, signing, software, and operations.”

### D.3 Route-level configs, not protocol brand names, are the real unit of risk

LayerZero’s docs are explicit that applications operate over **directional pathways** and that A→B and B→A must be reviewed separately. The checklist says peers, DVNs, libraries, and executors must be validated on every pathway, and the pathway-config docs show that each pair of chains can carry its own `sendConfig` and `receiveConfig`. [S30][S43][S44]

This matters because a statement like “Protocol X uses 2 DVNs” can be false or misleading in at least three ways:

- one chain pair may use 2/2 while another uses 3/3;
- the send side and receive side may differ;
- one direction may fall back to defaults or a weaker library/config than the reverse direction.

That means the correct audit object is not “Ethena” or “ether.fi” in the abstract. It is **each directional route for each asset.** [S30][S43][S44]

### D.4 What the public spot checks suggest so far (illustrative, not exhaustive)

Your screenshot is useful because it shows the right level of granularity: an app address, a remote EID, and the actual `getUlnConfig` result for that route. The screenshoted route shows `requiredDVNCount = 2` with two concrete `requiredDVNs`, which is exactly how this ecosystem now has to be reviewed — route by route, not by brand label.

Public LayerZero Scan search snippets suggest that prominent OFT routes are indeed heterogeneous:

- **weETH / ether.fi:** one public mainnet snippet shows `requiredDVNNames = Nethermind; LayerZero Labs; Canary` with `requiredDVNCount = 3`, while another public mainnet snippet shows `requiredDVNNames = LayerZero Labs; Nethermind` with `requiredDVNCount = 2`. That alone is enough to show that different weETH routes may not share one universal threshold. [S53][S54]

- **USDT0:** multiple public LayerZero Scan snippets show routes with `requiredDVNNames = USDT0; LayerZero Labs` and `requiredDVNCount = 2`. That means at least some USDT0 routes already rely on a dual-verifier design rather than a 1/1 design. [S56]

- **Ethena / USDe:** public LayerZero Scan snippets show at least some Ethena routes with `requiredDVNCount = 2`, while your supplied screenshot says one checked Ethena route requires 3 DVNs. The safest conclusion is not “Ethena is 2/2” or “Ethena is 3/3.” The safest conclusion is that **route-specific verification is necessary before making any protocol-wide claim.** [S55]

- **WBTC via LayerZero:** public LayerZero Scan search snippets are especially instructive because they appear to show heterogeneous routes: one mainnet snippet shows a WBTC route with `requiredDVNNames = BitGo` and `requiredDVNCount = 1`, while another shows a WBTC route with `requiredDVNNames = Nethermind; LayerZero Labs` and `requiredDVNCount = 2`. I would not make a sweeping statement from snippets alone, but they are strong evidence that **one global DVN-count label per token is unsafe.** [S57][S58]

The right takeaway from these spot checks is not that all these protocols are compromised. The right takeaway is that **the verification surface is heterogeneous, directional, and operationally complex enough that broad protocol-level assumptions are now a risk in themselves.**

### D.5 Likely impact protocols: who moves to the top of the review queue

Here “likely impact” does **not** mean “already hacked.” It means “most likely to suffer forced pauses, redemption uncertainty, collateral haircuts, liquidity stress, or governance fallout if correlated-DVN risk proves material on their routes.”

#### Tier 1 — direct LayerZero OFT / bridge operators with public pause or reconfiguration signals

A compiled report cited more than 15 protocols that paused LayerZero OFT functionality after the rsETH incident, including **Ethena, TRON DAO, ApeCoin/ApeChain, ether.fi, mETH Protocol, Solv Protocol, MOCA Foundation, River, f(x) Protocol, Re, cap, Agora, Avant, Flare, and Euler Labs**. Separate official snippets show **ether.fi** paused LayerZero bridging for `weETH` and `eETH`, **Ethena** paused and later extended the pause on its OFT bridge pending better RCA, **Euler** paused the `EUL` OFT bridge, and **WBTC** said all cross-chain transfers via LayerZero were temporarily paused. [S33][S48][S49][S50][S51][S46][S47]

From a risk-review standpoint, these are high-priority not because we know they are broken, but because they themselves judged the risk serious enough to pause or extend a pause. That is an economically meaningful signal.

#### Tier 2 — downstream DeFi venues that accept or wrap OFT assets

The first report already established that downstream lenders and vault venues amplified the Kelp incident. Aave froze affected markets, other lenders and vaults responded, and Kamino later said it temporarily suspended interactions with core markets related to LayerZero tokens such as **USDS, LBTC, and FBTC**. In addition, earlier compiled reporting said protocols such as **SparkLend, Fluid, and Lido Earn** took defensive action around rsETH-linked exposure. [S3][S4][S17][S52]

This tier matters because even if a direct issuer’s bridge survives technically, downstream venues can still create user loss through:
- emergency delistings,
- collateral factor cuts,
- redemptions or bridge pauses,
- forced unwinds of leveraged positions,
- or liquidity fragmentation between “native” and “bridged” versions of the same ticker.

#### Tier 3 — protocols whose “independence” is only nominal

The hidden tier is the set of protocols that might currently think they are safe because they already run 2/2 or 3/3. These are the most important review candidates if the common-mode hypothesis is correct. Public route snippets show examples of stacks built from combinations such as:
- LayerZero Labs + Nethermind,
- LayerZero Labs + Google,
- LayerZero Labs + USDT0,
- LayerZero Labs + Canary,
- Horizen + LayerZero Labs,
- and various 3-of-3 mixes including Horizen / Canary / Nethermind, or Frax / LayerZero Labs / Horizen. [S54][S56][S61][S62][S63][S64][S65]

Those combinations are only as strong as their **real operational independence**. Until operators publish chain-data, failover, and signing-dependency disclosures, this tier should be treated as “under-reviewed,” not “proven safe.”

### D.6 Risk narration for users and protocols

The cleanest way to narrate the new situation is:

> **The Kelp incident proved that raw verifier count is not the same as real security. A 1/1 route failed catastrophically. The new concern is that some multi-DVN routes may still have much lower effective security than their on-chain count suggests if the required DVNs share hidden infrastructure dependencies.**

For **users**, the immediate implication is not “withdraw from everything LayerZero today,” but:
- do not assume “2 DVNs” or “3 DVNs” means safe without route-level independence evidence;
- ask whether your asset is native, bridged, or an OFT representation;
- ask whether redemption is direct, paused, or governance-dependent;
- assume that pause risk and lender-haircut risk can hit before a route is proven compromised.

For **protocols**, the implication is sharper:
- asset risk models must move from token-level labels (“weETH is fine”, “USDT0 is fine”) to **route-level security inventories**;
- multi-DVN design must be scored by **effective independent failure domains**, not by `requiredDVNCount` alone;
- high-LTV collateral treatment for OFT assets should be reconsidered until route inventories and independence attestations are published.

### D.7 Immediate deep-dive steps I would take next

This should now be the operational checklist for any protocol or analyst extending the investigation:

1. **Build a full pathway inventory**
   - enumerate every active A→B and B→A path for every LayerZero-connected asset the protocol touches;
   - extract `getSendLibrary`, `getReceiveLibrary`, `getConfig(..., 2)` for both directions;
   - flag any path falling back to defaults or using weaker receive-side than send-side config. [S30][S43][S44]

2. **Map the real dependency graph for every required DVN**
   - chain-data source(s): self-hosted nodes, third-party RPCs, private mirrors;
   - failover logic under node health degradation / DDoS;
   - signer/HSM architecture;
   - cloud regions, load balancers, DNS/CDN, and message brokers;
   - operating team / affiliate overlap.

3. **Compute an “effective threshold” score**
   - nominal threshold from ULN config;
   - adjusted threshold after collapsing shared providers and shared operators into common failure domains;
   - maximum bridgeable value or collateral cap conditioned on that adjusted threshold.

4. **Reprice downstream risk**
   - if route independence is not demonstrated, treat the asset as closer to a custodial or centrally-governed bridge claim than to a native canonical asset;
   - cut LTVs / LT, raise reserve factors, or isolate markets until route proofs are published.

5. **Demand public attestations**
   - every major OFT issuer should publish a route matrix: chain pair, send lib, receive lib, required DVNs, optional DVNs, threshold, and independence disclosures;
   - every lender should publish which OFT routes are acceptable as collateral and why.

### D.8 Bottom line of this new addendum

My updated strategic judgment is:

> **The market should stop asking “How many DVNs does this token use?” and start asking “How many independent failure domains protect this exact route?”**

That is the real lesson from the LayerZero note plus the public pathway spot checks. The Kelp route was the one that actually blew up. But the larger systemic issue is that the ecosystem appears to have been tracking nominal DVN counts while underpricing the possibility of correlated off-chain verifier dependencies.


---

## Final judgment

If this report has to be compressed into two sentences, use this:

> **The realized exploit was still a KelpDAO rsETH LayerZero-route failure on a 1/1 verifier topology, not an Aave core smart-contract exploit.**
>
> **But the larger systemic lesson is bigger than Kelp: raw DVN count is not the right security metric; the relevant metric is independent failure domains per directional route. Until route-by-route independence audits exist, a meaningful slice of the LayerZero OFT ecosystem should be treated as under-reviewed rather than presumptively safe.**


---

## Appendix E — Final review for use as an agent-system baseline

This appendix is not new incident evidence. It is a control layer for how an agent system should read and extend the report.

### E.1 Non-negotiable analytical rules

Any agent operating on this case should follow these rules.

1. **Separate exploit origin from downstream loss sink.**  
   The exploit origin is the bridge / verifier path. The largest visible downstream damage sink may be Aave or another lender. Those are not the same thing.

2. **Separate native Ethereum rsETH from bridged / OFT rsETH.**  
   Do not merge mainnet solvency, bridge-corridor solvency, and downstream collateral value into one number.

3. **Route-level statements beat protocol-level statements.**  
   "Protocol X uses 2 DVNs" is not a usable conclusion. The correct object of analysis is:  
   `asset + chain A + chain B + send direction + receive direction + exact config + effective dependency map`.

4. **Nominal DVN count does not equal effective security.**  
   Agents must compute both:
   - `nominal_threshold`
   - `effective_independent_failure_domains`

5. **On-chain proof outranks social claims.**  
   X/TG posts, screenshots, and community dashboards are leads. They become evidence only after being tied to:
   - explorer data,
   - direct contract reads,
   - verified source code,
   - governance records,
   - or first-party incident notes.

6. **Every strong claim must be tracked as structured evidence.**  
   The minimum claim record is:
   - `claim_id`
   - `claim_text`
   - `evidence_ids`
   - `confidence`
   - `owner_agent`
   - `last_checked_at`
   - `alternative_explanations`
   - `open_dependencies`

7. **Keep uncertainty visible.**  
   Use four confidence buckets only:
   - `confirmed`
   - `strongly_supported`
   - `plausible`
   - `speculative`

8. **Do not over-attribute responsibility from partial evidence.**  
   Distinguish:
   - exploit-origin responsibility,
   - control-failure responsibility,
   - downstream risk-management responsibility,
   - and final loss-allocation responsibility.

9. **Do not publish system-wide claims from one route sample.**  
   A single `getUlnConfig` result is route evidence, not ecosystem proof.

10. **Maintain a clean chain of custody for artifacts.**  
    Every derived table, graph, and memo should be reproducible from raw data plus code version.

### E.2 The case questions the agent system must answer

The system should treat the investigation as a finite set of answerable questions.

#### Core exploit questions
1. What exact packet was delivered on Ethereum?
2. Did a legitimate economic source event exist for that packet?
3. Which exact Kelp route and peer mapping accepted it?
4. What exact on-chain and off-chain conditions made acceptance possible?

#### Financial-impact questions
5. How much canonical value left the lockbox?
6. Which good assets were extracted downstream?
7. Which lenders, LPs, or users are exposed, by chain and reserve?
8. What portion of the impact is temporary liquidity stress versus durable shortfall?

#### Ecosystem-risk questions
9. Which other LayerZero-connected routes are `1/1`?
10. Which routes are nominally `2/2` or `3/3` but operationally correlated?
11. Which downstream protocols would be damaged first if another route failed?

#### Governance and remediation questions
12. Who controls each affected contract and config surface?
13. What emergency actions were taken and when?
14. Which loss-allocation scenarios are technically possible?
15. What evidence would move a claim from "plausible" to "confirmed"?

### E.3 Minimum artifact set before the system writes any strong conclusion

Before an agent writes a board-level conclusion, the following artifacts should exist.

- `packet_proof.md`
- `exploit_tx_decoded.json`
- `source_chain_nonce_table.parquet`
- `kelp_route_matrix.parquet`
- `attacker_cluster_graph.json`
- `borrow_and_swap_ledger.parquet`
- `reserve_shortfall_scenarios.parquet`
- `dvn_dependency_map.parquet`
- `timeline.csv`
- `claim_registry.jsonl`
- `open_questions.md`

If any one of these is missing, the system should downgrade confidence and say so explicitly.

---

## Appendix F — Complete technical and on-chain workflow for AI agents

This appendix is written as an implementation-grade workflow. It is intentionally prescriptive so an agent system can execute it.

### F.1 Operating model

Use a two-layer architecture:

- **Execution layer:** agents that collect data, decode contracts, trace flows, and compute exposures.
- **Adjudication layer:** agents that challenge, reconcile, and narrate the execution-layer outputs.

No single agent should have authority to both collect raw evidence and publish the final conclusion without review.

### F.2 Suggested case identifier and repository layout

Use a deterministic case identifier:

```text
case_id = kelp_rseth_layerzero_aave_2026_04_18
```

Suggested repo / workspace layout:

```text
cases/
  kelp_rseth_layerzero_aave_2026_04_18/
    README.md
    config/
      chains.yaml
      contracts.yaml
      sources.yaml
      labels.yaml
    raw/
      rpc/
      explorers/
      governance/
      social/
      github/
      docs/
    normalized/
      events/
      traces/
      configs/
      balances/
      prices/
      labels/
    artifacts/
      packet/
      routes/
      flows/
      lending/
      topology/
      narrative/
    reports/
      daily/
      final/
    code/
      collectors/
      decoders/
      analyzers/
      scoring/
      tests/
    logs/
```

### F.3 Shared data contracts

The agent system should write normalized artifacts in machine-friendly formats. A simple but sufficient contract set is below.

#### 1. `claim_registry.jsonl`

```json
{
  "claim_id": "C-001",
  "claim_text": "The exploit tx delivered 116500 rsETH to the attacker via EndpointV2.lzReceive.",
  "confidence": "confirmed",
  "evidence_ids": ["E-eth-tx-001", "E-log-002"],
  "owner_agent": "PacketAgent",
  "alternatives": [],
  "open_dependencies": [],
  "last_checked_at": "2026-04-20T12:00:00Z"
}
```

#### 2. `route_config.parquet`

Recommended fields:

```text
asset_symbol
asset_contract
chain_src
chain_dst
direction
local_oapp
remote_peer
endpoint
send_library
receive_library
required_dvn_count
optional_dvn_count
required_dvns
optional_dvns
confirmations
executor
rate_limit_present
pause_present
owner
delegate
last_config_change_block
data_source
```

#### 3. `lz_packet.parquet`

```text
guid
src_eid
dst_chain
sender
receiver
nonce
payload_hash
payload_to
payload_amount_raw
payload_amount_dec
tx_hash
block_number
timestamp
message_validity_status
matching_source_event
source_tx_hash
confidence
```

#### 4. `flow_edges.parquet`

```text
edge_id
from_address
to_address
token
amount_raw
amount_dec
amount_usd
chain
tx_hash
block_number
timestamp
edge_type
cluster_from
cluster_to
notes
```

Use `edge_type` values such as:

- `lockbox_release`
- `collateral_deposit`
- `borrow`
- `swap`
- `bridge_out`
- `mixer_in`
- `cex_deposit`
- `internal_transfer`

#### 5. `reserve_exposure.parquet`

```text
protocol
chain
market
reserve_asset
user_address
collateral_asset
collateral_amount
collateral_value_usd
debt_asset
debt_amount
debt_value_usd
health_factor
liquidatable
recoverable_collateral_value_usd
projected_shortfall_usd
scenario_name
snapshot_block
```

#### 6. `dependency_map.parquet`

```text
route_id
dvn_name
dvn_address
operator_org
rpc_providers
cloud_providers
regions
signer_stack
hsm_vendor
load_balancer
waf_provider
dns_provider
message_bus
shared_with_other_dvns
notes
confidence
```

### F.4 Tooling stack

A robust stack should include:

- archive RPC endpoints for all relevant chains;
- explorer APIs for verified ABIs and contract source;
- LayerZero Scan and direct contract reads for route configs;
- a trace-capable client or service for internal call traces;
- Python with `web3`, `pandas`, `networkx`, `pyarrow`, and `sqlalchemy`;
- a local SQL engine such as DuckDB or Postgres;
- a graph layer for address clustering if the case expands;
- git-based version control for all derived artifacts.

For off-chain ingestion, maintain collectors for:

- X posts and screenshots,
- protocol governance forums,
- GitHub repos and deployment manifests,
- official docs,
- public dashboards.

### F.5 Chain scope and starting inventory

The system should not assume only Ethereum matters. Start with:

1. Ethereum mainnet
2. the chain identified by the exploit `srcEid`
3. all chains where Kelp rsETH / wrsETH / related OApps are deployed
4. all chains where Aave listed the relevant collateral or borrowed assets
5. any chains touched by the attacker after good-asset extraction

The initial contract inventory should include, at minimum:

- LayerZero `EndpointV2` on all relevant chains
- Kelp Ethereum `RSETH_OFTAdapter`
- canonical rsETH token
- Kelp peer OApps / OFTs on non-Ethereum chains
- Aave Pool / Configurator / aToken / debt token contracts on affected deployments
- swap venues used by the attacker
- any secondary bridges used after borrowing

### F.6 Execution DAG

The workflow below is the recommended task order.

```text
Intake
  -> FactLocker
  -> TimelineAgent
  -> PacketAgent
      -> SourceValidationAgent
      -> ConfigAgent
      -> CodeCheckAgent
  -> FlowAgent
      -> ClusterAgent
      -> LenderImpactAgent
  -> EcosystemCensusAgent
      -> DependencyInferenceAgent
  -> ContrarianAgent
  -> NarrativeAgent
  -> FinalReviewAgent
```

### F.7 Agent specifications

#### F.7.1 `IntakeAgent`

**Mission:** create the first clean case bundle.

**Inputs**
- exploit tx hash
- known contract addresses
- official statements
- current hypotheses

**Actions**
- create case directory
- pin metadata
- normalize chain names and addresses
- seed the claim registry with only known confirmed facts

**Outputs**
- `case_manifest.yaml`
- `timeline_seed.csv`
- `claim_registry.jsonl` with only confirmed starting facts

**Hard rule**
Do not insert any route-level or attacker-attribution claims here.

---

#### F.7.2 `TimelineAgent`

**Mission:** build the event chronology.

**Actions**
- capture exploit blocks and timestamps
- capture pause / freeze / governance action timestamps
- capture major attacker transfer timestamps
- capture post-incident config changes

**Outputs**
- `timeline.csv`
- `timeline.md`

**Why it matters**
This case mixes exploit mechanics, market stress, and governance response. Timing changes interpretation.

---

#### F.7.3 `PacketAgent`

**Mission:** reconstruct the delivered LayerZero packet on the destination chain.

**Inputs**
- exploit tx hash
- endpoint ABI
- relevant OApp / OFT ABIs

**Actions**
1. fetch tx, receipt, logs, and internal traces
2. decode `lzReceive(...)`
3. extract:
   - origin tuple
   - receiver
   - GUID
   - payload bytes
4. decode payload into:
   - destination recipient
   - token amount
   - ancillary flags or compose data if present
5. write a structured packet artifact
6. enumerate all emitted events in exploit tx and adjacent internal calls

**Outputs**
- `exploit_tx_decoded.json`
- `packet/lz_packet.parquet`
- `packet/exploit_trace.json`
- `packet/event_table.parquet`

**Quality gates**
- decoded receiver must equal the adapter address
- decoded amount must reconcile with transfer logs
- trace-derived token movement must match log-derived token movement

**Escalate if**
- ABI mismatch
- payload decode ambiguous
- trace and logs disagree

---

#### F.7.4 `SourceValidationAgent`

**Mission:** determine whether the destination packet had a legitimate economic source event.

**Inputs**
- `lz_packet.parquet`
- source chain endpoint logs
- Kelp source-chain OFT/OApp logs

**Actions**
1. map `srcEid` to chain
2. search source chain for matching GUID, sender, nonce, payload hash
3. inspect adjacent nonces
4. inspect source-side burn / debit / lock events
5. classify packet status:
   - `valid_source_event_present`
   - `source_event_missing`
   - `source_event_present_but_economically_invalid`
   - `insufficient_evidence`

**Outputs**
- `packet/source_event_search.parquet`
- `packet/nonce_window.parquet`
- `packet/packet_proof.md`

**Why it matters**
This is the highest-value artifact in the whole case.

---

#### F.7.5 `ConfigAgent`

**Mission:** prove the exact Kelp route security topology.

**Inputs**
- Kelp contract inventory
- endpoint / ULN config reads
- deployment manifests
- config-change events

**Actions**
For each Kelp route and direction:
- read send and receive libraries
- read ULN config / DVN config
- read required and optional DVNs
- read thresholds and confirmations
- read peer mappings
- read executor configuration
- detect rate limits, pause switches, and circuit breakers
- detect ownership, delegate, and recent config changes

**Outputs**
- `routes/kelp_route_matrix.parquet`
- `routes/config_change_timeline.csv`
- `routes/red_flags.md`

**Classification rules**
- `red`: `1/1` or effective `1/1`
- `orange`: nominal multi-DVN with concentrated dependencies
- `yellow`: decent topology but weak controls
- `green`: multi-DVN plus independent controls and sane circuit breakers

**Escalate if**
- route configs differ by direction
- defaults are used unexpectedly
- peer mapping changed near exploit time
- receive-side library is weaker than expected

---

#### F.7.6 `CodeCheckAgent`

**Mission:** inspect on-chain code, verified source, and deployment provenance.

**Inputs**
- verified source code
- repo deployment manifests
- bytecode from chain
- upgrade / ownership events

**Actions**
1. verify deployed bytecode matches verified source or known repo commits
2. diff Kelp contracts against prior deployments
3. enumerate sensitive functions:
   - `setPeer`
   - `setDelegate`
   - `setConfig`
   - `setSendLibrary`
   - `setReceiveLibrary`
   - `setEnforcedOptions`
   - pause / unpause
   - rescue / emergency functions
4. inspect ownership and admin graphs
5. search for pre-exploit config changes or suspicious delegate updates
6. inspect if adapter invariants could have failed even with a valid-looking packet

**Outputs**
- `code/deployment_provenance.md`
- `code/admin_graph.json`
- `code/sensitive_function_inventory.csv`
- `code/pre_exploit_change_report.md`

**Important**
This agent is not trying to prove a core smart-contract bug unless evidence appears. It is checking whether config or admin changes changed the security boundary.

---

#### F.7.7 `FlowAgent`

**Mission:** reconstruct attacker money movement end to end.

**Inputs**
- exploit recipient address
- exploit trace
- protocol-specific borrow and swap events

**Actions**
1. label the initial exploit recipient
2. follow rsETH transfers out of the exploit tx
3. detect collateral deposits into Aave and any other lending venues
4. detect borrows of good assets
5. detect swaps, unwraps, bridges, and mixer deposits
6. expand to second-hop addresses if directly funded by attacker cluster
7. compute realized outflows by token and chain

**Outputs**
- `flows/flow_edges.parquet`
- `flows/attacker_cluster.json`
- `flows/borrow_chain.md`
- `flows/profit_estimate.parquet`

**Cluster rules**
An address joins the cluster only if one of the following is true:
- direct funding from known cluster with no unrelated history
- same transaction batch / coordinated execution pattern
- protocol action tied to the same collateral position
- shared bridge or mixer deposit pattern with temporal linkage

Do not cluster on weak heuristics alone.

---

#### F.7.8 `LenderImpactAgent`

**Mission:** convert attacker actions into lender and user exposure.

**Inputs**
- attacker borrow ledger
- Aave market configs
- reserve states and user positions
- price snapshots

**Actions**
1. reconstruct the attacker's collateral and debt positions by block
2. compute collateral value, debt value, and health factor over time
3. identify liquidation windows and where liquidation failed or was impossible
4. split exposure by:
   - chain
   - reserve
   - collateral type
   - debt asset
5. scenario-test:
   - native mainnet rsETH whole
   - bridged rsETH haircut
   - partial recapitalization
   - full recapitalization

**Outputs**
- `lending/reserve_exposure.parquet`
- `lending/scenario_matrix.parquet`
- `lending/current_vs_final_loss.md`

**Core formula**
A simple first-pass shortfall estimate is:

```text
projected_shortfall_usd = max(0, debt_value_usd - recoverable_collateral_value_usd)
```

where `recoverable_collateral_value_usd` must be scenario-specific.

---

#### F.7.9 `EcosystemCensusAgent`

**Mission:** build the LayerZero route exposure map beyond Kelp.

**Scope**
- major OFT issuers
- major omnichain assets used in lending or leverage
- routes mentioned in public pause or response threads

**Actions**
1. enumerate live routes and directions
2. read DVN counts and memberships
3. identify `1/1` routes
4. identify high-TVL routes
5. identify routes feeding lending, vault, or stablecoin systems
6. write a triage ranking

**Outputs**
- `topology/route_inventory.parquet`
- `topology/one_of_one_routes.parquet`
- `topology/high_tvl_review_queue.parquet`

**Risk score**
Treat this as triage, not final truth:

```python
def route_risk_score(required_dvns, optional_dvns, effective_domains, tvl_usd,
                     lending_integration, rate_limit, pause_switch, recent_changes):
    score = 0
    if required_dvns == 1 and optional_dvns == 0:
        score += 40
    if effective_domains <= 1:
        score += 30
    elif effective_domains == 2:
        score += 15
    if tvl_usd >= 100_000_000:
        score += 15
    if lending_integration:
        score += 10
    if not rate_limit:
        score += 5
    if not pause_switch:
        score += 5
    if recent_changes:
        score += 5
    return score
```

---

#### F.7.10 `DependencyInferenceAgent`

**Mission:** estimate effective security after collapsing shared dependencies.

**Inputs**
- `route_config.parquet`
- operator research
- infra disclosures
- code and config evidence
- public statements

**Actions**
For each route, build a dependency graph across:
- operator organization
- RPC providers
- cloud / region
- signer / HSM
- WAF / DDoS
- load balancer / DNS
- client software
- message broker or orchestration layer

Then estimate:
- `nominal_threshold`
- `effective_domains`
- `minimum_attack_cut`

**Outputs**
- `topology/dependency_map.parquet`
- `topology/effective_thresholds.parquet`
- `topology/common_mode_clusters.md`

**Heuristic**
If two required DVNs depend on the same critical control plane, count them as correlated unless evidence shows safe fail-closed independence.

---

#### F.7.11 `ContrarianAgent`

**Mission:** try to break the current dominant narrative.

**Actions**
- search for legitimate source events that could explain the packet
- test whether attacker profit could be overstated or understated
- test whether route misconfiguration claims are overgeneralized
- test whether Aave losses are being double-counted
- test whether responsibility is being assigned from non-causal factors

**Outputs**
- `narrative/contrarian_review.md`
- `claim_registry` updates marking weakened claims

**Why it matters**
Incident analysis fails when the first plausible story hardens too early.

---

#### F.7.12 `NarrativeAgent`

**Mission:** produce the human-readable report.

**Rule**
Every paragraph should be expressible as:
`claim -> evidence -> confidence -> unresolved assumptions`

**Outputs**
- daily memo
- executive summary
- technical appendix
- stakeholder-impact table

---

#### F.7.13 `FinalReviewAgent`

**Mission:** approve only what can survive operational use by researchers, PMs, risk teams, and lawyers.

**Checklist**
- all major numbers reconcile to artifacts
- chain and route identifiers are explicit
- packet proof exists
- exploit origin and downstream sink are separated
- native vs bridged exposure is separated
- speculative claims are labeled
- open questions are listed
- no protocol-wide safety or danger claim is made from a single route sample

### F.8 Concrete implementation steps and code-oriented tasks

This section is intentionally practical.

#### F.8.1 Exploit transaction reconstruction

Minimum tasks:

1. pull tx, receipt, logs, and call trace
2. decode `EndpointV2.lzReceive(...)`
3. decode emitted `PacketDelivered`, `OFTReceived`, and token `Transfer`
4. reconcile:
   - packet amount
   - adapter balance delta
   - attacker balance delta

Pseudo-Python:

```python
from web3 import Web3

w3 = Web3(Web3.HTTPProvider(ETH_RPC))
endpoint = w3.eth.contract(address=ENDPOINT, abi=endpoint_abi)
tx = w3.eth.get_transaction(EXPLOIT_TX)
fn, args = endpoint.decode_function_input(tx["input"])

origin = args["_origin"]
receiver = args["_receiver"]
guid = args["_guid"]
message = args["_message"]

receipt = w3.eth.get_transaction_receipt(EXPLOIT_TX)
# decode logs with endpoint, adapter, and token ABIs
```

Minimum assertions:

- `receiver == KELP_ADAPTER`
- decoded payload amount equals transfer amount
- adapter token balance fell by the same amount

#### F.8.2 Source-chain packet search

Minimum tasks:

1. map `srcEid` to chain
2. search endpoint logs for same sender and nonce
3. search for same GUID or payload hash
4. search Kelp source OApp for burn / debit event
5. generate a nonce neighborhood table

Pseudo-logic:

```python
if no_matching_source_event:
    packet_status = "source_event_missing"
elif matching_event_exists_but_no_economic_debit:
    packet_status = "economically_invalid"
else:
    packet_status = "source_event_present"
```

#### F.8.3 Route config extraction

For each Kelp OApp / OFT and each peer EID:

1. read peer mappings
2. read send / receive library
3. read ULN config / DVN set
4. detect if config is explicit or inherited from default
5. store directionally

The key implementation rule is:

> never store a route config without a direction tag

Use:
- `chain_src`
- `chain_dst`
- `direction = send` or `receive`

#### F.8.4 Sensitive config-change scan

Search the 30-day window before exploit for:
- ownership changes
- delegate changes
- peer changes
- library changes
- DVN / ULN config changes
- rate-limit changes
- pause / unpause activity

Write a compact incident-focused table:

```text
timestamp | chain | contract | event/function | old_value | new_value | tx_hash | risk_note
```

#### F.8.5 Money-flow reconstruction

Execution order:

1. exploit recipient
2. first-hop rsETH destinations
3. collateral deposits
4. borrow events
5. swap events
6. bridge out / mixer / CEX hops
7. second-hop cluster expansion only where directly justified

Use a graph model:

```text
node = address or protocol position
edge = token movement or protocol state transition
```

Recommended edge labels:
- `received_exploit_collateral`
- `deposited_to_aave`
- `borrowed_weth`
- `swapped_for_eth`
- `bridged_to_chain_x`
- `deposited_to_mixer`
- `sent_to_cex`

#### F.8.6 Lender exposure computation

For each affected position snapshot:

1. fetch collateral balances
2. fetch debt balances
3. fetch reserve config at the same block
4. price assets at same block or same minute bucket
5. compute:
   - collateral value
   - debt value
   - liquidation threshold
   - health factor
   - counterfactual health factor under haircut scenarios

Do not use one global haircut. Use scenario buckets:
- `native_mainnet_full`
- `bridge_claim_full`
- `bridge_claim_50pct`
- `bridge_claim_zero`
- `partial_recap`

#### F.8.7 Effective-threshold modeling

This is the new technical centerpiece.

For each route:
1. list required DVNs
2. list optional DVNs and threshold
3. build dependency graph for each required DVN
4. collapse shared providers and control planes
5. estimate `effective_domains`

A simple first-pass heuristic:

```text
effective_domains = nominal_required_dvns
minus shared operator overlap
minus shared RPC/control-plane overlap
minus shared signer/orchestration overlap
floor at 1
```

This is a heuristic, not a cryptographic proof. The output should be labeled accordingly.

#### F.8.8 Ecosystem blast-radius scan

Create three ranked queues:

1. **Urgent technical review**
   - live `1/1` routes
   - large TVL
   - active lending integrations

2. **Urgent governance review**
   - bridged assets used as collateral
   - no public route matrix
   - no clear native-vs-bridged solvency policy

3. **Urgent communications review**
   - protocols publicly saying "2 DVNs" or "3 DVNs" without dependency disclosure
   - protocols with user-facing messaging that conflates native and bridged safety

### F.9 Internal code-check workflow

The user explicitly asked for internal code checks. The right workflow is:

#### Step 1 — provenance
- verify deployed bytecode
- map contract to source repo / commit / compiler
- map proxies and implementations
- verify ownership tree

#### Step 2 — threat-surface inventory
List every function that can change:
- route peers
- send / receive library
- DVN / ULN config
- enforced options
- rate limits
- pause states
- admin roles

#### Step 3 — pre-exploit diff
Compare:
- deployment-time config
- config one week before exploit
- config immediately before exploit
- post-exploit emergency config

#### Step 4 — invariant testing
For each adapter and route, test whether:
- unlocks require a valid packet path
- replay protection holds
- peer checks are strict
- default config fallback can weaken security silently
- emergency pause would have blocked the path

#### Step 5 — runtime telemetry review
Where available, ingest:
- service logs
- failover logs
- RPC health logs
- DDoS mitigation actions
- node disagreement metrics

### F.10 Orchestration, cadence, and stopping criteria

#### Daily cadence
- every 15 minutes: address-flow and new-tx monitor
- hourly: route/config change monitor
- every 6 hours: lender exposure refresh
- daily: ecosystem route census refresh
- ad hoc: governance / X / official note ingestion

#### Stopping criteria for the first full report
The first strong report can ship only when:
- packet proof is complete
- exploit tx decode reconciles
- attacker flow graph covers at least first-hop to good-asset extraction
- Kelp route matrix is complete for all known deployed peers
- Aave reserve exposure is scenario-labeled
- open questions are explicit

#### Escalation triggers
Trigger an urgent rerun if:
- attacker funds reach a known exchange cluster
- a new Kelp or LayerZero config change lands
- a second protocol reports related issues
- new route scans reveal additional live `1/1` routes
- a major lender changes risk parameters

### F.11 Quality assurance and reproducibility

Minimum QA requirements:

1. every table is reproducible from code plus raw data
2. every number in narrative maps to an artifact
3. all timestamps are UTC
4. all addresses are checksummed in narrative, lowercase in storage
5. token decimals are normalized once and unit-tested
6. chain IDs / endpoint IDs are stored separately and never conflated
7. scenario outputs are versioned
8. any manual labeling is tagged as manual

Recommended tests:

```text
test_decode_exploit_tx
test_packet_amount_matches_transfer
test_route_rows_have_direction
test_no_duplicate_nonce_rows
test_flow_edges_balance_first_hops
test_health_factor_recompute_matches_protocol_formula_within_tolerance
```

### F.12 Final deliverables the system should produce

The system should produce three output levels.

#### Level 1 — machine outputs
- normalized parquet / json artifacts
- graph files
- route matrices
- claim registry

#### Level 2 — analyst outputs
- packet proof memo
- route-risk memo
- money-flow memo
- lender-impact memo
- ecosystem census memo

#### Level 3 — executive outputs
- one-page incident summary
- stakeholder impact table
- responsibility map
- remediation decision tree
- linked-protocol watchlist

### F.13 What the final narrative should sound like

The final narrative should answer these questions in order:

1. What exactly happened on chain?
2. What allowed it to happen?
3. Where did value move?
4. Who is exposed now?
5. Which conclusions are confirmed?
6. Which conclusions are still contingent?
7. What should protocols, users, and investigators do next?

Use this narrative template:

```text
Event:
Mechanism:
Exploit origin:
Downstream impact:
Confirmed losses:
Potential additional losses:
Primary responsible control surface:
Shared contributing control surfaces:
Open questions:
Next required proofs:
```

### F.14 Specific outputs needed to answer the user's main questions

To directly answer the questions that motivated this report, the agent system should force the following outputs.

#### "What's the implied impact?"
- `scenario_matrix.parquet`
- `stakeholder_impact_table.md`

#### "Who lost money?"
- `loss_waterfall.md`
- split by native, bridged, lender, LP, treasury, and downstream user class

#### "Where did the money go?"
- `attacker_cluster.json`
- `profit_estimate.parquet`
- `flow_graph.svg` or equivalent graph export

#### "Who should take responsibility?"
- `control_surface_map.md`
- separate exploit-origin, ops-failure, risk-management, and remediation responsibility

#### "Could there be further crash or linked-protocol impact?"
- `high_tvl_review_queue.parquet`
- `live_one_of_one_routes.parquet`
- `effective_thresholds.parquet`
- `watchlist.md`

### F.15 Recommended first 24-hour execution plan

If the system were starting fresh today, I would run:

**Hour 0-2**
- IntakeAgent
- TimelineAgent
- PacketAgent

**Hour 2-6**
- SourceValidationAgent
- ConfigAgent
- CodeCheckAgent

**Hour 6-10**
- FlowAgent
- initial ClusterAgent pass
- first lender snapshot

**Hour 10-16**
- LenderImpactAgent scenario run
- EcosystemCensusAgent
- first dependency-inference pass

**Hour 16-20**
- ContrarianAgent
- reconcile conflicts
- downgrade unsupported claims

**Hour 20-24**
- NarrativeAgent
- FinalReviewAgent
- publish v1 investigator memo + watchlist

### F.16 Recommended first-week execution plan

**Day 1**
- exploit proof, route proof, first flow proof

**Day 2**
- reserve exposure and first loss waterfall

**Day 3**
- ecosystem route census and first blast-radius view

**Day 4**
- dependency map and effective-threshold scoring

**Day 5**
- remediation scenario memo

**Day 6**
- contrarian review and claim cleanup

**Day 7**
- board-level final memo, with explicit open questions that still require non-public operational data

### F.17 The single most important implementation rule

If the agent system remembers only one thing, it should remember this:

> **Do not treat LayerZero route security as a token-level attribute. Treat it as a directional route-level property whose real strength depends on independent failure domains, not just nominal DVN count.**

That rule is the bridge between the exploit mechanism, the blast-radius analysis, and the risk conclusions.

---

## Appendix G — Short control checklist for future reruns

Use this as the rerun checklist after any new public update.

1. Re-read official notes from Kelp, LayerZero, and Aave.
2. Recompute packet proof only if new chain evidence appears.
3. Re-scan Kelp configs for changed routes, peers, or libraries.
4. Re-scan ecosystem routes for new `1/1` or changed thresholds.
5. Recompute attacker flow only for new hops.
6. Recompute lender exposure only after price, config, or recap assumptions change.
7. Re-run ContrarianAgent before publishing any materially stronger claim.
8. Update the claim registry before updating the narrative.
