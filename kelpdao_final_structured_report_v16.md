# KelpDAO rsETH / LayerZero / Aave Incident

## Part I — the simple story

### What to know

- This was **not an Aave code exploit**. The first confirmed break happened at Kelp’s Ethereum bridge vault, which released about **116,500 rsETH** and dropped from about **116,724 rsETH** to about **224 rsETH** in one shot.
- The attacker then used **Aave like a pawn shop**. Roughly **53,400 rsETH** was posted as collateral, about **52,834 WETH** was borrowed out, nearly **39,743 rsETH** was pushed onward across chains, and the trail later converged into much larger ETH stash wallets.
- The money does **not** look fully gone. Our latest trace still sees about **106,466 ETH** parked, about **89,567 rsETH** still sitting on Aave as collateral, and about **82,655 WETH** of debt still open. We still do **not** see a large, clean off-ramp into a labeled exchange or a common mixer.
- One of our most important findings is that the paperwork still does not line up. The digital receipt that should explain the Ethereum withdrawal appears about **12 and a half hours later**, moves only **0.001 rsETH**, and points to a **different address**. In plain English: **the receipt does not match the withdrawal**.
- Aave’s own public report now lays out two very different endgames. If losses are spread across all rsETH, bad debt comes out around **$123.7 million**. If the damage is pushed mostly onto bridged L2 rsETH, the hole jumps to about **$230.1 million**. Aave also says it had to freeze **11** markets that listed rsETH or wrsETH.
- LayerZero says Kelp ran a one-verifier route. That is true. But LayerZero’s own incident note also says the attackers poisoned **RPC infrastructure used by the LayerZero Labs DVN** and forced failover toward malicious nodes. So this was **not only** “the customer picked the wrong setting.”
- The market treated this as infrastructure risk, not a one-off app mistake. Aave’s TVL fell from about **$26.4 billion** to **nearly $20 billion** in the first wave, broader DeFi TVL dropped by **more than $13 billion** in two days, and **more than 15 protocols** paused LayerZero OFT routes while they checked their own exposure.
- The bigger lesson is uncomfortable: **2/2** or **3/3** on paper may still be weak in practice if the verifiers depend on the same hidden plumbing underneath. The real question is not the dashboard count. It is how many **truly independent failure points** there are.

The easiest mistake is to call this an Aave hack. Aave was where the damage became visible. It was **not** where the break began.

### It started at the bridge, not at Aave

The first door that opened was Kelp’s Ethereum bridge vault.

That vault was holding the real rsETH meant to back cross-chain copies. On April 18, it released about **116,500 rsETH** to the attacker, and its balance collapsed from about **116,724 rsETH** to about **224 rsETH** in the same transaction. That is the hard anchor in this story: real Ethereum-side assets left the vault.

Aave entered the picture right after that. The attacker treated Aave like a pawn shop: bring in questionable collateral, walk out with better assets. Part of the stolen rsETH was posted on Aave, good ETH was borrowed against it, and the damage was pushed from a bridge problem into a lending problem.

That is why Aave looked like the center of the fire even though it was really the **second victim** and the **cash-out venue**.

Aave’s own report also shows how close this came to getting worse. It says another inbound packet for **40,000 rsETH** was verified too, but the transfer failed because Kelp had already frozen the destination. So the first drain was not just bad luck. There was nearly a second hit.

### What our own chain work adds

The clean public version of this story would be simple: a message was sent on one chain, the bridge verified it, and the vault opened on Ethereum.

That is **not** what the paper trail looks like.

What we found is a digital receipt that shows up **half a day late**, is for almost no money, and points to the wrong person. Think of it like a warehouse losing a full truckload and later being handed a receipt for a single envelope. The withdrawal is real. The explanation attached to it still is not.

That matters because it tells readers something important. The exploit is not a rumor, and it is not just a market panic. The Ethereum release is proven. What is still being fought over is the full operational chain that made a fake or invalid message look good enough to open the vault.

### Where the money is now

At first glance, the money seemed to disappear into **seven wallets**. That was only the first handoff.

