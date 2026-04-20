# KelpDAO rsETH / LayerZero / Aave Incident

## Part I — the story in plain English

### Key points

- This was **not an Aave smart-contract hack**. The first confirmed break happened on Ethereum, where a LayerZero message-handling call released **116,500 rsETH** from KelpDAO’s Ethereum lockbox and drained it from about **116,724 rsETH** to about **224 rsETH** in one shot.
- The attacker then used **Aave as the cash-out venue**. Our flow reconstruction shows **53,400 rsETH** posted as collateral, about **52,834 WETH** borrowed out, nearly **39,743 rsETH** bridged onward, and more than **75,700 ETH** later gathered into one shared wallet.
- One of our biggest findings is that a Unichain transaction with the **same GUID and nonce** does exist, but it appears roughly **12 and a half hours later**, carries just **0.001 rsETH**, and points to a **different recipient**. That does not economically explain the Ethereum unlock.
- KelpDAO’s affected route was weak by design: a **one-verifier route** with **1 required DVN, no optional backups, and 42 confirmations**. LayerZero’s own docs say a single-DVN route should **not** be treated as production-ready.
- But LayerZero cannot reduce this to “Kelp misconfigured the route.” Its own incident note says the attack targeted the **downstream RPC infrastructure used by the LayerZero Labs DVN** — in plain English, part of the node infrastructure feeding the verifier path.
- The first losses showed up where the bad collateral was turned into usable value: **Aave lenders** and anyone depending on **bridged rsETH claims**, not necessarily native mainnet rsETH holders.
- In our scenario model, Aave’s hole ranges from **zero** if bridge claims are made whole to about **$125 million** if recovery goes to zero. Even a **50% recovery** still implies a hit of roughly **$62 million**.
- The bigger market lesson is not just “don’t run 1/1.” A route that says **2/2** or **3/3** on-chain can still be fragile if the verifiers share the same hidden infrastructure underneath.

A roughly **$300 million** DeFi exploit did not start inside Aave. It started when KelpDAO’s Ethereum rsETH lockbox opened.

At **17:35 UTC on April 18**, a LayerZero message-handling call on Ethereum released **116,500 rsETH** from Kelp’s Ethereum adapter to the attacker. In the same transaction, the adapter’s balance fell from about **116,724 rsETH** to about **224 rsETH**. That is the clearest fact in the case. Whatever went wrong, it went wrong **before Aave ever entered the story**, and it ended with real tokens leaving Kelp’s Ethereum escrow.

That is why calling this an “Aave hack” gets the sequence backwards. Aave was not the vault that was cracked. It was the place where the attacker turned broken collateral into borrowed, liquid value.

### Where the money went

The stolen rsETH was quickly split across **seven wallets**. Two of them put **53,400 rsETH** into Aave V3 and borrowed about **52,834 WETH**. Other branches moved nearly **39,743 rsETH** out through bridge transactions. By the end of the first phase, more than **75,700 ETH** had been gathered into one shared wallet.

That is the first money trail in simple terms: steal rsETH, spread it out, use part of it as collateral, borrow liquid assets, bridge another part onward, then consolidate the proceeds.

### The finding that changes the story

One of the most important things our own analysis found is that the source-side story is not as tidy as the early public version made it sound.

A Unichain transaction with the same GUID and nonce as the exploit does exist. But it shows up roughly **12 and a half hours later**, sends only **0.001 rsETH**, and names a different recipient. In other words, it shares some identity markers with the exploit packet, but not the economics. That means the Ethereum-side unlock is proven, while the clean source-side explanation is still not.

### The weak route — and why LayerZero cannot just shrug

Kelp’s affected route resolves to a **one-verifier setup**: **1 required DVN, no optional backups, and 42 confirmations**. LayerZero’s own docs say a single-DVN route should not be treated as production-ready. So yes, Kelp ran a weak setup.

But LayerZero cannot stop the story there. Its own incident note says the attack targeted the **downstream RPC infrastructure used by the LayerZero Labs DVN** — essentially the node infrastructure feeding data into the verifier path. That means this was not just a customer making a bad settings choice in isolation. Part of the trust path offered to the market also came under attack and failed in practice.

