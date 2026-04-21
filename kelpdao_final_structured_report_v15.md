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

# Part II — hard in-depth explanation with data and code

## 1. Forensic findings at a glance

### 1.1 Primary hard findings

1. Ethereum tx `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222` called LayerZero `EndpointV2.lzReceive` and released **116,500 canonical rsETH** from Kelp’s Ethereum adapter to the attacker root.  
   **Status:** confirmed_on_chain  
   Evidence: `E-PACKET-001`, `E-PACKET-002`

2. The adapter balance dropped from roughly **116,723.520635 rsETH** to roughly **223.520635 rsETH**, reconciling with the same released amount.  
   **Status:** confirmed_on_chain  
   Evidence: `E-PACKET-001`

3. The attacker first split the funds across **seven first-hop wallets**, but the latest flow pass shows that was only the opening fan-out. The current traced state now shows about **106,466.435911 ETH** parked in two consolidation wallets, about **89,567.224128 rsETH** still posted as Aave collateral, and about **82,654.859 WETH** still open as Aave debt across Ethereum and Arbitrum.  
   **Status:** confirmed_on_chain  
   Evidence: `E-FLOW-001`, `E-FLOW-002`, `E-FLOW-003`

4. The current-status scan found **0 direct labeled CEX / mixer signals** across the seven first-hop wallets and the two consolidation wallets. The only confirmed non-trivial exit-style route so far is a small **0.5 ETH** Arbitrum `MetaBridge` transaction that moved through **Mayan / Circle** infrastructure, but its final landing point has not yet been matched back into the attacker cluster on mainnet.  
   **Status:** confirmed_on_chain  
   Evidence: `E-FLOW-003`, `E-FLOW-004`

5. The relevant Kelp routes on Ethereum ↔ Unichain and Ethereum → Arbitrum resolve to **1 required DVN / 0 optional DVNs / 42 confirmations**, which the collector tags as **red**.  
   **Status:** confirmed_on_chain  
   Evidence: `E-ROUTE-001`

6. A later Unichain transaction with the **same GUID** exists, but it is economically and semantically inconsistent with the exploit delivery: later timestamp, different recipient, different amount, different payload hash, and mismatched economic debit.  
   **Status:** confirmed_on_chain  
   Evidence: `E-SOURCE-001`

7. LayerZero later stated publicly that the attack targeted downstream RPC infrastructure used by the LayerZero Labs DVN and argued the affected Kelp route was a **1/1 DVN** path.  
   **Status:** public_statement  
   Public references: `[P4]`

8. Aave publicly stated its contracts were not exploited, froze rsETH / wrsETH markets, later said Ethereum mainnet rsETH is fully backed, and also said WETH reserves remain frozen as a precaution.  
   **Status:** public_statement  
   Public references: `[P1]`, `[P2]`

9. Aave’s April 20 incident report modeled two public loss-allocation envelopes: about **$123.7M** of total bad debt if losses are socialized across all rsETH, and about **$230.1M** if losses are isolated to L2 rsETH. It also said no official Kelp decision on loss allocation or recovery had been publicly confirmed at the time of writing.  
   **Status:** public_statement  
   Public references: `[P8]`

### 1.2 What this means technically

The current best technical synthesis is:

- the exploit is **fully real on destination chain**;
- the destination release and first-stage monetization are already well proven;
- the relevant Kelp route was indeed **single-DVN and red**;
- the later same-GUID source artifact means the **source-side narrative is still not fully closed**;
- the updated flow state now looks more like **multi-chain staging and position management** than a completed cash-out;
- the only confirmed non-trivial exit-style leg so far is the small **0.5 ETH** Mayan / Circle path, and even that leg remains unresolved on the destination side;
- LayerZero’s later note offers an operational explanation involving compromised verifier infrastructure, but that explanation still needs off-chain logs for full independent confirmation.

**Status:** strong_inference

---

## 2. Timeline

| UTC timestamp | Event | Evidence |
| --- | --- | --- |
| 2026-04-18T17:35:35+00:00 | Ethereum EndpointV2 accepted the exploit message and released 116,500 rsETH to the attacker root. | `E-PACKET-001` |
| 2026-04-18T17:37:23+00:00 to 2026-04-18T17:41:59+00:00 | The attacker split the released rsETH across seven first-hop wallets. | `E-FLOW-001` |
| 2026-04-18T17:38:47+00:00 to 2026-04-18T17:50:23+00:00 | Two first-hop wallets supplied 53,400 rsETH to Aave V3 Ethereum. | `E-FLOW-001`, `E-LEND-001` |
| 2026-04-18T17:40:11+00:00 to 2026-04-18T17:52:47+00:00 | Those wallets borrowed 52,834.498769 WETH in five borrow events. | `E-FLOW-001` |
| 2026-04-18T17:42:23+00:00 to 2026-04-18T18:04:23+00:00 | Six bridge-out transactions moved 39,742.795185625677 rsETH out of the first-hop wallets. | `E-FLOW-001`, `E-FLOW-002` |
| 2026-04-18T17:44:47+00:00 to 2026-04-18T19:20:11+00:00 | 75,700.74742353575 ETH was consolidated into the shared post-borrow wallet on mainnet. | `E-FLOW-001`, `E-FLOW-002` |
| 2026-04-18T18:07:47+00:00 | One confirmed MetaSwap transaction exchanged 3,905.849046033 wstETH. | `E-FLOW-001` |
| 2026-04-18T18:28:06+00:00 | One tracked wallet sent 0.5 ETH through an Arbitrum MetaBridge route that resolves through Mayan / Circle infrastructure. | `E-FLOW-004` |
| 2026-04-19T06:13:45+00:00 | A same-GUID source tx appeared later on Unichain with a 0.001 rsETH payload to a different recipient. | `E-SOURCE-001` |
| 2026-04-19T22:26:06+00:00 | Nonce 309 shows the sender remained active after the same-GUID tx. | `E-SOURCE-001` |
| 2026-04-21T02:17:40+00:00 | Current-status scan found no direct labeled CEX / mixer cash-out; the main value remains parked in two consolidation wallets or tied up in open Aave positions. | `E-FLOW-003`, `E-FLOW-004` |

Public overlay:
- Aave Guardian froze rsETH / wrsETH markets beginning at **18:52 UTC** on April 18.  
  Public reference: `[P1]`
- Kelp later said it paused rsETH contracts across mainnet and several L2s.  
  Public reference: `[P3]`
- LayerZero later published its incident note blaming a DVN / RPC compromise plus Kelp’s 1/1 route shape.  
  Public reference: `[P4]`

---

## 3. Mechanism deep dive

### 3.1 Normal OFTAdapter mechanics

LayerZero’s OFT documentation explains that an **OFTAdapter** is used for an existing ERC-20 without mint authority. On send, the adapter **locks** tokens in the adapter contract. On receive, the adapter **unlocks** tokens to the receiver. This makes the Ethereum adapter a lockbox for canonical liquidity.  
Public reference: `[P6]`

So for Kelp’s Ethereum rsETH adapter, the normal trust model is:

1. source chain debits / escrows value,
2. verifiers attest to the message,
3. destination Endpoint accepts the message,
4. destination OFTAdapter releases canonical rsETH from the lockbox.

In a safe design, the destination release only happens if the route’s verification assumptions are robust.

### 3.2 Exact exploit tx decode and event reconciliation

| Field | Value |
| --- | --- |
| Ethereum tx hash | `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222` |
| Block / UTC | `24908285` / `2026-04-18T17:35:35+00:00` |
| Endpoint | `0x1a44076050125825900e736c501f859c50fE728c` |
| Origin src_eid / src_chain | `30320` / `Unichain` |
| Origin sender | `0xc3eacf0612346366db554c991d7858716db09f58` |
| Origin nonce | `308` |
| Receiver | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` |
| GUID | `0x3f4510d855cf3a805fec59daafae640d290749b7bf1e5450f91b5fb0018b3b4e` |
| Payload recipient | `0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b` |
| Payload amount raw | `116500000000` |
| Payload amount display | `116,500 rsETH` |
| Adapter balance before | `~116,723.520635 rsETH` |
| Adapter balance after | `~223.520635 rsETH` |
| Adapter balance delta | `-116,500 rsETH` |
| Transfer sum | `116,500 rsETH` |

| Log index | Emitter | Event | Details |
| --- | --- | --- | --- |
| 0 | `0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7` | `Transfer` | from=`0x85d456b2dff1fd8245387c0bfb64dfb700e98ef3`, to=`0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b`, amount=`116,500 rsETH` |
| 1 | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` | `OFTReceived` | release completed |
| 2 | `0x1a44076050125825900e736c501f859c50fE728c` | `PacketDelivered` | LayerZero delivery recorded |