From there, the funds split into three broad tracks. One track went into Aave, where the attacker posted roughly **53,400 rsETH** and borrowed about **52,834 WETH**. Another track pushed nearly **39,743 rsETH** onward across chains. A third track ended up as large ETH balances that were later gathered into bigger stash wallets.

The key update is that this still does **not** look like a completed getaway. Our latest pass shows about **106,466 ETH** still parked, about **89,567 rsETH** still sitting on Aave as collateral, and about **82,655 WETH** of debt still open. We do not yet see the bulk of the haul landing in a labeled exchange account or disappearing into a common mixer.

So the simplest real-world picture is this: the attacker looks less like someone who already sold everything and left town, and more like someone who split the loot across several lockers, pawned part of it for cash, moved boxes to a second city, and is still waiting for the safest exit.

We did find one small **0.5 ETH** route through Mayan and Circle. On its own, that looks less like a real off-ramp and more like testing an escape lane with a very small amount first.

### Who is holding the bill

The theft started at Kelp’s bridge. The first big balance-sheet pain showed up at Aave.

That is why this has turned from a hack story into a governance fight. Aave’s own report lays out two very different outcomes. In the gentler version, losses are spread across all rsETH and bad debt comes out around **$123.7 million**. In the harsher version, the damage is pushed mostly onto bridged L2 rsETH and the hole jumps to about **$230.1 million**.

For general readers, the practical point is simple: nobody is arguing over whether money was lost. They are arguing over **who gets handed the invoice**.

The harsh scenario is so ugly because the bridge copies would effectively be treated like claim tickets backed by only about **26 cents on the dollar**. Aave says roughly **40,373 rsETH** remained in the adapter against **152,577 rsETH** of remote-chain claims. That is why the L2-only outcome blows the hole out so fast.

Aave lenders are pushing back because many of them never consciously signed up to insure Kelp’s bridge choices or LayerZero’s verifier path. And Aave says the key WETH pools were already fully borrowed, with almost no idle liquidity left, which means cleanup can be slower and uglier than people expect.

### Why LayerZero is still in the frame

LayerZero’s defense is clear: Kelp ran the route with one verifier, and one-verifier routes should not have been used in production. That point is fair as far as it goes.

But it does **not** end the argument.

LayerZero’s own incident statement says the attackers poisoned RPC infrastructure used by the LayerZero Labs DVN, compromised some nodes, and then used DDoS pressure to steer traffic toward malicious ones. In plain English, the lock company is saying the property manager bought too few locks — while also admitting the burglars tampered with part of the lock company’s own wiring.

That is why “this was only Kelp’s bad configuration” is too neat. Kelp clearly under-secured an expensive route. But the trust path users were actually relying on also failed inside LayerZero’s broader verifier system.

The mansion analogy still works:

- **Aave** owned the mansion.
- **Kelp** managed the Airbnb.
- **LayerZero** sold the lock and the alarm path.

Kelp used **one cheap lock** for a very expensive gate. But the lock company later admitted the attacker got into the data feeds behind the lock. That is not full innocence. That is shared failure.

The rest of the ecosystem reacted as if it saw the same thing. LayerZero said its Labs DVN will no longer sign or attest messages for **1/1 applications**. Ethena paused its OFT bridge. Morpho paused its Arbitrum OFT bridge. WBTC paused LayerZero cross-chain transfers. Industry reports said **more than 15 protocols** paused LayerZero OFT routes while they checked their own setups.

That does **not** prove every LayerZero route was exploitable in the same way. It **does** show that the market did not buy the comforting version of the story.

### Why the market panicked so fast

Users did not wait for a final post-mortem.

Aave’s TVL fell from about **$26.4 billion** to **nearly $20 billion** in the first wave after the exploit. Follow-on reporting said DeFi as a whole lost **more than $13 billion** of TVL in two days. That is not just a bad headline. That is users voting with their feet.

The message from the market was simple: this was not being priced as one weird token problem. It was being priced as a confidence shock that could spill into lenders, collateral markets, and any protocol leaning on the same sort of route-level trust.

### What we think happens next