This is why the simplest analogy is still the right one. **Aave was the mansion. Kelp was the reckless manager who was allowed to rent it out. LayerZero’s verification path was the lock on the gate.** Kelp clearly chose a lock that was too thin. But the lock company is now saying the manager should have bought four or five locks, while also admitting that the attack hit the lock company’s own backend. That is not a full defense. It is an argument over how shared responsibility should be split.

### Who is really taking the loss

The first visible loss sits where the bad collateral was monetized. Aave has said the incident did **not** come from a bug in Aave itself, and it froze the affected rsETH markets before later freezing WETH on several deployments as a precaution. Aave has also said rsETH on Ethereum mainnet remains fully backed.

That is why the loss question is more complicated than “rsETH holders got wiped.” If native mainnet rsETH is made whole, then the hardest hit lands lower in the stack: **Aave lenders**, holders of **bridged rsETH claims**, and any protocol that treated bridged rsETH as if it were as strong as native collateral.

Our own scenario model makes that concrete. If bridge claims are honored in full, Aave’s projected shortfall can fall to **zero**. At **50% recovery**, the hole is still about **$62 million**. At **zero recovery**, it grows to roughly **$125 million**. The money was stolen once, but the final loss still depends on who is forced to absorb the broken claims left behind.

### Why this may not be over

The cheap lesson from this episode is “don’t use 1/1.” The harder lesson is that raw verifier counts may be misleading. A route that looks like **2/2** or **3/3** on paper may still behave like **1/1** if the verifiers rely on the same RPC providers, the same cloud footprint, the same failover logic, or the same operator stack. **Three locks do not help if they are all cut by the same locksmith.**

That is the real market risk now. The first shock was the theft itself. The second was the credit hit that traveled into Aave. The third may be a broader repricing across omnichain assets, bridge routes, and protocols that assumed a bigger verifier count meant a meaningfully safer system.


# Part II — hard in-depth explanation with data and code

## 1. Forensic findings at a glance

### 1.1 Primary hard findings

1. Ethereum tx `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222` called LayerZero `EndpointV2.lzReceive` and released **116,500 canonical rsETH** from Kelp’s Ethereum adapter to the attacker root.  
   **Status:** confirmed_on_chain  
   Evidence: `E-PACKET-001`, `E-PACKET-002`

2. The adapter balance dropped from roughly **116,723.520635 rsETH** to roughly **223.520635 rsETH**, reconciling with the same released amount.  
   **Status:** confirmed_on_chain  
   Evidence: `E-PACKET-001`

3. The attacker split the funds across **seven first-hop wallets**, then deposited **53,400 rsETH** into Aave and borrowed **52,834.498769 WETH**.  
   **Status:** confirmed_on_chain  
   Evidence: `E-FLOW-001`, `E-LEND-001`

4. The relevant Kelp routes on Ethereum ↔ Unichain and Ethereum → Arbitrum resolve to **1 required DVN / 0 optional DVNs / 42 confirmations**, which the collector tags as **red**.  
   **Status:** confirmed_on_chain  
   Evidence: `E-ROUTE-001`

5. A later Unichain transaction with the **same GUID** exists, but it is economically and semantically inconsistent with the exploit delivery: later timestamp, different recipient, different amount, different payload hash, and mismatched economic debit.  
   **Status:** confirmed_on_chain  
   Evidence: `E-SOURCE-001`

6. LayerZero later stated publicly that the attack targeted its DVN’s downstream RPC infrastructure and that Kelp was running a **1/1 DVN** route.  
   **Status:** public_statement  
   Public references: `[P4]`, `[P5]`, `[P6]`

7. Aave publicly stated its contracts were not exploited, froze rsETH / wrsETH markets, later said Ethereum mainnet rsETH is fully backed, and also said WETH reserves remain frozen as a precaution.  
   **Status:** public_statement  
   Public references: `[P1]`, `[P2]`

### 1.2 What this means technically

The current best technical synthesis is:

- the exploit is **fully real on destination chain**;
- the destination release and downstream monetization are already well proven;
- the relevant Kelp route was indeed **single-DVN and red**;
- the later same-GUID source artifact means the **source-side narrative is still not fully closed**;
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
| 2026-04-18T17:44:47+00:00 to 2026-04-18T19:20:11+00:00 | 75,700.74742353575 ETH was consolidated into the shared post-borrow wallet. | `E-FLOW-001`, `E-FLOW-002` |
| 2026-04-18T18:07:47+00:00 | One confirmed MetaSwap transaction exchanged 3,905.849046033 wstETH. | `E-FLOW-001` |
| 2026-04-19T06:13:45+00:00 | A same-GUID source tx appeared later on Unichain with a 0.001 rsETH payload to a different recipient. | `E-SOURCE-001` |
| 2026-04-19T22:26:06+00:00 | Nonce 309 shows the sender remained active after the same-GUID tx. | `E-SOURCE-001` |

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

## 4. Money-flow reconstruction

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

### 4.2 Aave usage by wallet

| Wallet | Supplied rsETH | Borrow events WETH | Snapshot debt WETH | Health factor |
| --- | ---: | ---: | ---: | ---: |
| `0x1F4C1c2e610f089D6914c4448E6F21Cb0db3adeF` | 53,000 | 52,440.582665 | 52,440.604916 | 1.026969117 |
| `0x8d11AeAC74267DD5C56D371bf4AE1AFA174C2d49` | 400 | 393.916104 | 393.916104 | 1.031823612 |

### 4.3 Bridge-out reconstruction

| Wallet | Wallet outflow rsETH | Packet amount rsETH | Arrival tx | Ethereum tx |
| --- | ---: | ---: | --- | --- |
| `0x1b748b680373a1dd70a2319261328cab2a6f644c` | 8,000 | 8,000 | `2f813c536a4f4dae614ab136f4cc18c7efef74794561496c75c685905afa88fd` | `0xdde8945d6f5812ce2d68197e24fc1abcce84b6a37f3e65f4e8adc54d20d5b71f` |
| `0xe9e2f48bb0018276391aec240abb46e8c3cad181` | 4,500 | 4,500 | `319cb7ede5d10733d79e87d1e9fea43fc1661a7fdb3256d984da4097a019794a` | `0xb4572affd2f6c85bb5ca2839dfb6e0832568ac2750ebb312d461fd40537d8a00` |
| `0xeba786c9517a4823a5cfd9c72e4e80bf8168129b` | 12,573.795186 | 12,573.795185 | `4b2b98d5699d3bc2069b249ef240703f788cb6574f8c1a46daee1df20db85f23` | `0x7497fe1116e9200f5b356191f95e571de90e7410649a9641f71213c3abbb6cdb` |
| `0xbb6a6006eb71205e977eceb19fcad1c8d631c787` | 770 | 770 | `ad0c1829b7b4b33ca705a144f8a859d0e127f4aab11a9e4b2467fffbea70e06e` | `0x46a3d80d6027c5c03098549140cb067f39eb0e806a0aac9858a4aba45b72a045` |
| `0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc` | 9,299 | 9,299 | `12739d9340198de496ea3957830e8758a7bf50a270e2e856939aa77c286f1782` | `0x74e00914e0356491b46cba832bfddfbedf65fba6c4efb5cc8cf9c89e28b7ce85` |
| `0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49` | 4,600 | 4,600 | `e7f7178eb1821ed7a1924176a1901cdaed700d169ff33b2d4207c61c8fd7d5dd` | `0x5006bf68c52eac43da4138d834f7df9db6f6948d63e403c7005f17817b84c68e` |

### 4.4 ETH consolidation

| From wallet | ETH | Tx hash |
| --- | ---: | --- |
| `0x1f4c1c2e610f089d6914c4448e6f21cb0db3adef` | 52,440.676111 | `0xe21c3603917d55641267b12b9a4539e6fa48f2b5b40f7afb50c0e6d46ce4d7f6` |
| `0xeba786c9517a4823a5cfd9c72e4e80bf8168129b` | 16,731.231215 | `0x868e114e1ce7020fdbbd81a055ab15ee80d435a015d74df8a4aad83865c00bcb` |
| `0xbb6a6006eb71205e977eceb19fcad1c8d631c787` | 5,580.29 | `0x1f879cad6a610f4bef1bbbb993f79235388c5712d04aec6d9c876ce1d0814298` |
| `0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc` | 554.4 | `0x09b0345be434466a2a2062a79805b901f7953c69370be47767f58f3cb4e56ae3` |
| `0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49` | 394.011405 | `0x39c062498d6e9ffe09d308f3951d3c3abeb3d5faff878e8f73799921317271e1` |
| `0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc` | 0.138692 | `0xb3b28edc5d13269470384155315017370c45f33109b3cd9b26423a3e3b3608a5` |