**Conclusion:** one inbound message decode, one adapter release, and one matching balance delta line up in the same receipt. The exploit execution on Ethereum is fully reconciled.  
**Status:** confirmed_on_chain  
Evidence: `E-PACKET-001`, `E-PACKET-002`

### 3.3 Amount-domain nuance

The payload amount is carried in **shared decimals** (`amountSD`), while the ERC-20 transfer is emitted in token-native units (`amountLD` for 18-decimal token units). In this case:

- payload raw amount = `116500000000`
- payload display amount at 6 shared decimals = `116,500.0`
- token transfer amount = `116500000000000000000000`
- token display amount at 18 decimals = `116,500.0`

That distinction matters because it shows:
- what the packet asked the adapter to do, and
- what the adapter actually released.

Both reconcile.

### 3.4 Why the route shape mattered

The route proof is the strongest on-chain explanation for why one accepted packet caused one lockbox release.

| Direction | Local OApp | Remote peer | Required / optional DVNs | Confirmations | Executor | Risk |
| --- | --- | --- | --- | --- | --- | --- |
| Ethereum → Arbitrum | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` | `0x4186bfc76e2e237523cbc30fd220fe055156b41f` | `1 / 0` | `42` | `0x173272739bd7aa6e4e214714048a9fe699453059` | `red` |
| Ethereum → Unichain | `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` | `0xc3eacf0612346366db554c991d7858716db09f58` | `1 / 0` | `42` | `0x173272739bd7aa6e4e214714048a9fe699453059` | `red` |
| Unichain → Ethereum | `0xc3eACf0612346366Db554C991D7858716db09f58` | `0x85d456b2dff1fd8245387c0bfb64dfb700e98ef3` | `1 / 0` | `42` | `0x4208d6e27538189bb48e603d6123a94b8abe0a0b` | `red` |

The exploit corridor is **Unichain → Ethereum**. On-chain, that route is exactly the kind of configuration where a single acceptance failure can become a direct unlock of canonical tokens.

**Conclusion:** the route matrix proves that the relevant Kelp rsETH directions were single-required-DVN routes with no optional fallback.  
**Status:** confirmed_on_chain  
Evidence: `E-ROUTE-001`

### 3.5 The source-side anomaly

This is one of the most important corrections to the early narrative.

The source validation workflow found a **real later Unichain tx** with the same GUID and nonce, but it does **not** economically validate the exploit delivery.

#### Validation workflow
1. Search Unichain logs for `OFTSent` rows keyed by the exploit GUID.
2. Build a source-packet object from the matching tx by decoding `PacketSent` and `OFTSent`.
3. Compare GUID, nonce, sender, receiver, payload hash, payload recipient, payload amount, packet ordering, and economic debit.
4. Classify as one of:
   - `valid_source_event_present`
   - `source_event_missing`
   - `source_event_present_but_economically_invalid`
   - `insufficient_evidence`

#### Result

| Comparison | Result |
| --- | --- |
| GUID match | `true` |
| Nonce match | `true` |
| Sender match | `true` |
| Receiver match | `true` |
| Payload hash match | `false` |
| Payload recipient match | `false` |
| Payload amount match | `false` |
| Source precedes destination | `false` |
| Economic debit match | `false` |
| Time delta | `45490 seconds` |

| Source field | Value |
| --- | --- |
| Status | `source_event_present_but_economically_invalid` |
| Source tx hash | `0x28fa5d1cc4ebcd87e8a15336636841e93d94bb9b9f4e5f76469c07ee49d4e4ea` |
| Source block / UTC | `45830866` / `2026-04-19T06:13:45+00:00` |
| GUID | `0x3f4510d855cf3a805fec59daafae640d290749b7bf1e5450f91b5fb0018b3b4e` |
| Nonce | `308` |
| Payload recipient | `0xf5445c0e1b54ce6f6be135ccbef3fb0d77c6241b` |
| Payload amount | `0.001 rsETH` |
| Economic debit | `0.001 rsETH` |
| Ethereum exploit delta | `12h 38m 10s later` |

**Conclusion:** a same-GUID source event exists, but it is later, smaller, and semantically different from the exploit delivery.  
**Status:** confirmed_on_chain  
Evidence: `E-SOURCE-001`

### 3.6 What the mechanism section can and cannot prove

**What it proves**
- A destination-side release definitely occurred.
- The release was large, exact, and reconciled at token-balance level.
- The relevant route was a red 1/0 DVN configuration.
- The same-GUID later source artifact does not economically justify the exploit release.

**What it does not prove by itself**
- The exact operational sequence inside the verifier / RPC / executor path.
- Whether the later source tx was a replay, delayed artifact, or other operator-side anomaly.
- Which precise off-chain component first deviated from truth.

That final gap is why LayerZero’s public DVN / RPC explanation is useful, but still not a substitute for log-level independent verification.

---

## 4. Money-flow reconstruction and current-status update

### 4.1 First-hop rsETH distribution

| Wallet | rsETH | Tx hash |
| --- | ---: | --- |
| `0x1f4c1c2e610f089d6914c4448e6f21cb0db3adef` | 53,000 | `e381248517921e5a576fd915e6c7b93f7ab10f3d323ea89730b28fe91d84e70a` |
| `0xeba786c9517a4823a5cfd9c72e4e80bf8168129b` | 30,000 | `95fa2f737aa3f22c182dc86898ac63853ce3c6ddc802ced97a635eb8474d19ed` |
| `0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc` | 10,000 | `2acb453e79dd29844ecbd268ea70ba61c6e309767660e326c035f5121a8156bd` |
| `0x1b748b680373a1dd70a2319261328cab2a6f644c` | 8,000 | `e8748b75e9156de25b5b5225bf0d274bf31af8a3e7bdc7a14e847b42b00ce3b3` |
| `0xbb6a6006eb71205e977eceb19fcad1c8d631c787` | 6,000 | `c86fbb4c275eaa36b9ae3d6202c31c6a7609c428691cd4c039737ce2811e8d26` |
| `0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49` | 5,000 | `373dfc8aa9c4e4fd365a24bdf36cfb23f1770086d2568b85dcfd05467c890f23` |
| `0xe9e2f48bb0018276391aec240abb46e8c3cad181` | 4,500 | `684ccb28d1a9fd7db9c21f3bdf92691c124c17858edd45ad37e07bfd7c26cd2f` |

The seven wallets above were the first distribution layer only. They should now be treated as the opening fan-out, not as the final resting place of the funds.

### 4.2 Ethereum Aave monetization

| Wallet | Supplied rsETH | Borrow events WETH | Snapshot debt WETH | Health factor |
| --- | ---: | ---: | ---: | ---: |
| `0x1F4C1c2e610f089D6914c4448E6F21Cb0db3adeF` | 53,000 | 52,440.582665 | 52,440.604916 | 1.026969117 |
| `0x8d11AeAC74267DD5C56D371bf4AE1AFA174C2d49` | 400 | 393.916104 | 393.916104 | 1.031823612 |

### 4.3 Bridge-out reconstruction from Ethereum

| Wallet | Wallet outflow rsETH | Packet amount rsETH | Arrival tx | Ethereum tx |
| --- | ---: | ---: | --- | --- |
| `0x1b748b680373a1dd70a2319261328cab2a6f644c` | 8,000 | 8,000 | `2f813c536a4f4dae614ab136f4cc18c7efef74794561496c75c685905afa88fd` | `0xdde8945d6f5812ce2d68197e24fc1abcce84b6a37f3e65f4e8adc54d20d5b71f` |
| `0xe9e2f48bb0018276391aec240abb46e8c3cad181` | 4,500 | 4,500 | `319cb7ede5d10733d79e87d1e9fea43fc1661a7fdb3256d984da4097a019794a` | `0xb4572affd2f6c85bb5ca2839dfb6e0832568ac2750ebb312d461fd40537d8a00` |
| `0xeba786c9517a4823a5cfd9c72e4e80bf8168129b` | 12,573.795186 | 12,573.795185 | `4b2b98d5699d3bc2069b249ef240703f788cb6574f8c1a46daee1df20db85f23` | `0x7497fe1116e9200f5b356191f95e571de90e7410649a9641f71213c3abbb6cdb` |
| `0xbb6a6006eb71205e977eceb19fcad1c8d631c787` | 770 | 770 | `ad0c1829b7b4b33ca705a144f8a859d0e127f4aab11a9e4b2467fffbea70e06e` | `0x46a3d80d6027c5c03098549140cb067f39eb0e806a0aac9858a4aba45b72a045` |
| `0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc` | 9,299 | 9,299 | `12739d9340198de496ea3957830e8758a7bf50a270e2e856939aa77c286f1782` | `0x74e00914e0356491b46cba832bfddfbedf65fba6c4efb5cc8cf9c89e28b7ce85` |
| `0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49` | 4,600 | 4,600 | `e7f7178eb1821ed7a1924176a1901cdaed700d169ff33b2d4207c61c8fd7d5dd` | `0x5006bf68c52eac43da4138d834f7df9db6f6948d63e403c7005f17817b84c68e` |

### 4.4 Current money status as of 2026-04-21

The current-state pass shows that the dominant pattern after the initial split is **cross-chain staging plus open Aave positions**, not a completed cash-out.

| Bucket | Amount | What it means |
| --- | ---: | --- |
| Parked ETH on Ethereum | 75,700.768409 | Mainnet consolidation wallet `0x5d3919...` still holds the main parked balance and shows no outbound txs in this pass. |
| Parked ETH on Arbitrum | 30,765.667502 | Same-address Arbitrum consolidation wallet also holds a large parked balance with no outbound txs in this pass. |
| Open Aave collateral on Ethereum | 53,400 rsETH | Mainnet portion of the attacker’s still-open lending structure. |
| Open Aave collateral on Arbitrum | 36,167.224128 rsETH | Arbitrum portion of the still-open lending structure. |
| Open Aave debt across tracked wallets | 82,654.859 WETH | Combined debt still outstanding across the current traced cluster. |
| Direct mixer / CEX signals | 0 | No direct labeled Tornado, Railgun, Coinbase, Kraken, or Binance deposits found from the seven first-hop wallets or the two consolidation wallets in this pass. |
| Confirmed bridge-out from first hops | 39,742.795185 rsETH | Value bridged out of Ethereum first-hop wallets with arrival packets confirmed. |

### 4.5 Wallet state after the first-hop phase

| Wallet | Mainnet rsETH collateral | Mainnet WETH debt | Arbitrum rsETH collateral | Arbitrum WETH debt | Status note |
| --- | ---: | ---: | ---: | ---: | --- |
| `0x1b748b...6f644c` | 0 | 0 | 8,000 | 7,880.804586 | sent 7,877.39 ETH to Arbitrum consolidation; one 0.5 ETH MetaBridge tx |
| `0x1f4c1c...b3adef` | 53,000 | 52,463.959157 | 0 | 0 | sent 52,440.676111 ETH to mainnet consolidation |
| `0x8d11ae...4c2d49` | 400 | 394.091533 | 1,024.428943 | 28.690392 | sent 394.011405 ETH to mainnet consolidation; sent 998.897 ETH to Arbitrum consolidation |
| `0xbb6a60...31c787` | 0 | 0 | 770 | 758.527129 | sent 5,580.29 ETH to mainnet consolidation; sent 758.450236 ETH to Arbitrum consolidation |
| `0xcbb24a...1455cc` | 0 | 0 | 9,299 | 4,309.387559 | sent 554.538692 ETH to mainnet consolidation; sent 4,317.799554 ETH to Arbitrum consolidation |
| `0xe9e2f4...cad181` | 0 | 0 | 4,500 | 4,432.952414 | sent 4,431.172 ETH to Arbitrum consolidation |
| `0xeba786...68129b` | 0 | 0 | 12,573.795185 | 12,386.44623 | sent 16,731.231215 ETH to mainnet consolidation; sent 12,381.958711 ETH to Arbitrum consolidation |

This table is the clearest proof that the seven-wallet phase evolved into a **multi-chain lending-and-parking structure** rather than a one-step liquidation.

### 4.6 Decoded onward moves after the seven-wallet fan-out

1. **Ethereum bridge example**  
   Tx `0xb4572affd2f6c85bb5ca2839dfb6e0832568ac2750ebb312d461fd40537d8a00` at `2026-04-18 17:43:35 UTC` is a verified `LZMultiCall.execute(...)` bundle from `0xe9e2...`. It pulls 4,500 rsETH from the wallet with `TransferDelegate.delegateTransferFrom`, approves the Kelp OFT adapter, sends the tokens to LayerZero destination EID `30110` (Arbitrum) back to the same wallet address, and then sweeps leftovers. The LayerZero fee was `0.00003877326 ETH`.

2. **Arbitrum MetaBridge example**  
   Tx `0x8b98715f8787259d921014db8b1017c6b3eadaf1973bdd7c3e12c48976a2b7d5` at `2026-04-18 18:28:06 UTC` is a verified `MetaBridge.bridge("mayanFeeDynamic", ETH, 0.5, bytes)` call from `0x1b748...`. The bridge stack resolves on-chain to `MetaBridge -> spender -> adapter -> MayanForwarder2`.

3. **Value split inside the MetaBridge tx**  
   Internal calls show:
   - `0.004375 ETH` to `0x56Ca...` (a Gnosis Safe proxy)
   - `0.495625 ETH` into `MayanForwarder2.swapAndForwardEth`

4. **Swap-path breakdown inside the 0.5 ETH leg**

| Swap venue | WETH in | USDC out |
| --- | ---: | ---: |
| `UniswapV3Pool` | 0.024781 | 58.430898 |
| `PancakeV3Pool` | 0.309721 | 730.113473 |
| `AlgebraPool` | 0.161123 | 379.818573 |

5. **Circle burn and unresolved destination**  
   The forwarder event confirms that the Arbitrum leg converted `0.495625 ETH` into exactly `1,168.362944 USDC` before handing that USDC to `FastMCTP`. The Circle `DepositForBurn` event then shows:
   - burn amount: `1,168.362944 USDC`
   - destination domain: `1` (Ethereum)
   - mint recipient: `0xC1062b7C5Dc8E4b1Df9F200fe360cDc0eD6e7741`
   - max fee: `0.167124 USDC`

   The hook data still contains the first-hop wallet `0x1b748...`, which preserves attribution through the route. But on the destination side, we did **not** find a direct mainnet token receipt from this leg into either `0x1b748...` or the main consolidation wallet `0x5d3919...`, and we did **not** isolate an exact `1,168.362944 USDC` transfer row on the mainnet `FastMCTP` address. So the final landing point of this small exit-style leg remains open.

### 4.7 What the updated flow pattern implies

The cleanest interpretation is that the cluster still looks like an **active position-management operation**, not a completed off-ramp. Four observations support that reading:

1. **Large parked balances** — about `106,466.435911 ETH` sits in two consolidation wallets rather than being distributed to many labeled exit points.
2. **Borrow-now, sell-later behavior** — a large portion of rsETH is still posted as collateral against live WETH debt instead of being fully unwound.
3. **No large identified off-ramp** — the current pass found no direct deposits to labeled CEXs or common mixer rails from the main cluster.
4. **Small bridge probe** — the `0.5 ETH` Mayan / Circle leg is meaningful because it shows the cluster tested another route, but it is too small to count as a bulk exit.

That combination is most consistent with an attacker who is:
- fragmenting and re-staging funds across chains,
- borrowing against stolen assets to obtain liquid ETH without instantly dumping all collateral,
- parking large balances while waiting for response conditions to change,
- and probing alternative exit rails with small-value transactions before committing size.

This is still an inference about intent, not direct proof of the final laundering plan. But it is the best explanation for the observed structure.

**Conclusion:** the strongest current answer to “where is the money now?” is that most of it still appears to be inside the attacker’s own multi-chain staging system, not visibly cashed out.  
**Status:** confirmed_on_chain (state); strong_inference (intent)  
Evidence: `E-FLOW-001`, `E-FLOW-002`, `E-FLOW-003`, `E-FLOW-004`

### 4.8 Flow-logic controls enforced by the pipeline

The canonical flow stage applied conservative clustering rules:

- A first-hop wallet joins the cluster only if it directly received non-zero rsETH from the exploit root.
- The shared consolidation wallet joins only because first-hop wallets directly sent it native ETH.
- A bridge-out edge is recorded only if the Ethereum receipt includes both the token transfer and a LayerZero `PacketSent` log.

That matters because it reduces false positives in the flow graph. The cluster reconstruction is specific, not speculative.

**Conclusion:** the reconstructed attacker path is now concrete: seven first hops, open Aave positions on two chains, six confirmed Ethereum bridge-outs, one confirmed swap, one small MetaBridge / Mayan / Circle leg, and two parked ETH consolidation wallets.  
**Status:** confirmed_on_chain  
Evidence: `E-FLOW-001`, `E-FLOW-002`, `E-FLOW-003`, `E-FLOW-004`


---

## 5. Aave exposure, public bad-debt scenarios, and cleanup constraints

### 5.0 Why this section changed

Our earlier internal model captured the **mainnet loss surface** well, but it did not have Aave’s full private market-by-market scenario work. The April 20 Aave governance report closes that gap by publishing:
- the attacker position totals Aave is using,
- two explicit loss-allocation scenarios,
- chain-by-chain bad-debt tables,
- and the liquidity / coverage constraints that matter for resolution.

So this section now uses **two lenses**:

1. **Our canonical on-chain model** — useful for the early mainnet shock absorber math.
2. **Aave’s public multi-market scenario model** — useful for the full range of downstream bad-debt outcomes across affected markets.

### 5.1 Canonical snapshot and our early mainnet model

#### Scope note

The scenario matrix below is the **original Ethereum-mainnet loss model** from the canonical lending snapshot. It captures the first and most visible Aave loss surface created by the exploit.

The later money-status pass in Section 4 shows that the attacker also carried part of the structure onto **Arbitrum**, where additional rsETH collateral and WETH debt are still visible. Those later Arbitrum positions expand the live risk footprint, but they were **not yet folded into** the original internal scenario matrix.

So Sections 5.1–5.3 should be read as the **baseline mainnet model**, not the full multi-market end-state.

#### Snapshot inputs

- Snapshot block: `24908370`
- Oracle prices:
  - `rsETH = 2,529.33971105 USD`
  - `WETH = 2,364.73 USD`
- Liquidation bonus: `10750 bps` → multiplier `1.075`
- Health-factor validation passed: `true`

#### Formula used by the canonical analyzer

```text
recoverable_collateral_value_usd = collateral_value_usd * recovery_factor / liquidation_bonus_multiplier
projected_shortfall_usd = max(0, debt_value_usd - recoverable_collateral_value_usd)
```

The logic is straightforward:
- start with collateral value,
- haircut it by a scenario-specific recovery factor,
- divide by the liquidation bonus multiplier,
- compare the remaining value against debt.

#### Internal scenario matrix

| Scenario | Recoverable collateral USD | Projected shortfall USD |
| --- | ---: | ---: |
| `native_mainnet_full` | $125,643,479.60 | $0.00 |
| `bridge_claim_full` | $125,643,479.60 | $0.00 |
| `bridge_claim_50pct` | $62,821,739.80 | $62,117,637.09 |
| `bridge_claim_zero` | $0.00 | $124,939,376.89 |
| `partial_recap` | $94,232,609.70 | $30,706,767.19 |

#### What our internal model says

This table answers the **mainnet** version of the question.

- If economic recoverability is preserved, the modeled mainnet shortfall closes.
- If only half the claim value is economically recoverable, the modeled mainnet hole is already about **$62.1M**.
- If the bridge-claim layer fully fails, the modeled mainnet hole is about **$124.9M**.

That is why the correct question was never just “how much did the attacker borrow?”  
It was: **how much of the posted rsETH remains economically money-good, and who honors it?**

### 5.2 Aave’s public incident report: the full downstream market picture

Aave’s April 20 report adds the broader downstream frame.

#### Aave’s public position summary

Aave says the attacker deposited **89,567 rsETH** into Aave and borrowed about **82,650 WETH** plus **821 wstETH** across Ethereum Core and Arbitrum. It also says seven attacker addresses still had active rsETH-backed loans, with health factors clustered around **1.01 to 1.03** at the time of writing.

That aligns closely with the live wallet-state picture in our own flow update.

#### Scenario 1: uniform socialization of losses

Aave’s first scenario assumes the missing bridge backing is spread across the **entire rsETH supply**, not just the bridged copies.

Its public formula is:

```text
depeg = unbacked / (original supply + unbacked)
      = 112,204 / (629,689 + 112,204)
      = 15.12%