Our base case is not one neat fix. It is a long, messy negotiation.

Kelp still has not put a final public loss-allocation plan on the table. Aave has now published the bad-debt math, but it cannot decide the bridge economics by itself. LayerZero is trying to ring-fence the problem to Kelp’s **1/1** setup, yet the wider ecosystem has already behaved as if the risk question is bigger than that.

And this is where our broader concern starts.

The next problem may not be another **1/1** route. It may be the discovery that some **2/2** or **3/3** routes are not as independent as they look. If several verifiers rely on the same hidden plumbing — the same RPC sources, the same failover logic, the same hosting assumptions, or the same operational stack — then three names on a dashboard can still behave like one real point of failure.

The simple version is this: **three locks do not make a door safer if all three are wired to the same breaker box**.

That does not prove every multi-verifier LayerZero route can be exploited the same way. But it does explain why protocols hit pause so quickly, and why we think DeFi is heading toward tighter collateral caps, harsher scrutiny on omnichain assets, and a deeper market discount on bridge-dependent collateral even after this specific case is resolved.

The hack happened in a burst. The real fallout — who pays, which routes remain trusted, and whether more collateral gets repriced across DeFi — will likely arrive in slow motion.

# Part II — forensic summary in governance-report format

This section keeps the hard evidence, but trims the lab-notebook sprawl. It is organized like an incident memo: background, mechanism, tracked funds, Aave exposure, LayerZero route review, open questions, and the minimum method note needed for follow-up work.

## 1. Background

This was not an Aave smart-contract exploit. The initial break happened on the KelpDAO rsETH bridge path that used LayerZero V2 between Unichain and Ethereum. The Ethereum-side lockbox then released canonical rsETH, and the attacker used Aave to convert that compromised collateral into better assets.

### 1.1 Key contracts and addresses