### 4.5 Confirmed swap

| Wallet | Token | Amount | Tx hash |
| --- | --- | ---: | --- |
| `0xeba786c9517a4823a5cfd9c72e4e80bf8168129b` | `wstETH` | 3,905.849046 | `0x256117bc7e4f947766bdc8d8f607bc41adbf8989aa701dbd7c80e0065a424143` |

### 4.6 Flow-logic controls enforced by the pipeline

The canonical flow stage applied conservative clustering rules:

- A first-hop wallet joins the cluster only if it directly received non-zero rsETH from the exploit root.
- The shared consolidation wallet joins only because first-hop wallets directly sent it native ETH.
- A bridge-out edge is recorded only if the Ethereum receipt includes both the token transfer and a LayerZero `PacketSent` log.

That matters because it reduces false positives in the flow graph. The cluster reconstruction is specific, not speculative.

**Conclusion:** the reconstructed attacker path is now concrete: seven first hops, two Aave collateral accounts, six bridge-outs, one confirmed swap, and one shared ETH consolidation wallet.  
**Status:** confirmed_on_chain  
Evidence: `E-FLOW-001`, `E-FLOW-002`, `E-LEND-001`

---

## 5. Aave exposure and shortfall math

### 5.1 Snapshot inputs

- Snapshot block: `24908370`
- Oracle prices:
  - `rsETH = 2,529.33971105 USD`
  - `WETH = 2,364.73 USD`
- Liquidation bonus: `10750 bps` → multiplier `1.075`
- Health-factor validation passed: `true`

### 5.2 Formula used by the canonical analyzer

```text
recoverable_collateral_value_usd = collateral_value_usd * recovery_factor / liquidation_bonus_multiplier
projected_shortfall_usd = max(0, debt_value_usd - recoverable_collateral_value_usd)
```

The idea is simple:
- start with collateral value,
- haircut it by a scenario-specific recovery factor,
- divide by liquidation bonus,
- compare what remains to debt.

### 5.3 Scenario matrix

| Scenario | Recoverable collateral USD | Projected shortfall USD |
| --- | ---: | ---: |
| `native_mainnet_full` | $125,643,479.60 | $0.00 |
| `bridge_claim_full` | $125,643,479.60 | $0.00 |
| `bridge_claim_50pct` | $62,821,739.80 | $62,117,637.09 |
| `bridge_claim_zero` | $0.00 | $124,939,376.89 |
| `partial_recap` | $94,232,609.70 | $30,706,767.19 |

### 5.4 Interpretation

This table answers a central dispute in the market:

- If full recovery / honorability is preserved, the Aave shortfall closes.
- If only half the bridge claim value is economically recoverable, the hole is already around **$62.12M**.
- If the bridge-claim layer fully fails, the modeled hole is around **$124.94M**.

So the right question is not simply “Did Aave lose money?”  
The right question is: **How much of the rsETH posted into Aave is still economically recoverable, and by whom?**

That is why Aave lenders were the immediate shock absorbers, but not necessarily the final permanent loss-bearers.

**Conclusion:** Aave’s realized long-term loss is a function of bridge-claim recovery, not just of the initial borrow amount.  
**Status:** confirmed_on_chain (model); strong_inference (ultimate loss bearer)  
Evidence: `E-LEND-001`

---

## 6. Public statements versus the on-chain evidence

This section is important because public narratives diverged quickly.