```

Under that framing:
- every rsETH retains about **84.89%** of its oracle value,
- liquidations proceed at the lower value,
- and the remaining shortfall lands as bad debt where the collateral buffer is no longer enough.

#### Aave public table — Scenario 1

| Chain | Reserve | Bad debt (USD) | Bad debt (tokens) | Reserve shortfall |
| --- | --- | ---: | ---: | ---: |
| Ethereum | WETH | $91,792,866 | 39,571.09 | 1.54% |
| Mantle | WETH | $10,379,118 | 4,480.24 | 9.54% |
| Arbitrum | WETH | $10,301,148 | 4,454.48 | 3.11% |
| Base | WETH | $6,115,107 | 2,642.67 | 3.00% |
| Ethereum | wstETH | $3,071,495 | 1,074.50 | 0.10% |
| Ink | WETH | $1,722,722 | 744.49 | 2.23% |
| Arbitrum | wstETH | $246,704 | 86.57 | 0.44% |
| Linea | WETH | $79,561 | 34.34 | 0.24% |
| Avalanche | WETH.e | $6 | 0.003 | 0.00% |
| Base | wstETH | $0 | 0.00 | 0.00% |
| **Total** |  | **$123,708,727** |  |  |

Aave notes that **Ethereum Core** absorbs the biggest absolute loss in this scenario, while **Mantle** is worst on a proportional basis.

### 5.3 Scenario 2: losses isolated to bridged L2 rsETH

Aave’s second scenario treats Ethereum mainnet rsETH as fully backed by Kelp’s staking deposits, while treating the **remote-chain rsETH claims** as backed only by what still sits in the adapter.

Its public backing-ratio math is:

```text
adapter backing ratio = 40,373 / 152,577 = 26.46%
```

That implies a **73.54% haircut** to L2 rsETH collateral if L2 holders are left to absorb the bridge shortfall on their own.

A useful plain-English analogy is: there are still **152,577 claim tickets** outstanding for the remote side, but only about **40,373 units** are clearly left in the coat room.

#### Aave public table — Scenario 2

| Chain | Reserve | Bad debt (USD) | Bad debt (tokens) | Reserve shortfall |
| --- | --- | ---: | ---: | ---: |
| Mantle | WETH | $77,705,661 | 33,542.33 | 71.45% |
| Arbitrum | WETH | $88,412,200 | 38,231.69 | 26.67% |
| Base | WETH | $47,504,315 | 20,529.18 | 23.28% |
| Ink | WETH | $13,925,510 | 6,018.01 | 18.00% |
| Arbitrum | wstETH | $1,678,949 | 589.17 | 3.03% |
| Linea | WETH | $884,348 | 381.69 | 2.68% |
| Base | USDC | $2,564 | 2,564.58 | 0.00% |
| Avalanche | WETH.e | $32 | 0.013 | 0.00% |
| Base | wstETH | $3 | 0.001 | 0.00% |
| **Total** |  | **$230,113,582** |  |  |

This is the much harsher version. Under it, the biggest pressure lands on **Mantle**, **Arbitrum**, and **Base**, while Ethereum Core is largely spared.

### 5.4 Aave’s own comparison table

Aave also published a direct debt-asset comparison:

| Debt asset | Scenario 1 bad debt (tokens) | Scenario 1 bad debt (USD) | Scenario 2 bad debt (tokens) | Scenario 2 bad debt (USD) |
| --- | ---: | ---: | ---: | ---: |
| WETH | 51,927.30 | $120,390,522 | 98,702.90 | $228,432,035 |
| wstETH | 1,161.08 | $3,318,200 | 589.17 | $1,678,952 |
| USDC | 0.00 | $0 | 2,564.58 | $2,564 |
| WETH.e | 0.003 | $6 | 0.013 | $32 |
| **Total** |  | **$123,708,727** |  | **$230,113,582** |

The most important takeaway is that the final damage is driven less by the attacker’s wallet choreography than by the **socialization boundary** Kelp ultimately chooses.

### 5.5 Coverage plans and cleanup constraints

Aave’s public report adds two more pieces that matter for forward risk.

#### Aave balance-sheet and coverage context

Aave says that as of April 20:
- the DAO treasury held about **$181M** of assets,
- including about **$62M** of ETH-correlated assets,
- about **$54M** in AAVE,
- and about **$52M** in stablecoins.

It also says service providers were already working with ecosystem participants on potential support for a bad-debt resolution.

That matters because it suggests the question is not “does Aave survive?” so much as “who absorbs how much pain, and through what governance path?”

#### Umbrella module implications

Aave says that under **Scenario 1**, Ethereum Core bad debt could make the **WETH Umbrella module** relevant as a possible partial coverage source. It sized that module at **23,507.63 WETH** (about **$54.06M** at the time of writing). But it also warned that much of that stake had already entered cooldown, which is why it recommended pausing the module to preserve effective coverage.

Under **Scenario 2**, Aave says the Umbrella is **not** directly involved, because that module covers Ethereum Core reserves, while Scenario 2 pushes the real damage out to L2 markets.

#### WETH utilization and liquidation friction

Aave also says the WETH reserves on **Ethereum, Arbitrum, Base, Linea, and Mantle** were all at **100% utilization**, with idle balances below **$20** on every chain it highlighted.

That means liquidation can become slower and uglier than the word “liquidation” suggests. If a liquidator cannot readily pull underlying WETH out, they may instead receive **aWETH**, which keeps capital trapped in the reserve until utilization falls. In practice, that can slow cleanup and keep the market under stress longer.

### 5.6 Combined reading

Putting our internal model together with Aave’s public report gives a cleaner full picture:

1. **Our early mainnet model was directionally right.**  
   It correctly showed that Aave’s downside depends on economic recoverability of the rsETH claim layer, and it framed the mainnet range at roughly **$0 to $125M**.

2. **Aave’s new public report shows the upper bound can be much worse.**  
   Once the whole multi-market surface is modeled, the bad-debt range becomes roughly **$123.7M to $230.1M**, depending on where Kelp draws the loss-allocation line.

3. **The final outcome is now as political as it is technical.**  
   The exploit is on-chain history. The size and location of the final hole depends on decisions still outside Aave’s direct control: recovery, recapitalization, exchange-rate updates, and whether the haircut is spread broadly or concentrated on L2 claims.

**Conclusion:** the new Aave report does not contradict our forensic model; it expands it. It shows that the real downstream loss surface is not just a mainnet Aave problem, but a multi-market resolution problem whose severity depends heavily on Kelp’s still-unpublished recovery and loss-allocation choices.

---

## 6. Public statements versus the on-chain evidence

This section is important because public narratives diverged quickly.

| Public claim | Source | On-chain alignment | Assessment |
| --- | --- | --- | --- |
| “Aave was not exploited; the issue is scoped to rsETH.” | Aave governance thread and Aave updates. `[P1]`, `[P2]` | Strongly aligned. The exploit starts at Kelp’s adapter release and later hits Aave as collateral usage. | **Supported.** |
| “Ethereum mainnet rsETH is fully backed.” | Aave update. `[P2]` | Consistent with scenario modeling where full claim honorability implies zero Aave shortfall. | **Plausible and currently aligned.** |
| “Kelp paused rsETH contracts across mainnet and several L2s.” | Kelp statement. `[P3]` | Not an on-chain exploit proof, but consistent with observed containment behavior and later failed further drain attempts reported elsewhere. | **Supported as public response.** |
| “Kelp has not yet publicly confirmed a final loss-allocation or recovery plan.” | Aave incident report; Kelp public posts. `[P3]`, `[P8]` | This is not an on-chain claim, but it accurately captures the current communication gap that now drives the bad-debt scenarios. | **Supported.** |
| “LayerZero’s DVN / downstream RPC infrastructure was targeted and steered to malicious nodes.” | LayerZero incident note, relayed by multiple outlets. `[P4]` | Not independently provable from the current on-chain artifact set alone. | **Useful public explanation, but still needs off-chain logs for full independent confirmation.** |
| “The incident was caused by Kelp’s 1/1 DVN configuration.” | LayerZero incident note. `[P4]` | Strongly aligned with route matrix showing `1 required / 0 optional` on relevant routes. | **Supported as a major enabling condition.** |
| “No other assets or applications were affected / there is no systemic risk.” | LayerZero incident note. `[P4]` | The current forensic set only proves the Kelp route failed; it does not audit every other route in the ecosystem. | **Not disproven, but not independently established. Risk review should remain open.** |

### 6.1 Why LayerZero’s accountability defense is incomplete

LayerZero’s strongest public defense is: “this was Kelp’s 1/1 configuration, not a LayerZero core-protocol bug.”

The problem is that the same public note also says:
- the DVN’s downstream RPC infrastructure was compromised,
- malicious nodes influenced verifier behavior,
- and this enabled forged cross-chain acceptance.

Kelp’s communication posture is incomplete in a different way. Kelp has publicly acknowledged the exploit and later posted extra context, but as of Aave’s April 20 report there was still **no publicly confirmed final plan** for loss allocation or recovery. That is why the most important market variable now sits outside the packet trace itself.

So if users relied on LayerZero’s verification path to decide whether a packet was real, then LayerZero is still part of the trusted system that failed from a user-risk perspective.

The most precise statement is:

> The current evidence does not show a bug in the immutable LayerZero Endpoint contracts.  
> But the current evidence plus LayerZero’s own note do point to a failure in the broader LayerZero-operated verification stack that users and integrators relied on.

That is why the right accountability answer is not “Kelp only” and not “LayerZero only.” It is **shared exploit-layer responsibility**.

### 6.2 Community pushback worth taking seriously

The governance reaction now matters because it shows where the final resolution will meet resistance.

#### A. Fairness and liability pushback

A recurring argument from depositors and Umbrella stakers is simple:

- they knowingly underwrote **Aave market risk**,
- but they did **not** knowingly underwrite **Kelp issuer risk** or **LayerZero verifier / bridge risk**.

That is a normative governance argument, not an on-chain fact. But it is strengthened by two factual points:

1. the exploit started on **Ethereum**, not on an L2-only venue;
2. the first large Aave monetization step also happened on **Ethereum Core** before the secondary L2 staging became the center of the public fight.

Aave’s own incident report also makes clear that the **socialization boundary** is still an open variable, and that choosing “all rsETH holders share the loss” versus “L2 holders absorb the loss” changes the per-token impact by roughly **5×**. A prominent community response on that thread goes even further, arguing that rsETH’s OFT structure implies a **shared unified supply** and equal claims, which would make “slash only L2” a policy choice rather than a structural inevitability.  
Public references: `[P8]`, `[P12]`

**Our reading:** that community pushback is analytically strong.  
“L2-only bears the loss” should be described as a **governance choice**, not as a mechanical law of the system.

#### B. Aave risk-governance amplification critique

A second cluster of community criticism focuses on Aave’s own pre-exploit risk path.

Public governance records show that:
- rsETH was onboarded to **Arbitrum and Base**,
- **WETH debt** was later added to the rsETH LST E-Mode on Ethereum Core to enable rsETH/WETH looping,
- and on **April 9, 2026** the Ethereum Core rsETH supply cap was recommended to rise from **480,000 to 530,000** after cap utilization reached **99.9%**, while Mantle wrsETH was also recommended for a cap increase.  
Public references: `[P9]`, `[P10]`, `[P11]`

Those are not accusations. They are governance facts.

The stronger community claim — that this proves corruption, theft, or a conflict-of-interest conspiracy — is **not established** by the current evidence.

The narrower claim is much stronger:

> Aave did not create the exploit, but Aave’s listing and parameter choices materially increased the amount of good debt that could be extracted once unbacked rsETH entered the protocol.

That narrower claim is consistent with:
- the attack chronology,
- the attacker’s own use of Aave as the monetization venue,
- and the governance history around rsETH expansion, E-Mode leverage, and cap increases.

#### C. What we accept and what we reject

**Accepted as strong current synthesis**
- Aave contracts were not hacked.
- Kelp and LayerZero sit closer to the root cause than Aave depositors do.
- Aave’s own governance and risk settings amplified the downstream loss surface once the exploit succeeded.

**Rejected as currently unproven**
- claims of coordinated theft by Aave service providers,
- claims that Aave directly caused the exploit,
- and confident predictions about court outcomes or liability judgments.

That distinction matters. The community’s angriest comments often mix a valid **fairness critique** and a valid **risk-governance critique** with much weaker claims that are not yet proved.

---


### 6.3 Ecosystem response to LayerZero after the incident

One of the clearest ways to judge whether the market accepted LayerZero’s “isolated to Kelp” framing is to look at what protocols actually did next.

They did **not** wait for perfect certainty.

| Actor | Public response | Why it matters |
| --- | --- | --- |
| LayerZero Labs | Said the Labs DVN is operational, is contacting all 1/1 apps to migrate, and **will not sign or attest messages** for applications still using a 1/1 configuration. | This is an ecosystem-wide policy change, not just a Kelp postmortem. |
| Ethena | Temporarily paused its LayerZero OFT bridges from Ethereum mainnet until the root cause is understood. | Shows that even teams without direct rsETH exposure treated the issue as route-level risk. |
| Morpho | Paused the MORPHO OFT bridge on Arbitrum until the root cause of the rsETH incident is identified. | Another major protocol choosing temporary isolation over business-as-usual. |
| WBTC | Temporarily paused LayerZero cross-chain transfers and disabled OFT functionality / the associated DVN path. | Significant because WBTC is a flagship multi-chain asset, not a fringe integration. |
| Broader ecosystem | Compiled reports said **more than 15 protocols** paused LayerZero OFT bridging, including Ethena, TRON DAO, ApeCoin/ApeChain, ether.fi, mETH Protocol, Solv Protocol, MOCA Foundation, River, f(x) Protocol, Re, cap, Agora, Avant, Flare, and Euler Labs. | The response surface spread well beyond one issuer and one lender. |

Public references: `[P4]`, `[P13]`, `[P14]`, `[P15]`, `[P16]`

**Interpretation:** this does **not** prove every LayerZero route was exploitable in the same way. It **does** show that the ecosystem treated the incident as a trust reset for OFT route security, especially where verifier independence was unclear.

### 6.4 Market response: TVL shock and liquidity flight

User behavior moved faster than governance.

DefiLlama-based reporting cited by CoinDesk and others said:
- Aave’s TVL fell from about **$26.4B** on April 18 to **nearly $20B** by Sunday morning in the first wave of withdrawals.
- Follow-on reporting later put Aave closer to **$18.6B** as outflows continued.
- A separate CoinDesk market wrap said DeFi as a whole lost **more than $13.2B** in TVL in two days, with Aave alone down **$8.45B** over 48 hours.

Public references: `[P17]`, `[P18]`, `[P19]`

Why that matters technically:

1. the exploit hit the specific collateral / borrow pair that dominates Aave’s balance sheet;
2. uncertainty over bridge impairment turned into deposit-flight before final loss-allocation decisions were made;
3. the TVL shock is evidence that the market repriced route-dependent collateral and downstream lender exposure **immediately**, not after a formal postmortem.

**Interpretation:** even if no second exploit appears, the incident has already produced a measurable liquidity shock. The first cascade is not necessarily another hack. It is capital leaving any structure that looks one bridge failure away from bad debt.


## 7. The systemic risk update: why 2/2 or 3/3 may still be insufficient

This is the most important forward-looking technical point.

### 7.1 The route-level lesson

LayerZero documentation makes clear that:
- message security is configured **per channel / per route**,
- workers (DVNs and executors) are part of the cross-chain service architecture,
- and applications set their own DVN parameters on send and receive paths.  
Public references: `[P5]`, `[P6]`

So the security property is **directional and route-specific**, not a single protocol-wide label.

### 7.2 Nominal threshold versus effective threshold

For a route, the on-chain value `requiredDVNCount` gives the **nominal threshold**.

That is not automatically the **effective threshold**.

A better definition is:

- **nominal threshold:** the count of required DVNs configured on-chain
- **effective threshold:** the minimum number of truly independent failure domains that must be compromised to force all required verifiers to accept a false packet

Those can be very different numbers.

### 7.3 How nominal multi-DVN can collapse in practice

A route can be `2/2` or `3/3` on-chain and still have a low effective threshold if the required DVNs share one or more hidden dependencies:

- same RPC or node-data providers,
- same failover pool,
- same operator or subcontractor,
- same cloud regions,
- same routing / BGP exposure,
- same orchestration or signing service,
- same proof-normalization software,
- same monitoring and alert suppression path.

If one attacker can compromise one shared dependency that all required DVNs trust, the route can behave as if it had far fewer independent verifiers than the on-chain count suggests.

### 7.4 What this report is claiming and not claiming

**Claim being made:**  
The Kelp event shows that off-chain dependency compromise is real, and that nominal verifier count is an incomplete security metric.

**Claim not being made:**  
This report does **not** prove that every `2/2` or `3/3` route in the LayerZero ecosystem is currently exploitable.

The disciplined conclusion is:

> multi-DVN is an improvement over 1/1, but agents and risk teams must now audit **independence**, not merely **count**.

That is the correct systemic-risk lesson.

---

## 8. Responsibility mapping

| Actor | Evidence-backed role | Status |
| --- | --- | --- |
| Attacker cluster | Executed exploit receive, seven-wallet split, Aave collateralization, WETH borrows, bridge-outs, ETH consolidation. | confirmed_on_chain |
| Kelp rsETH route owners | Owned the local OApps, peer mappings, and single-required-DVN route shape visible in the route matrix. | confirmed_on_chain |
| LayerZero verification path | Accepted the exploit delivery on a red corridor; public note says DVN / RPC infrastructure was compromised. | strong_inference + public_statement |
| Aave V3 Ethereum | Did not originate the exploit, but supplied the borrow surface that converted released rsETH into good assets. | confirmed_on_chain / strong_inference |
| Aave governance / risk configuration | Public records show rsETH expansion across markets, WETH debt added to Core E-Mode, and cap increases into heavy looping demand. These choices did not create the exploit, but they expanded the downstream borrow surface once bad rsETH hit the protocol. | public_record / strong_inference |
| Bridged rsETH users / dependent protocols | Likely exposed through claim impairment and market freezes if bridge recoverability is not made whole. | strong_inference |
| Native mainnet rsETH holders | Not currently the clearest first-loss class if full backing is honored. | public_statement + strong_inference |

### 8.1 Responsibility by layer

A clearer legal/governance-style framing is:

- **Direct criminal layer:** attacker
- **Application-layer trust design:** Kelp
- **Verifier-stack operational layer:** LayerZero
- **Risk-amplification / market-design layer:** Aave and downstream integrations
- **Loss socialization layer:** still unresolved

That last line matters. Responsibility for causing a failure and responsibility for ultimately bearing the cost are related, but they are not always the same.

---

## 9. Code and reproducibility

The uploaded forensic report already provides runnable or nearly-runnable canonical snippets. Those are the minimum code paths needed to reproduce the main claims.

### 9.1 Packet decoder

Source: `code/decoders/canonical_packet.py`

```python
def decode_lz_message(message: bytes, shared_decimals: int) -> dict[str, object]:
    return {
        "payload_to": "0x" + message[:32][-20:].hex(),
        "payload_amount_raw": int.from_bytes(message[32:40], "big"),
        "payload_amount_dec": int.from_bytes(message[32:40], "big") / (10**shared_decimals),
        "payload_hex": "0x" + message.hex(),
    }