| Role | Chain | Address | Why it matters |
| --- | --- | --- | --- |
| LayerZero Endpoint V2 | Ethereum | `0x1a44076050125825900e736c501f859c50fE728c` | Received the exploit message and delivered it to the Kelp adapter. |
| Kelp rsETH OFTAdapter / lockbox | Ethereum | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` | Held canonical rsETH and released about 116,500 rsETH during the exploit. |
| Kelp Unichain peer / OApp | Unichain | `0xc3eACf0612346366Db554C991D7858716db09f58` | The route peer referenced by the exploit packet. |
| Kelp Arbitrum peer / OApp | Arbitrum | `0x4186bfc76e2e237523cbc30fd220fe055156b41f` | Relevant for the follow-on rsETH bridge-outs into Arbitrum. |
| Initial attacker recipient | Ethereum | `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b` | First wallet that received the released rsETH from the Ethereum adapter. |
| Main consolidation wallet | Ethereum + Arbitrum | `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` | Largest visible parked-ETH wallet on both chains in our latest pass. |

### 1.2 Confirmed hard facts

| Item | What is confirmed |
| --- | --- |
| Ethereum release | Ethereum tx `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222` called `lzReceive` and released about **116,500 rsETH** from `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` to `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b`. |
| Lockbox drain | The adapter balance dropped from about **116,723.521 rsETH** to about **223.521 rsETH** in the same execution. |
| Route shape | The relevant Kelp directions resolve to **1 required DVN, 0 optional DVNs, 42 confirmations**. |
| First monetization step | The attacker split funds across seven wallets, posted rsETH to Aave, and borrowed WETH against it within minutes. |
| Current state | Our latest pass still sees about **106,466.436 ETH** parked, **89,567.224 rsETH** posted on Aave, and **82,654.859 WETH** still open as Aave debt. |
| Cash-out status | We do **not** currently see a direct labeled CEX, Tornado Cash, or Railgun off-ramp for the bulk of the funds. |

## 2. Mechanism: how the bridge invariant broke

### 2.1 The normal model

Kelp’s Ethereum-side OFTAdapter is supposed to work like a lockbox. Tokens are locked on Ethereum when they move out to remote chains, and then unlocked on Ethereum only when a valid remote-chain message proves that the remote representation was burned or debited. The simple invariant is:

> canonical rsETH locked in the Ethereum adapter should be enough to back the remote-chain rsETH claims.

### 2.2 What broke in this case

| Step | What should happen | What happened here |
| --- | --- | --- |
| 1. Source-side debit | Remote-chain rsETH should be burned or economically debited first. | Aave’s public report says the exploit packet was accepted without a corresponding source-side burn at exploit time, and our own scan later found only a tiny, economically invalid message with the same identity. |
| 2. Verification | Independent verifiers should make it hard for one bad verification path to pass a forged message. | The relevant Kelp routes were configured as **1 required DVN, 0 optional DVNs**. |
| 3. Destination accept | The LayerZero endpoint should only accept a valid inbound packet. | Ethereum accepted the packet and delivered it to the Kelp adapter. |
| 4. Unlock | The adapter should unlock only against valid remote debit. | The adapter released about **116,500 rsETH** to the attacker. |
| 5. Post-event backing | Enough canonical rsETH should remain to back remote claims. | Aave’s report says only about **40,373 rsETH** remained against about **152,577 rsETH** of remote claims after Kelp recovered the frozen second packet path. |

Aave’s public report adds one important detail: another inbound packet for **40,000 rsETH** was also verified, but that second release reverted because Kelp had already frozen the relevant recipient path and then initiated fund recovery. That left the adapter with about **40,373 rsETH** as the only confirmed remaining backing for remote-chain rsETH at the time of Aave’s report.

### 2.3 Our main extra finding: the later “receipt” does not explain the withdrawal

The most important addition from our own on-chain work is not the destination release — that part is already clear. It is the mismatch on the supposed source-side paperwork.

| Comparison point | Ethereum exploit receive | Later Unichain packet we found |
| --- | --- | --- |
| Time | `2026-04-18 17:35:35 UTC` | `2026-04-19 06:13:45 UTC` |
| Delay | — | about **12 hours 38 minutes 10 seconds later** |
| Message identity | exploit packet accepted on Ethereum | same message identity (`GUID`) and same nonce |
| Nominal source peer | `0xc3eACf0612346366Db554C991D7858716db09f58` | same sender peer |
| Ethereum receiver | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` | same destination receiver field |
| Economic amount | about **116,500 rsETH** | **0.001 rsETH** |
| Recipient | `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b` | `0xf5445C0E1b54ce6F6Be135CcBeF3fB0D77C6241B` |
| Interpretation | real Ethereum unlock | same message identity, but economically and semantically inconsistent |

This is why our conclusion remains narrow but strong:

- the Ethereum unlock is fully proved;
- the later Unichain packet does exist;
- that later packet does **not** economically explain the Ethereum unlock.

So the technical gap is no longer “did any source-side artifact exist?” The gap is “why did Ethereum accept a message whose later visible source-side trace does not match the actual value release?”

## 3. Attacker activity and current money status

### 3.1 Value path in one line

`Ethereum adapter 0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3`  
→ `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b`  
→ seven first-hop wallets  
→ `{ Aave on Ethereum, bridge-out to Arbitrum, ETH consolidation wallets, one small Mayan/Circle test leg }`

### 3.2 First-hop wallets and current visible status

| Wallet | Ethereum rsETH collateral | Ethereum WETH debt | Arbitrum rsETH collateral | Arbitrum WETH debt | Current visible note |
| --- | --- | --- | --- | --- | --- |
| `0x1f4c1c2e610f089d6914c4448e6f21cb0db3adef` | 53,000.000 | 52,463.959 | 0 | 0 | Sent about 52,440.676 ETH to the main Ethereum consolidation wallet. |
| `0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49` | 400.000 | 394.092 | 1,024.429 | 28.690 | Split value across Ethereum and Arbitrum; still has open positions on both chains. |
| `0xeba786c9517a4823a5cfd9c72e4e80bf8168129b` | 0 | 0 | 12,573.795 | 12,386.446 | One of the largest Arbitrum rsETH borrowers; sent ETH into both consolidation tracks. |
| `0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc` | 0 | 0 | 9,299.000 | 4,309.388 | Large Arbitrum rsETH collateral position remains open. |
| `0x1b748b680373a1dd70a2319261328cab2a6f644c` | 0 | 0 | 8,000.000 | 7,880.805 | Also sent one small **0.5 ETH** MetaBridge / Mayan / Circle transaction. |
| `0xbb6a6006eb71205e977eceb19fcad1c8d631c787` | 0 | 0 | 770.000 | 758.527 | Smaller Arbitrum rsETH-backed WETH position still open. |
| `0xe9e2f48bb0018276391aec240abb46e8c3cad181` | 0 | 0 | 4,500.000 | 4,432.952 | Bridged rsETH onward and later sent ETH into the Arbitrum consolidation wallet. |