| Public claim | Source | On-chain alignment | Assessment |
| --- | --- | --- | --- |
| “Aave was not exploited; the issue is scoped to rsETH.” | Aave governance thread and Aave updates. `[P1]`, `[P2]` | Strongly aligned. The exploit starts at Kelp’s adapter release and later hits Aave as collateral usage. | **Supported.** |
| “Ethereum mainnet rsETH is fully backed.” | Aave update. `[P2]` | Consistent with scenario modeling where full claim honorability implies zero Aave shortfall. | **Plausible and currently aligned.** |
| “Kelp paused rsETH contracts across mainnet and several L2s.” | Kelp statement. `[P3]` | Not an on-chain exploit proof, but consistent with observed containment behavior and later failed further drain attempts reported elsewhere. | **Supported as public response.** |
| “LayerZero’s DVN / downstream RPC infrastructure was targeted and steered to malicious nodes.” | LayerZero incident note, relayed by multiple outlets. `[P4]` | Not independently provable from the current on-chain artifact set alone. | **Useful public explanation, but still needs off-chain logs for full independent confirmation.** |
| “The incident was caused by Kelp’s 1/1 DVN configuration.” | LayerZero incident note. `[P4]` | Strongly aligned with route matrix showing `1 required / 0 optional` on relevant routes. | **Supported as a major enabling condition.** |
| “No other assets or applications were affected / there is no systemic risk.” | LayerZero incident note. `[P4]` | The current forensic set only proves the Kelp route failed; it does not audit every other route in the ecosystem. | **Not disproven, but not independently established. Risk review should remain open.** |

### 6.1 Why LayerZero’s accountability defense is incomplete

LayerZero’s strongest public defense is: “this was Kelp’s 1/1 configuration, not a LayerZero core-protocol bug.”

The problem is that the same public note also says:
- the DVN’s downstream RPC infrastructure was compromised,
- malicious nodes influenced verifier behavior,
- and this enabled forged cross-chain acceptance.

So if users relied on LayerZero’s verification path to decide whether a packet was real, then LayerZero is still part of the trusted system that failed from a user-risk perspective.

The most precise statement is:

> The current evidence does not show a bug in the immutable LayerZero Endpoint contracts.  
> But the current evidence plus LayerZero’s own note do point to a failure in the broader LayerZero-operated verification stack that users and integrators relied on.

That is why the right accountability answer is not “Kelp only” and not “LayerZero only.” It is **shared exploit-layer responsibility**.

---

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
   Continue from the shared consolidation wallet and any bridge destinations to measure laundering progress and potential recoverability.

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
7. Will Aave, or any other downstream protocol, absorb residual losses, or will Kelp / counterparties fully recapitalize affected claims?

These are not minor details. They are the difference between “contained incident” and “multi-stage systemic repricing.”

---

## 11. Final technical conclusion

The canonical forensic evidence already proves the central mechanical story:

- one inbound LayerZero message hit Kelp’s Ethereum rsETH adapter,
- the adapter released **116,500 canonical rsETH**,
- the attacker split and monetized those tokens,
- Aave became the main downstream venue used to extract WETH,
- and the relevant Kelp routes were configured as **single-DVN red corridors**.

The best current synthesis is that this was **not** an Aave smart-contract exploit. It was a **bridge-verification / lockbox-release exploit** that became an Aave lender-loss problem.

The public LayerZero note adds an important operational explanation — DVN / RPC compromise and malicious failover steering — but the on-chain artifact set does not independently close that final root-cause loop without off-chain logs. That matters because accountability should be assigned carefully: Kelp’s 1/1 route shape is clearly implicated, but LayerZero’s attempt to position itself as outside the failure is too narrow if its verification stack was the path that accepted the forged packet.

The broadest technical lesson is the one agents should carry forward:

> **On omnichain systems, nominal verifier count is not enough.  
> The real security variable is route-specific effective threshold: the number of truly independent failure domains that must be compromised to push a false packet through.**

Until that metric is measured route by route, the incident should be treated as **open from a systemic-risk perspective**, even if the direct exploit transaction itself is now well understood.

---

## Appendix A — artifact index with paths and evidence IDs