```

**What it proves:**  
It separates payload recipient, raw packet amount, display amount, and raw bytes. This is the minimum decoder needed to show what the inbound LayerZero message asked the adapter to do.

### 9.2 Source validation classifier

Source: `code/collectors/canonical_source_validation.py`

```python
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
```

**What it proves:**  
This is the code path that prevents a false conclusion such as “same GUID means valid source event.” It forces semantic and economic validation.

### 9.3 Route risk classifier

Source: `code/collectors/canonical_routes.py`

```python
def classify_risk(required_count: int, optional_count: int) -> str:
    if required_count == 1 and optional_count == 0:
        return "red"
    if required_count == 1:
        return "orange"
    if required_count == 2 and optional_count == 0:
        return "yellow"
    return "green"
```

**What it proves:**  
This is intentionally conservative and simple. It is enough to demonstrate that Kelp’s relevant routes were structurally weak at the nominal configuration level.

### 9.4 Bridge-arrival reconciliation

Source: `code/analyzers/canonical_flows.py`

```python
packet_amount_raw = int.from_bytes(message[32:40], "big")
packet_amount_ld_raw = packet_amount_raw * 10**12
if dst_eid == 30110:
    arrival_tx_hash, arrival_block = arbitrum_arrival_lookup(wallet, packet_amount_ld_raw)