### 3.3 Where the money appears to be now

| Bucket | Amount | Address / location | Interpretation |
| --- | --- | --- | --- |
| Parked ETH on Ethereum | **75,700.768 ETH** | `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` on Ethereum | Largest mainnet stash wallet in the current pass; still no outbound spend history in this pass. |
| Parked ETH on Arbitrum | **30,765.668 ETH** | `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` on Arbitrum | Largest Arbitrum stash wallet in the current pass; also still parked in this pass. |
| Open Aave collateral | **89,567.224 rsETH** | Ethereum + Arbitrum | The attacker system still has a very large live collateral footprint. |
| Open Aave WETH debt | **82,654.859 WETH** | Ethereum + Arbitrum | The attacker system still has a large live debt footprint. |
| Confirmed bridge-out from first hops | **39,742.795 rsETH** | Ethereum → Arbitrum | These bridge-outs are fully reconciled in our flow graph. |
| Direct labeled CEX / mixer signals | **0 found** | seven first-hop wallets + two consolidation wallets | Bulk cash-out is not yet visible through the common labeled exits checked in this pass. |

### 3.4 What the small Mayan / Circle leg tells us

We found one small onward path that stands out:

| Item | Finding |
| --- | --- |
| Source wallet | `0x1b748b680373a1dd70a2319261328cab2a6f644c` |
| Source chain | Arbitrum |
| Amount | **0.5 ETH** |
| Route | `MetaBridge` → Mayan infrastructure → Circle burn |
| Burned asset | **1,168.362944 USDC** |
| Destination domain | Circle domain `1` (Ethereum) |
| Mint recipient field | `0xC1062b7C5Dc8E4b1Df9F200fe360cDc0eD6e7741` |
| Current status | We have not matched that leg back into a final attacker-controlled mainnet receipt in this pass. |

The clean reading is that the bulk of the money still looks **parked or pledged**, not fully exited. The one decoded non-trivial off-ramp path looks more like a **small test** than a completed cash-out.

## 4. Aave exposure, protocol response, and public resolution scenarios

### 4.1 What Aave says the attacker still has on protocol

Aave’s April 20 incident report says the attacker had **89,567 rsETH** supplied across seven active addresses, with about **82,650 WETH** and **821 wstETH** borrowed at the time of the report. Our latest pass is directionally consistent with that picture, with live rsETH-backed positions still open across Ethereum and Arbitrum.

### 4.2 Immediate defensive actions taken by Aave

| Action | What Aave says it did | Why it matters |
| --- | --- | --- |
| Freeze rsETH and wrsETH | Froze all rsETH / wrsETH reserves across **11** Aave V3 markets and set LTV to 0. | Prevented new supply and new borrowing against the affected asset. |
| Reduce WETH rate slope on non-Core markets | Lowered WETH Slope 2 on Arbitrum, Base, Mantle, and Linea. | Reduced pressure from punitive 100% utilization borrowing conditions. |
| Freeze WETH on key markets | Froze WETH on Core, Prime, Arbitrum, Base, Mantle, and Linea. | Prevented stress from spreading to other collateral and debt markets. |
| Adjust WETH rate model on Core | Lowered the punitive end-state borrow slope on Ethereum Core as well. | Helped keep liquidation and reserve conditions workable during the freeze period. |

### 4.3 Aave’s two public bad-debt envelopes