| Evidence ID | Path | Purpose |
| --- | --- | --- |
| `E-PACKET-001` | `artifacts/packet/exploit_decode.json` | Decoded Ethereum exploit receive, event table, and adapter reconciliation. |
| `E-PACKET-002` | `artifacts/packet/canonical_packet.json` | Canonical packet row used for report top-line facts. |
| `E-SOURCE-001` | `artifacts/packet/source_validation.json` | Unichain source search, comparison matrix, and nonce neighborhood. |
| `E-ROUTE-001` | `artifacts/routes/route_matrix.json` | Directional route security matrix with DVNs, libraries, executor, and risk class. |
| `E-ROUTE-002` | `artifacts/routes/config_changes.json` | Focused peer and ownership window scan plus endpoint scan limitation notes. |
| `E-FLOW-001` | `artifacts/flows/flow_edges.json` | Canonical attacker flow edges, including Aave, bridge, swap, and consolidation paths. |
| `E-FLOW-002` | `artifacts/flows/cluster_summary.json` | Cluster rules and totals used in the readable narrative. |
| `E-LEND-001` | `artifacts/lending/scenario_exposures.json` | Snapshot wallet states, health-factor validation, and scenario shortfall math. |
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

- **[P1] Aave governance incident thread (freeze and scoping):**  
  *rsETH incident — 2026-04-18*  
  <https://governance.aave.com/t/rseth-incident-2026-04-18/24481>

- **[P2] Aave update on X (mainnet fully backed; rsETH frozen; WETH reserves remain frozen):**  
  *Aave status update*  
  <https://x.com/aave/status/2045944827510939696>

- **[P3] KelpDAO incident statement on X (paused rsETH contracts; investigating with LayerZero, Unichain, auditors, and security experts):**  
  *KelpDAO status update*  
  <https://x.com/KelpDAO/status/2045595819035046148>

- **[P4] LayerZero incident statement on X and contemporaneous relays (DVN / RPC poisoning, DDoS steering, 1/1 route blame, migration away from 1/1):**  
  *LayerZero incident note*  
  <https://x.com/LayerZero_Core/status/2046081551574983137>  
  Secondary summaries used where X parsing was limited:  
  <https://cryptobriefing.com/kelpdao-exploit-layers-of-compromise/>  
  <https://www.techflowpost.com/en-US/newsletter/120308>

- **[P5] LayerZero protocol architecture docs (configuration per channel, DVNs, workers, verification/execution separation):**  
  *LayerZero Protocol Architecture*  
  <https://docs.layerzero.network/v2/concepts/layerzero-protocol-architecture>

- **[P6] LayerZero OApp / OFT docs (send and receive config, requiredDVNCount examples, OFTAdapter lock/unlock behavior):**  
  *LayerZero V2 OApp Quickstart*  
  <https://docs.layerzero.network/v2/developers/evm/oapp/overview>  
  *LayerZero V2 OFT Quickstart*  
  <https://docs.layerzero.network/v2/developers/evm/oft/quickstart>

- **[P7] CoinDesk market follow-up (Aave borrowing spike after the exploit):**  
  *A $300M borrowing spike on Aave signals liquidity crunch after exploit*  
  <https://www.coindesk.com/markets/2026/04/20/a-usd300m-borrowing-spike-on-aave-signals-liquidity-crunch-after-exploit>

---

## Appendix C — baseline conclusions for agents

If an agent system needs machine-friendly top-line conclusions to seed additional workflows, the correct starting assumptions are:

1. **Exploit origin:** bridge-verification path, not Aave contract bug.
2. **Destination proof:** fully confirmed on Ethereum.
3. **Source proof:** later same-GUID artifact exists but is economically invalid as a clean source explanation.
4. **Route shape:** relevant Kelp directions are `1 required / 0 optional`, i.e. red.
5. **Main economic amplifier:** Aave collateralization and WETH borrowing.
6. **Immediate shock absorbers:** Aave lenders and bridge-claim dependent holders.
7. **Main unresolved variable:** recovery / honorability of bridge claims.
8. **Accountability model:** attacker direct; Kelp primary application-layer owner; LayerZero materially implicated verification-stack operator; Aave downstream amplifier.
9. **Systemic lesson:** nominal DVN count is insufficient; effective threshold must be audited.
10. **Primary next tasks:** off-chain log acquisition, endpoint-global history backfill, route census, dependency mapping, and continued fund tracing.