```

**What it proves:**  
This snippet is the bridge between source/destination packet amounts and observed L2 arrival matching. It is a core piece of the bridge-out reconstruction.

### 9.5 Aave shortfall math

Source: `code/analyzers/canonical_lending.py`

```python
recomputed_hf = (
    (total_collateral_base / 1e8)
    * (current_liquidation_threshold / 10_000)
    / (total_debt_base / 1e8)
)
recoverable_collateral_value_usd = collateral_value_usd * recovery_factor / liquidation_bonus_multiplier
projected_shortfall_usd = max(0.0, debt_value_usd - recoverable_collateral_value_usd)
```

**What it proves:**  
This recomputes health factor and converts scenario assumptions into projected balance-sheet damage. It is the exact bridge from on-chain reserve state to loss distribution analysis.

### 9.6 What agents should rerun first

If this report is used as a baseline for additional autonomous investigation, the highest-value reruns are:

1. **Source-side packet expansion**  
   Rebuild a broader nonce neighborhood and GUID neighborhood around the source OApp.

2. **Endpoint-global event backfill**  
   Expand beyond focused windows and fully enumerate delegate, library, and ULN config history.

3. **Route census across other OFTs**  
   Build a route-by-route matrix of `requiredDVNCount`, `optionalDVNCount`, executor, peers, and change history.

4. **Dependency inference layer**  
   Map nominal DVNs to possible shared RPC / failover / operator dependencies to estimate effective threshold.

5. **Extended money-flow tracing**  
   Continue from the Ethereum and Arbitrum consolidation wallets, match the unresolved Mayan / Circle destination leg, and watch for the first true off-ramp into exchanges, mixers, OTC sinks, or further bridge hops.

6. **Recovery tracking**  
   Watch Kelp, Aave, and bridge claim paths for actual honorability decisions rather than assumed outcomes.

---

## 10. Open questions that still matter

1. Why does a same-GUID Unichain tx appear **after** the Ethereum exploit with a different recipient and only `0.001 rsETH`?
2. Was that later tx a replay, delayed emission, operator artifact, or something else?
3. Can verifier-worker, DVN, executor, or operator-side logs explain why Ethereum accepted the exploit message before the later same-GUID source tx appears on-chain?
4. How will Kelp allocate recovery between:
   - native mainnet rsETH,
   - bridged rsETH holders,
   - downstream protocols such as Aave?
5. Which other LayerZero routes are nominally multi-DVN but operationally correlated enough to have low effective thresholds?
6. Does a broader endpoint-global scan show any historical library / delegate / config changes not yet captured in the focused exploit-window collector?
7. Can the small `0.5 ETH` Mayan / Circle leg be matched to its final Ethereum destination and then extended into any later hop?
8. When will the parked `~106,466 ETH` and still-open Aave positions start to unwind, and through which routes?
9. Will Aave, or any other downstream protocol, absorb residual losses, or will Kelp / counterparties fully recapitalize affected claims?

These are not minor details. They are the difference between “contained incident” and “multi-stage systemic repricing.”


---

## 11. Final technical conclusion

The canonical forensic evidence already proves the central mechanical story:

- one inbound LayerZero message hit Kelp’s Ethereum rsETH adapter,
- the adapter released **116,500 canonical rsETH**,
- the attacker split and monetized those tokens,
- Aave became the main downstream venue used to extract WETH,
- the relevant Kelp routes were configured as **single-DVN red corridors**,
- and the later flow state now shows that the bulk of value is still **parked or pledged**, not visibly cashed out.

The best current synthesis is that this was **not** an Aave smart-contract exploit. It was a **bridge-verification / lockbox-release exploit** that became an Aave lender-loss problem and then evolved into a still-open multi-chain fund-staging operation.

A second conclusion now deserves to be stated more directly: Aave did not cause the exploit, but Aave’s own governance path — rsETH expansion across markets, WETH-enabled looping, and larger caps into concentrated restaking demand — helped determine how large the downstream damage could become once unbacked rsETH entered the system.

The public LayerZero note adds an important operational explanation — DVN / RPC compromise and malicious failover steering — but the on-chain artifact set does not independently close that final root-cause loop without off-chain logs. That matters because accountability should be assigned carefully: Kelp’s 1/1 route shape is clearly implicated, but LayerZero’s attempt to position itself as outside the failure is too narrow if its verification stack was the path that accepted the forged packet.

The updated money-flow pass also changes the operational picture. The seven wallets were only the starting layer. The dominant pattern now is:
- parked ETH in two consolidation wallets,
- live Aave collateral / debt positions across chains,
- no direct labeled mixer / CEX cash-out in the main cluster,
- and one small unresolved Mayan / Circle exit-style probe.

That combination is most consistent with an attacker who is still **staging, testing, and preserving optionality** rather than an attacker who has already completed a bulk exit.

The broadest technical lesson is the one agents should carry forward:

> **On omnichain systems, nominal verifier count is not enough.  
> The real security variable is route-specific effective threshold: the number of truly independent failure domains that must be compromised to push a false packet through.**

Until that metric is measured route by route, and until the parked funds begin to unwind or are frozen / recovered, the incident should be treated as **open from both a systemic-risk and money-flow perspective**, even if the direct exploit transaction itself is now well understood.


---

## Appendix A — artifact index with paths and evidence IDs

| Evidence ID | Path | Purpose |
| --- | --- | --- |
| `E-PACKET-001` | `artifacts/packet/exploit_decode.json` | Decoded Ethereum exploit receive, event table, and adapter reconciliation. |
| `E-PACKET-002` | `artifacts/packet/canonical_packet.json` | Canonical packet row used for top-line exploit facts. |
| `E-SOURCE-001` | `artifacts/packet/source_validation.json` | Unichain source search, comparison matrix, and nonce neighborhood. |
| `E-ROUTE-001` | `artifacts/routes/route_matrix.json` | Directional route security matrix with DVNs, libraries, executor, and risk class. |
| `E-ROUTE-002` | `artifacts/routes/config_changes.json` | Focused peer and ownership window scan plus endpoint scan limitation notes. |
| `E-FLOW-001` | `artifacts/flows/flow_edges.json` | Canonical attacker flow edges, including Aave, bridge, swap, and consolidation paths. |
| `E-FLOW-002` | `artifacts/flows/cluster_summary.json` | Cluster rules and aggregate totals used in the readable narrative. |
| `E-FLOW-003` | `artifacts/flows/current_money_status.json` | Current parked ETH, open Aave positions, and direct cash-out scan status. |
| `E-FLOW-004` | `artifacts/flows/money_flow_decodes.json` | Decoded onward moves, including the MetaBridge / Mayan / Circle leg. |
| `E-LEND-001` | `artifacts/lending/scenario_exposures.json` | Baseline Ethereum-mainnet snapshot, health-factor validation, and scenario shortfall math. |
| `E-TIME-001` | `artifacts/timeline.csv` | Machine-readable timeline assembled from canonical packet and flow artifacts. |
| `E-CLAIM-001` | `artifacts/claim_registry.jsonl` | Claim registry for top-line factual statements. |

Most directly relevant code paths:
- `code/decoders/canonical_packet.py`
- `code/collectors/canonical_source_validation.py`
- `code/collectors/canonical_routes.py`
- `code/analyzers/canonical_flows.py`
- `code/analyzers/canonical_lending.py`
- `code/reporting/generate_incident_report.py`
- `code/reporting/report_qa.py`

---

## Appendix B — public references

The references below are included as context overlays to the canonical on-chain artifact set.

- **[P1] Aave governance incident thread (initial freeze and scoping):**  
  *rsETH incident — 2026-04-18*  
  <https://governance.aave.com/t/rseth-incident-2026-04-18/24481>

- **[P2] Aave public status update (mainnet fully backed; rsETH frozen; WETH reserves remain frozen):**  
  *Aave status update on X*  
  <https://x.com/aave/status/2045944827510939696>

- **[P3] KelpDAO public incident acknowledgements:**  
  *Initial pause / investigation update*  
  <https://x.com/KelpDAO/status/2045595819035046148>  
  *Additional context*  
  <https://x.com/KelpDAO/status/2046332070277091807>

- **[P4] LayerZero official incident statement:**  
  *KelpDAO Incident Statement*  
  <https://layerzero.network/blog/kelpdao-incident-statement>

- **[P5] LayerZero pathway / integration guidance:**  
  *LayerZero V2 Integration Checklist*  
  <https://docs.layerzero.network/v2/tools/integration-checklist>  
  *Security Stack (DVNs)*  
  <https://docs.layerzero.network/v2/concepts/modular-security/security-stack-dvns>

- **[P6] LayerZero OFT / OApp documentation:**  
  *LayerZero V2 OApp overview*  
  <https://docs.layerzero.network/v2/developers/evm/oapp/overview>  
  *LayerZero V2 OFT quickstart*  
  <https://docs.layerzero.network/v2/developers/evm/oft/quickstart>

- **[P7] CoinDesk market follow-up used as narrative style reference:**  
  *A $300M borrowing spike on Aave signals liquidity crunch after exploit*  
  <https://www.coindesk.com/markets/2026/04/20/a-usd300m-borrowing-spike-on-aave-signals-liquidity-crunch-after-exploit>

- **[P8] Aave’s detailed public incident report with bad-debt scenarios:**  
  *rsETH Incident Report (April 20, 2026)*  
  <https://governance.aave.com/t/rseth-incident-report-april-20-2026/24580>

- **[P9] Aave governance record — rsETH / wrsETH supply-cap expansion shortly before the exploit:**  
  *Risk Stewards: Change of Supply Caps on Aave V3 Core & Mantle / 2026.04.09*  
  <https://governance.aave.com/t/risk-stewards-change-of-supply-caps-on-aave-v3-core-mantle-2026-04-09/24428>

- **[P10] Aave governance record — WETH added to rsETH LST E-Mode on Core:**  
  *[Direct to AIP] Add WETH to the rsETH LST E-Mode on Aave Core Instance*  
  <https://governance.aave.com/t/direct-to-aip-add-weth-to-the-rseth-lst-e-mode-on-aave-core-instance/23425>

- **[P11] Aave governance record — rsETH onboarded to Arbitrum and Base:**  
  *[ARFC] Onboard rsETH to Arbitrum and Base V3 Instances*  
  <https://governance.aave.com/t/arfc-onboard-rseth-to-arbitrum-and-base-v3-instances/20741>

- **[P12] Aave governance community discussion used for depositor / staker pushback analysis:**  
  *rsETH incident — 2026-04-18, discussion pages and comments*  
  <https://governance.aave.com/t/rseth-incident-2026-04-18/24481?page=2>  
  <https://governance.aave.com/t/rseth-incident-2026-04-18/24481?page=3>  
  <https://governance.aave.com/t/rseth-incident-2026-04-18/24481?page=4>  
  <https://governance.aave.com/t/rseth-incident-report-april-20-2026/24580/2>


- **[P13] Ethena precautionary LayerZero OFT pause:**  
  *Ethena status update on X*  
  <https://x.com/ethena/status/2045604492239159793>

- **[P14] Morpho precautionary bridge pause:**  
  *Morpho status update on X*  
  <https://x.com/Morpho/status/2045760409244725340>

- **[P15] WBTC precautionary LayerZero transfer pause:**  
  *WBTC temporarily pauses LayerZero cross-chain transfers following rsETH incident*  
  <https://medium.com/@wbtc-network/wbtc-temporarily-pauses-layerzero-cross-chain-transfers-following-rseth-incident-09b3069d8cf4>

- **[P16] Compiled ecosystem pause list after the incident:**  
  *Multiple Protocols Suspend LayerZero OFT Cross-Chain Bridge Function After Kelp DAO Attack*  
  <https://www.binance.com/en/square/post/314114119378897>

- **[P17] CoinDesk / DefiLlama-based Aave TVL shock reporting:**  
  *Aave records $6 billion TVL drop as Kelp hack exposes structural risk at DeFi lender*  
  <https://www.coindesk.com/tech/2026/04/19/aave-records-usd6-billion-tvl-drop-as-kelp-hack-exposes-structural-risk-at-defi-lender>

- **[P18] CoinDesk broader DeFi TVL shock reporting:**  
  *The $13 billion DeFi wipeout in two days, and it started with KelpDAO attack*  
  <https://www.coindesk.com/markets/2026/04/20/defi-tvl-drops-more-than-usd13-billion-in-two-days-following-kelp-dao-hack>

- **[P19] Follow-on reporting using DefiLlama data on deeper Aave outflows:**  
  *Aave’s TVL tanks $8B a day after $293M Kelp DAO hack*  
  <https://www.tradingview.com/news/cointelegraph%3Ab8de970cb094b%3A0-aave-s-tvl-tanks-8b-a-day-after-293m-kelp-dao-hack/>

---


## Appendix C — baseline conclusions for agents

If an agent system needs machine-friendly top-line conclusions to seed additional workflows, the correct starting assumptions are:

1. **Exploit origin:** bridge-verification path, not Aave contract bug.
2. **Destination proof:** fully confirmed on Ethereum.
3. **Source proof:** later same-GUID artifact exists but is economically invalid as a clean source explanation.
4. **Route shape:** relevant Kelp directions are `1 required / 0 optional`, i.e. red.
5. **Main economic amplifier:** Aave collateralization and WETH borrowing.
6. **Current attacker state:** bulk value still appears parked or pledged; completed cash-out is not yet proven.
7. **Immediate shock absorbers:** Aave lenders and bridge-claim dependent holders.
8. **Main unresolved variable:** recovery / honorability of bridge claims plus future movement of parked funds.
9. **Accountability model:** attacker direct; Kelp primary application-layer owner; LayerZero materially implicated verification-stack operator; Aave downstream amplifier.
10. **Systemic lesson:** nominal DVN count is insufficient; effective threshold must be audited.
11. **Primary next tasks:** off-chain log acquisition, endpoint-global history backfill, route census, dependency mapping, destination-side Circle / Mayan matching, and continued fund tracing.