Aave’s public report is useful because it finally lays out explicit scenario math. The two headline cases are:

| Scenario | Main assumption | Total bad debt | Main takeaway |
| --- | --- | --- | --- |
| **Scenario 1: uniform socialization** | All rsETH takes the same haircut. | **$123.7 million** | Ethereum Core WETH takes the biggest absolute hit, but L2 markets are less devastated than in the isolated-L2 case. |
| **Scenario 2: losses isolated to L2 rsETH** | Ethereum mainnet rsETH stays whole; remote-chain rsETH is repriced to adapter backing. | **$230.1 million** | The hit shifts much harder onto L2 markets, especially Mantle, Arbitrum, and Base. |

### 4.4 Selected reserves from Aave’s scenario tables

#### Scenario 1: uniform socialization of losses

| Reserve | Bad debt | Shortfall |
| --- | --- | --- |
| Ethereum WETH | **$91.8M** | **1.54%** |
| Mantle WETH | **$10.4M** | **9.54%** |
| Arbitrum WETH | **$10.3M** | **3.11%** |
| Base WETH | **$6.1M** | **3.00%** |
| Ethereum wstETH | **$3.1M** | **0.10%** |
| Total | **$123.7M** | — |

#### Scenario 2: losses isolated to L2 rsETH

| Reserve | Bad debt | Shortfall |
| --- | --- | --- |
| Arbitrum WETH | **$88.4M** | **26.67%** |
| Mantle WETH | **$77.7M** | **71.45%** |
| Base WETH | **$47.5M** | **23.28%** |
| Ink WETH | **$13.9M** | **18.00%** |
| Arbitrum wstETH | **$1.7M** | **3.03%** |
| Linea WETH | **$0.9M** | **2.68%** |
| Total | **$230.1M** | — |

### 4.5 Coverage context from Aave’s report

Aave’s report also says:

| Item | Aave public figure |
| --- | --- |
| DAO treasury assets | **$181M** |
| ETH-correlated treasury holdings | **$62M** |
| AAVE holdings | **$54M** |
| Stablecoins | **$52M** |
| 2025 revenue | **$145M** |
| 2026 year-to-date revenue | **$38M** |

Aave also said its WETH Umbrella module could offset part of an Ethereum Core shortfall under the uniform-socialization scenario, but not erase the problem by itself.

### 4.6 Our reading of the Aave scenarios

The most important point is that Aave’s scenario tables are **resolution envelopes**, not forecasts. The final bill depends on decisions outside Aave:

- whether Kelp socializes the hole across all rsETH or mainly remote rsETH;
- whether any recovery, recapitalization, or restitution arrives;
- how the remaining adapter-backed claims are treated;
- whether the parked attacker funds are recovered before they are off-ramped.

## 5. LayerZero route review and broader ecosystem risk

### 5.1 Route configuration visible on chain

| Direction | Local OApp | Remote peer | Required DVNs | Optional DVNs | Confirmations | Risk read |
| --- | --- | --- | --- | --- | --- | --- |
| Unichain → Ethereum | `0xc3eACf0612346366Db554C991D7858716db09f58` | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` | 1 | 0 | 42 | Red |
| Ethereum → Unichain | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` | `0xc3eACf0612346366Db554C991D7858716db09f58` | 1 | 0 | 42 | Red |
| Ethereum → Arbitrum | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` | `0x4186bfc76e2e237523cbc30fd220fe055156b41f` | 1 | 0 | 42 | Red |

The narrow on-chain conclusion is straightforward: the affected Kelp rsETH corridors were **single-required-verifier routes with no optional backup**.

### 5.2 What LayerZero publicly says happened

LayerZero’s public incident note says the attack targeted the **downstream RPC infrastructure used by the LayerZero Labs DVN**, that some nodes were compromised, and that DDoS pressure was used to force failover toward poisoned nodes. It also says the Kelp route was configured as **1/1**, and that the LayerZero Labs DVN will no longer sign or attest messages for applications that still use a **1/1** setup.

So the responsibility picture is not “Kelp alone” and not “LayerZero alone.” The route was weakly configured by Kelp, but LayerZero’s own note says the attack also touched infrastructure inside the LayerZero Labs verification path.

### 5.3 Why our systemic concern is bigger than 1/1

The next risk question is not only whether protocols still have **1/1** routes. It is whether some nominal **2/2** or **3/3** routes are less independent than they look.

| Question | Why it matters |
| --- | --- |
| Are the listed DVNs actually different trust domains? | Two or three names on a dashboard do not help if they depend on the same hidden systems. |
| Do they rely on shared RPC providers or the same failover logic? | Shared routing or failover can turn several verifiers into one effective failure domain. |
| Are they operated and monitored independently? | Common operations or common infrastructure can silently re-correlate “independent” validators. |
| Are route settings symmetric in both directions? | A token can look safe on one path and weak on another. Security must be checked per route and per direction. |

This is why our analytical standard is **effective threshold**, not just nominal threshold.

### 5.4 Ecosystem response to LayerZero after the incident

| Entity | Publicly visible response |
| --- | --- |
| LayerZero Labs | Said it would no longer sign or attest messages for **1/1** applications. |
| Ethena | Paused its OFT bridge. |
| Morpho | Paused its Arbitrum OFT bridge. |
| WBTC | Paused LayerZero cross-chain transfers. |
| Broader ecosystem | Compiled reporting said **more than 15 protocols** paused LayerZero OFT routes while reviewing exposure. |

That response does not prove all other routes were exploitable in the same way. It does show that the market treated this as a **systemic trust-path question**, not a one-app curiosity.

## 6. Responsibility map, unresolved issues, and next checks

### 6.1 Responsibility map

| Actor | Evidence-backed role |
| --- | --- |
| Attacker cluster | Executed the exploit, split the released rsETH, monetized part of it through Aave, bridged funds onward, and consolidated large ETH balances. |
| KelpDAO | Owned the affected rsETH application path and route configuration; still controls major recovery and loss-allocation decisions. |
| LayerZero Labs | Operated a verification path that its own note says was targeted through downstream RPC compromise and failover manipulation. |
| Aave | Did not originate the exploit, but provided the borrow surface that turned compromised rsETH into borrowed WETH and wstETH. |
| Aave lenders / bridged-rsETH holders | Likely first-line economic shock absorbers until final recovery and loss-allocation terms are known. |

### 6.2 Main unresolved questions

| Open question | Why it matters | Current status |
| --- | --- | --- |
| What do the off-chain DVN / RPC / failover logs show? | Needed to independently test LayerZero’s operational account of the exploit path. | Still open. |
| Why does the later same-identity Unichain packet not match the Ethereum unlock? | This is the biggest remaining source-side inconsistency in the public chain record. | Still open. |
| Where does the small Mayan / Circle leg land on Ethereum? | It is the only decoded non-trivial exit-style path we have so far. | Still open. |
| How will Kelp allocate the remaining bridge backing and any recovery? | This determines whether losses are spread broadly or concentrated on remote-chain rsETH. | Still open. |
| Are there other routes whose nominal `2/2` or `3/3` hides shared dependencies? | This is the main systemic-risk question for the rest of the ecosystem. | Needs route-by-route dependency review. |
| Will the parked ETH begin moving toward exchanges or mixers? | That is the main signal that the attacker is shifting from staging to final exit. | Ongoing monitoring required. |

### 6.3 Practical next steps for investigators

| Workstream | Immediate next action |
| --- | --- |
| Off-chain verification review | Request or obtain LayerZero Labs DVN and RPC failover logs for the exploit window. |
| Route census | Review other LayerZero OFT routes by **asset + chain pair + direction**, not by protocol name alone. |
| Dependency mapping | Check whether “multi-DVN” routes share hidden RPC, hosting, failover, or operational dependencies. |
| Fund tracing | Keep monitoring `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` on Ethereum and Arbitrum, plus the seven first-hop wallets. |
| Small exit-path follow-up | Match the Mayan / Circle transfer into a destination-side Ethereum settlement if possible. |
| Resolution tracking | Watch Kelp, LayerZero, and Aave governance for final loss-allocation, restitution, or recapitalization decisions. |

## Appendix A — minimal method note

| Workstream | What we did | Main output |
| --- | --- | --- |
| Packet verification | Decoded the exploit receive and reconciled it to adapter balance changes and ERC-20 transfers. | Confirmed the Ethereum unlock was real. |
| Source-side validation | Searched for a matching Unichain packet and compared time, amount, recipient, and economics. | Found a later same-identity packet that does not economically explain the unlock. |
| Route review | Extracted route peers, required / optional DVNs, and confirmations. | Confirmed the relevant routes were `1 required / 0 optional / 42 confirmations`. |
| Flow tracing | Followed the seven first-hop wallets, Ethereum and Arbitrum positions, and consolidation wallets. | Showed the funds are mostly still parked or pledged, not clearly cashed out. |
| Exposure review | Combined our on-chain tracing with Aave’s public April 20 scenario tables. | Framed the current lender exposure and the plausible bad-debt envelopes. |

## Appendix B — internal evidence files

| Evidence file | Purpose |
| --- | --- |
| `artifacts/packet/exploit_decode.json` | Full exploit receive decode and adapter reconciliation. |
| `artifacts/packet/canonical_packet.json` | Canonical packet row used for top-line exploit facts. |
| `artifacts/packet/source_validation.json` | Same-identity Unichain packet comparison. |
| `artifacts/routes/route_matrix.json` | Kelp route security matrix and direction-level route settings. |
| `artifacts/routes/config_changes.json` | Focused route and ownership/config-change scan. |
| `artifacts/flows/flow_edges.json` | Full attacker flow graph. |
| `artifacts/flows/cluster_summary.json` | Cluster totals and summary metrics. |
| `artifacts/flows/current_money_status.json` | Current parked ETH, open collateral, open debt, and exit-scan status. |
| `artifacts/flows/money_flow_decodes.json` | Detailed decode of the Mayan / Circle leg and other onward moves. |
| `artifacts/lending/scenario_exposures.json` | Baseline lender exposure snapshot from the internal flow analysis. |

## Appendix C — selected public references

- **[P1]** Aave governance initial incident thread:  
  <https://governance.aave.com/t/rseth-incident-2026-04-18/24481>

- **[P2]** Aave April 20 incident report with public bad-debt scenarios:  
  <https://governance.aave.com/t/rseth-incident-report-april-20-2026/24580>

- **[P3]** LayerZero official incident statement:  
  <https://layerzero.network/blog/kelpdao-incident-statement>

- **[P4]** LayerZero V2 integration checklist and DVN guidance:  
  <https://docs.layerzero.network/v2/tools/integration-checklist>  
  <https://docs.layerzero.network/v2/concepts/modular-security/security-stack-dvns>

- **[P5]** LayerZero OFT / OApp documentation:  
  <https://docs.layerzero.network/v2/developers/evm/oapp/overview>  
  <https://docs.layerzero.network/v2/developers/evm/oft/quickstart>

- **[P6]** KelpDAO incident acknowledgements on X:  
  <https://x.com/KelpDAO/status/2045595819035046148>  
  <https://x.com/KelpDAO/status/2046332070277091807>

- **[P7]** Ecosystem pause examples after the incident:  
  Ethena: <https://x.com/ethena/status/2045604492239159793>  
  Morpho: <https://x.com/Morpho/status/2045760409244725340>  
  WBTC: <https://medium.com/@wbtc-network/wbtc-temporarily-pauses-layerzero-cross-chain-transfers-following-rseth-incident-09b3069d8cf4>  
  Compiled pause list: <https://www.binance.com/en/square/post/314114119378897>

- **[P8]** Market-impact reporting on Aave / DeFi TVL:  
  <https://www.coindesk.com/tech/2026/04/19/aave-records-usd6-billion-tvl-drop-as-kelp-hack-exposes-structural-risk-at-defi-lender>  
  <https://www.coindesk.com/markets/2026/04/20/defi-tvl-drops-more-than-usd13-billion-in-two-days-following-kelp-dao-hack>
