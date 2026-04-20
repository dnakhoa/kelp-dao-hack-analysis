# Kelp rsETH / LayerZero / Aave Forensic Incident Report

Generated: 2026-04-20T17:10:43+00:00  
Method: canonical regenerated artifacts only  
Status note: the authoritative source-message status is `source_event_present_but_economically_invalid`. This report avoids stronger root-cause wording where the public on-chain evidence still leaves a gap.

## Part I. Explanation and Evidence

### Executive Summary

On **2026-04-18 17:35:35 UTC**, Ethereum tx `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222` called LayerZero `EndpointV2.lzReceive` and released **116,500 canonical rsETH** from Kelp's Ethereum adapter `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` to attacker root `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b`. The adapter's balance dropped from **116,723.5206355 rsETH** to **223.5206355 rsETH**, and the ERC20 transfer log matches the same amount. This was a real lockbox release on Ethereum, not just a notional message decode.  
Evidence: E-PACKET-001, E-PACKET-002

The most important correction to the earlier deep-dive narrative is on the source side. The canonical source search now finds a real Unichain tx with the same GUID and nonce, but it appears **12h 38m 10s after** the Ethereum exploit and carries only **0.001 rsETH** to a different recipient. That combination makes the authoritative status `source_event_present_but_economically_invalid`. In other words, the current artifact set does **not** support the simpler story that no source-side event existed at all, but it also does **not** validate the exploit delivery as a legitimate source-chain send.  
Evidence: E-SOURCE-001, E-PACKET-002

The route-security proof is still severe. The relevant Ethereum and Unichain directions both resolve to **red** because each currently shows **1 required DVN, 0 optional DVNs, and 42 confirmations**. That route shape helps explain how a single acceptance failure could move directly into a lockbox release. Downstream, Aave turned the bridge failure into lender exposure when the attacker posted **53,400 rsETH** as collateral and borrowed **52,834.498769 WETH** through five borrow events.  
Evidence: E-ROUTE-001, E-FLOW-001, E-FLOW-002, E-LEND-001

### Timeline

| UTC timestamp | Event | Evidence |
| --- | --- | --- |
| 2026-04-18T17:35:35+00:00 | Ethereum EndpointV2 accepted the exploit message and released 116,500 rsETH to the attacker root. | E-PACKET-001 |
| 2026-04-18T17:37:23+00:00 to 2026-04-18T17:41:59+00:00 | The attacker split the released rsETH across seven first-hop wallets. | E-FLOW-001 |
| 2026-04-18T17:38:47+00:00 to 2026-04-18T17:50:23+00:00 | Two first-hop wallets supplied 53,400 rsETH to Aave V3 Ethereum. | E-FLOW-001, E-LEND-001 |
| 2026-04-18T17:40:11+00:00 to 2026-04-18T17:52:47+00:00 | Those wallets borrowed 52,834.498769 WETH in five borrow events. | E-FLOW-001 |
| 2026-04-18T17:42:23+00:00 to 2026-04-18T18:04:23+00:00 | Six bridge-out transactions moved 39,742.795185625677 rsETH out of the first-hop wallets. | E-FLOW-001, E-FLOW-002 |
| 2026-04-18T17:44:47+00:00 to 2026-04-18T19:20:11+00:00 | 75,700.74742353575 ETH was consolidated into the shared post-borrow wallet. | E-FLOW-001, E-FLOW-002 |
| 2026-04-18T18:07:47+00:00 | One confirmed MetaSwap transaction exchanged 3,905.849046033 wstETH. | E-FLOW-001 |
| 2026-04-19T06:13:45+00:00 | A same-GUID source tx appeared later on Unichain with a 0.001 rsETH payload to a different recipient. | E-SOURCE-001 |
| 2026-04-19T22:26:06+00:00 | Nonce 309 shows the sender remained active after the same-GUID tx. | E-SOURCE-001 |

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

| Wallet | rsETH | Tx hash |
| --- | --- | --- |
| 0x1f4c1c2e610f089d6914c4448e6f21cb0db3adef | 53,000 | e381248517921e5a576fd915e6c7b93f7ab10f3d323ea89730b28fe91d84e70a |
| 0xeba786c9517a4823a5cfd9c72e4e80bf8168129b | 30,000 | 95fa2f737aa3f22c182dc86898ac63853ce3c6ddc802ced97a635eb8474d19ed |
| 0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc | 10,000 | 2acb453e79dd29844ecbd268ea70ba61c6e309767660e326c035f5121a8156bd |
| 0x1b748b680373a1dd70a2319261328cab2a6f644c | 8,000 | e8748b75e9156de25b5b5225bf0d274bf31af8a3e7bdc7a14e847b42b00ce3b3 |
| 0xbb6a6006eb71205e977eceb19fcad1c8d631c787 | 6,000 | c86fbb4c275eaa36b9ae3d6202c31c6a7609c428691cd4c039737ce2811e8d26 |
| 0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49 | 5,000 | 373dfc8aa9c4e4fd365a24bdf36cfb23f1770086d2568b85dcfd05467c890f23 |
| 0xe9e2f48bb0018276391aec240abb46e8c3cad181 | 4,500 | 684ccb28d1a9fd7db9c21f3bdf92691c124c17858edd45ad37e07bfd7c26cd2f |

From there, the attacker used three main value paths. First, **53,400 rsETH** entered Aave and supported **52,834.498769 WETH** of borrow events. Second, six Ethereum bridge-out transactions moved **39,742.795185625677 rsETH** out of first-hop wallets, while the corresponding LayerZero packet amounts summed to **39,742.795185 rsETH**. The difference is sub-shared-decimal dust, not a contradiction. Third, **75,700.74742353575 ETH** was consolidated into the shared wallet, which is the clearest post-borrow aggregation point in the regenerated flow graph.  
Evidence: E-FLOW-001, E-FLOW-002, E-LEND-001

### Who Is Exposed / Who Likely Bears Loss

At snapshot block **24908370**, the two attacker-controlled Aave accounts held **53,400.00000000087 rsETH** of collateral against **52,834.52102047175 WETH** of variable debt, with health factors still just above 1.0 because the collateral had not yet been haircut in the scenario model. Under `native_mainnet_full` and `bridge_claim_full`, modeled projected shortfall is **$0.00**. Under `bridge_claim_50pct`, projected shortfall rises to **$62,117,637.09**. Under `bridge_claim_zero`, it reaches **$124,939,376.89**. Under `partial_recap`, it lands at **$30,706,767.19**.  
Evidence: E-LEND-001

The strongest evidence-backed exposure statement is therefore: **Aave lenders were the immediate balance-sheet shock absorber, while final loss allocation still depends on how bridge claims are honored.** If native mainnet backing is honored in full, the modeled Aave shortfall closes. If the affected bridge inventory is not made whole, the loss concentrates in the downstream lender stack and any holders relying on bridged recoverability.  
Evidence: E-LEND-001, E-FLOW-001  
Confidence: strong_inference

### Responsibility Map

| Actor | Evidence-backed role | Confidence |
| --- | --- | --- |
| Attacker cluster | Executed the exploit receive, seven-wallet split, Aave collateralization, WETH borrows, Arbitrum bridge-outs, and ETH consolidation. | confirmed |
| Kelp rsETH route owners | Owned the local OApps, peer mappings, and the single-required-DVN route shape visible in the canonical route matrix. | confirmed |
| LayerZero verification path | Accepted the exploit delivery on a red corridor; the on-chain artifacts do not explain the later same-GUID Unichain mismatch without off-chain logs. | strong_inference |
| Aave V3 Ethereum | Did not originate the exploit, but supplied the borrow surface that converted released rsETH into good assets. | strong_inference |

Evidence: E-ROUTE-001, E-FLOW-001, E-LEND-001

### Open Questions

- Why does a same-GUID Unichain tx appear **after** the Ethereum exploit with a different recipient and amount?
- Was the later Unichain tx a replay, a delayed emission, or a distinct operational artifact that reused the same GUID?
- Are there verifier-worker, DVN, executor, or operator-side logs that can explain why the Ethereum destination accepted the exploit delivery before the later same-GUID Unichain tx exists on chain?
- How will Kelp, bridge counterparties, and downstream protocols allocate recovery between native mainnet rsETH and bridged rsETH claimants?
- Would a broader endpoint-global event scan uncover delegate, library, or ULN changes outside the focused window that matter for this incident?

Evidence: E-SOURCE-001, E-ROUTE-002  
Confidence: open


## Part II. Forensic Technical Appendix

### Exact Exploit Tx Decode And Event Reconciliation

| Field | Value |
| --- | --- |
| Ethereum tx hash | 0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222 |
| Block / UTC | 24908285 / 2026-04-18T17:35:35+00:00 |
| Endpoint | 0x1a44076050125825900e736c501f859c50fE728c |
| Origin src_eid / src_chain | 30320 / Unichain |
| Origin sender | 0xc3eacf0612346366db554c991d7858716db09f58 |
| Origin nonce | 308 |
| Receiver | 0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3 |
| GUID | 0x3f4510d855cf3a805fec59daafae640d290749b7bf1e5450f91b5fb0018b3b4e |
| Payload recipient | 0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b |
| Payload amount raw | 116500000000 |
| Payload amount display | 116,500 rsETH |
| Adapter balance before | 116,723.520635 rsETH |
| Adapter balance after | 223.520635 rsETH |
| Adapter balance delta | -116,500 rsETH |
| Transfer sum | 116,500 rsETH |

| Log index | Emitter | Event | Details |
| --- | --- | --- | --- |
| 0 | 0xA1290d69c65A6Fe4DF752f95823fae25cB99e5A7 | Transfer | from=0x85d456b2dff1fd8245387c0bfb64dfb700e98ef3, to=0x8b1b6c9a6db1304000412dd21ae6a70a82d60d3b, amount=116,500 rsETH |
| 1 | 0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3 | OFTReceived | - |
| 2 | 0x1a44076050125825900e736c501f859c50fE728c | PacketDelivered | - |

Conclusion: The Ethereum exploit execution is fully reconciled: one inbound message decode, one lockbox transfer, and a 116,500 rsETH adapter balance drop all line up in the same receipt.
Evidence: E-PACKET-001, E-PACKET-002
Confidence: confirmed

### Source-Chain Validation Workflow And Result

Validation workflow:

1. Search Unichain logs for `OFTSent` rows keyed by the exploit GUID.
2. Build a source-packet object from the matching tx by decoding `PacketSent` and `OFTSent`.
3. Compare GUID, nonce, sender, receiver, payload hash, payload recipient, payload amount, packet ordering, and economic debit.
4. Classify the result as `valid_source_event_present`, `source_event_missing`, `source_event_present_but_economically_invalid`, or `insufficient_evidence`.

| Comparison | Result |
| --- | --- |
| GUID match | true |
| Nonce match | true |
| Sender match | true |
| Receiver match | true |
| Payload hash match | false |
| Payload recipient match | false |
| Payload amount match | false |
| Source precedes destination | false |
| Economic debit match | false |
| Time delta | 45490 seconds |

| Source field | Value |
| --- | --- |
| Status | source_event_present_but_economically_invalid |
| Source tx hash | 0x28fa5d1cc4ebcd87e8a15336636841e93d94bb9b9f4e5f76469c07ee49d4e4ea |
| Source block / UTC | 45830866 / 2026-04-19T06:13:45+00:00 |
| GUID | 0x3f4510d855cf3a805fec59daafae640d290749b7bf1e5450f91b5fb0018b3b4e |
| Nonce | 308 |
| Payload recipient | 0xf5445c0e1b54ce6f6be135ccbef3fb0d77c6241b |
| Payload amount | 0.001 rsETH |
| Economic debit | 0.001 rsETH |
| Ethereum exploit delta | 12h 38m 10s later |

Conclusion: A same-GUID source event exists on Unichain, but it is later, smaller, and semantically different from the exploit delivery, so the only supported classification is source_event_present_but_economically_invalid.
Evidence: E-SOURCE-001, E-PACKET-002
Confidence: confirmed
Remaining gap: Explaining the ordering mismatch requires off-chain worker or operator logs.

### Full Kelp Route-Security Proof

| Direction | Local OApp | Remote peer | Required / optional DVNs | Confirmations | Executor | Risk |
| --- | --- | --- | --- | --- | --- | --- |
| Ethereum->Arbitrum | 0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3 | 0x4186bfc76e2e237523cbc30fd220fe055156b41f | 1 / 0 | 42 | 0x173272739bd7aa6e4e214714048a9fe699453059 | red |
| Ethereum->Unichain | 0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3 | 0xc3eacf0612346366db554c991d7858716db09f58 | 1 / 0 | 42 | 0x173272739bd7aa6e4e214714048a9fe699453059 | red |
| Unichain->Ethereum | 0xc3eACf0612346366Db554C991D7858716db09f58 | 0x85d456b2dff1fd8245387c0bfb64dfb700e98ef3 | 1 / 0 | 42 | 0x4208d6e27538189bb48e603d6123a94b8abe0a0b | red |

Key route facts:

- `30320` resolves to **Unichain**, not Sei.
- The exploit corridor is `Unichain -> Ethereum`, with local OApp `0xc3eACf0612346366Db554C991D7858716db09f58` on Unichain and remote peer `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` on Ethereum.
- The reverse maintenance corridor `Ethereum -> Unichain` is also red and uses one required DVN with no optional DVNs.
- The same red pattern appears on the observed `Ethereum -> Arbitrum` route as well.

Conclusion: The canonical route matrix proves the relevant Kelp rsETH directions are all single-required-DVN routes with no optional fallback, which deterministically classifies them as red.
Evidence: E-ROUTE-001
Confidence: confirmed

### Config-Change Analysis

Focused exploit-window rows:

| Chain | Target | Event | Block | Tx hash | Timestamp UTC |
| --- | --- | --- | --- | --- | --- |
| Ethereum | 0x1a44076050125825900e736c501f859c50fE728c | EndpointWindowNote | 24888285 | - | - |
| Unichain | 0x6F475642a6e85809B1c36Fa62763669b1b48DD5B | EndpointWindowNote | 45810866 | - | - |

Interpretation:

- The collector found no ownership or peer changes on the two incident OApps inside the focused exploit windows.
- The endpoint rows are explicit limitation notes, not historical change events.
- Historical endpoint-global delegate, library, and ULN event scans were intentionally not expanded into the canonical fast pipeline because those endpoint contracts emit very high-volume global events.

Conclusion: No OApp-level peer or ownership change was found in the focused exploit windows, but the endpoint-global change history is still an open perimeter rather than a closed proof of no change.
Evidence: E-ROUTE-002
Confidence: confirmed
Remaining gap: An exhaustive endpoint-global event backfill would be needed to fully close delegate and library history.

### Attacker Cluster And Flow-Edge Reconstruction

First-hop rsETH distribution:

| Wallet | rsETH | Tx hash |
| --- | --- | --- |
| 0x1f4c1c2e610f089d6914c4448e6f21cb0db3adef | 53,000 | e381248517921e5a576fd915e6c7b93f7ab10f3d323ea89730b28fe91d84e70a |
| 0xeba786c9517a4823a5cfd9c72e4e80bf8168129b | 30,000 | 95fa2f737aa3f22c182dc86898ac63853ce3c6ddc802ced97a635eb8474d19ed |
| 0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc | 10,000 | 2acb453e79dd29844ecbd268ea70ba61c6e309767660e326c035f5121a8156bd |
| 0x1b748b680373a1dd70a2319261328cab2a6f644c | 8,000 | e8748b75e9156de25b5b5225bf0d274bf31af8a3e7bdc7a14e847b42b00ce3b3 |
| 0xbb6a6006eb71205e977eceb19fcad1c8d631c787 | 6,000 | c86fbb4c275eaa36b9ae3d6202c31c6a7609c428691cd4c039737ce2811e8d26 |
| 0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49 | 5,000 | 373dfc8aa9c4e4fd365a24bdf36cfb23f1770086d2568b85dcfd05467c890f23 |
| 0xe9e2f48bb0018276391aec240abb46e8c3cad181 | 4,500 | 684ccb28d1a9fd7db9c21f3bdf92691c124c17858edd45ad37e07bfd7c26cd2f |

Aave usage by wallet:

| Wallet | Supplied rsETH | Borrow events WETH | Snapshot debt WETH | Health factor |
| --- | --- | --- | --- | --- |
| 0x1F4C1c2e610f089D6914c4448E6F21Cb0db3adeF | 53,000 | 52,440.582665 | 52,440.604916 | 1.026969117 |
| 0x8d11AeAC74267DD5C56D371bf4AE1AFA174C2d49 | 400 | 393.916104 | 393.916104 | 1.031823612 |

Bridge-out reconstruction:

| Wallet | Wallet outflow rsETH | Packet amount rsETH | Arrival tx | Ethereum tx |
| --- | --- | --- | --- | --- |
| 0x1b748b680373a1dd70a2319261328cab2a6f644c | 8,000 | 8,000 | 2f813c536a4f4dae614ab136f4cc18c7efef74794561496c75c685905afa88fd | 0xdde8945d6f5812ce2d68197e24fc1abcce84b6a37f3e65f4e8adc54d20d5b71f |
| 0xe9e2f48bb0018276391aec240abb46e8c3cad181 | 4,500 | 4,500 | 319cb7ede5d10733d79e87d1e9fea43fc1661a7fdb3256d984da4097a019794a | 0xb4572affd2f6c85bb5ca2839dfb6e0832568ac2750ebb312d461fd40537d8a00 |
| 0xeba786c9517a4823a5cfd9c72e4e80bf8168129b | 12,573.795186 | 12,573.795185 | 4b2b98d5699d3bc2069b249ef240703f788cb6574f8c1a46daee1df20db85f23 | 0x7497fe1116e9200f5b356191f95e571de90e7410649a9641f71213c3abbb6cdb |
| 0xbb6a6006eb71205e977eceb19fcad1c8d631c787 | 770 | 770 | ad0c1829b7b4b33ca705a144f8a859d0e127f4aab11a9e4b2467fffbea70e06e | 0x46a3d80d6027c5c03098549140cb067f39eb0e806a0aac9858a4aba45b72a045 |
| 0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc | 9,299 | 9,299 | 12739d9340198de496ea3957830e8758a7bf50a270e2e856939aa77c286f1782 | 0x74e00914e0356491b46cba832bfddfbedf65fba6c4efb5cc8cf9c89e28b7ce85 |
| 0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49 | 4,600 | 4,600 | e7f7178eb1821ed7a1924176a1901cdaed700d169ff33b2d4207c61c8fd7d5dd | 0x5006bf68c52eac43da4138d834f7df9db6f6948d63e403c7005f17817b84c68e |

ETH consolidation:

| From wallet | ETH | Tx hash |
| --- | --- | --- |
| 0x1f4c1c2e610f089d6914c4448e6f21cb0db3adef | 52,440.676111 | 0xe21c3603917d55641267b12b9a4539e6fa48f2b5b40f7afb50c0e6d46ce4d7f6 |
| 0xeba786c9517a4823a5cfd9c72e4e80bf8168129b | 16,731.231215 | 0x868e114e1ce7020fdbbd81a055ab15ee80d435a015d74df8a4aad83865c00bcb |
| 0xbb6a6006eb71205e977eceb19fcad1c8d631c787 | 5,580.29 | 0x1f879cad6a610f4bef1bbbb993f79235388c5712d04aec6d9c876ce1d0814298 |
| 0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc | 554.4 | 0x09b0345be434466a2a2062a79805b901f7953c69370be47767f58f3cb4e56ae3 |
| 0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49 | 394.011405 | 0x39c062498d6e9ffe09d308f3951d3c3abeb3d5faff878e8f73799921317271e1 |
| 0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc | 0.138692 | 0xb3b28edc5d13269470384155315017370c45f33109b3cd9b26423a3e3b3608a5 |

Confirmed swap:

| Wallet | Token | Amount | Tx hash |
| --- | --- | --- | --- |
| 0xeba786c9517a4823a5cfd9c72e4e80bf8168129b | wstETH | 3,905.849046 | 0x256117bc7e4f947766bdc8d8f607bc41adbf8989aa701dbd7c80e0065a424143 |

Cluster rules enforced by the canonical flow stage:

- A first-hop wallet joins the attacker cluster only if it received a non-zero rsETH transfer directly from the exploit root.
- The consolidation wallet joins only because first-hop wallets sent it native ETH directly.
- A bridge-out edge is recorded only when the Ethereum receipt contains both the token transfer out of the first-hop wallet and a LayerZero `PacketSent` log.

Conclusion: The reconstructed attacker path is now specific: seven first hops, two Aave collateral accounts, six bridge-outs, one confirmed swap, and one shared ETH consolidation wallet.
Evidence: E-FLOW-001, E-FLOW-002, E-LEND-001
Confidence: confirmed

### Aave Reserve And Shortfall Math

Snapshot reserve inputs:

- Snapshot block: `24908370`
- Oracle prices: rsETH = `2,529.33971105 USD`, WETH = `2,364.73 USD`
- Liquidation bonus: `10750 bps` -> multiplier `1.075`
- Health-factor validation passed: `true`

Shortfall formula used by the canonical analyzer:

```text
recoverable_collateral_value_usd = collateral_value_usd * recovery_factor / liquidation_bonus_multiplier
projected_shortfall_usd = max(0, debt_value_usd - recoverable_collateral_value_usd)
```

Scenario matrix:

| Scenario | Recoverable collateral USD | Projected shortfall USD |
| --- | --- | --- |
| native_mainnet_full | $125,643,479.60 | $0.00 |
| bridge_claim_full | $125,643,479.60 | $0.00 |
| bridge_claim_50pct | $62,821,739.80 | $62,117,637.09 |
| bridge_claim_zero | $0.00 | $124,939,376.89 |
| partial_recap | $94,232,609.70 | $30,706,767.19 |

Conclusion: At the chosen snapshot, Aave has no modeled shortfall if full collateral value is honored, but the shortfall scales rapidly as bridge recovery falls: 50% recovery implies roughly $62.12M and zero recovery implies roughly $124.94M.
Evidence: E-LEND-001
Confidence: confirmed

### Selected Runnable Code Snippets And Formulas

Snippet source: `code/decoders/canonical_packet.py`

```python
def decode_lz_message(message: bytes, shared_decimals: int) -> dict[str, object]:
    return {
        "payload_to": "0x" + message[:32][-20:].hex(),
        "payload_amount_raw": int.from_bytes(message[32:40], "big"),
        "payload_amount_dec": int.from_bytes(message[32:40], "big") / (10**shared_decimals),
        "payload_hex": "0x" + message.hex(),
    }
```

Snippet source: `code/collectors/canonical_source_validation.py`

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

Snippet source: `code/collectors/canonical_routes.py`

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

Snippet source: `code/analyzers/canonical_flows.py`

```python
packet_amount_raw = int.from_bytes(message[32:40], "big")
packet_amount_ld_raw = packet_amount_raw * 10**12
if dst_eid == 30110:
    arrival_tx_hash, arrival_block = arbitrum_arrival_lookup(wallet, packet_amount_ld_raw)
```

Snippet source: `code/analyzers/canonical_lending.py`

```python
recomputed_hf = (
    (total_collateral_base / 1e8)
    * (current_liquidation_threshold / 10_000)
    / (total_debt_base / 1e8)
)
recoverable_collateral_value_usd = collateral_value_usd * recovery_factor / liquidation_bonus_multiplier
projected_shortfall_usd = max(0.0, debt_value_usd - recoverable_collateral_value_usd)
```

Conclusion: The selected snippets are enough to reproduce the report's key conclusions: packet decoding, source classification, red-route tagging, bridge arrival reconciliation, and Aave shortfall math.
Evidence: E-PACKET-001, E-SOURCE-001, E-ROUTE-001, E-FLOW-001, E-LEND-001
Confidence: confirmed

### Artifact Index With Paths And Evidence IDs

| Evidence ID | Path | Purpose |
| --- | --- | --- |
| E-PACKET-001 | artifacts/packet/exploit_decode.json | Decoded Ethereum exploit receive, event table, and adapter reconciliation. |
| E-PACKET-002 | artifacts/packet/canonical_packet.json | Canonical packet row used for report top-line facts. |
| E-SOURCE-001 | artifacts/packet/source_validation.json | Unichain source search, comparison matrix, and nonce neighborhood. |
| E-ROUTE-001 | artifacts/routes/route_matrix.json | Directional route security matrix with DVNs, libraries, executor, and risk class. |
| E-ROUTE-002 | artifacts/routes/config_changes.json | Focused peer and ownership window scan plus endpoint scan limitation notes. |
| E-FLOW-001 | artifacts/flows/flow_edges.json | Canonical attacker flow edges, including Aave, bridge, swap, and consolidation paths. |
| E-FLOW-002 | artifacts/flows/cluster_summary.json | Cluster rules and totals used in the readable narrative. |
| E-LEND-001 | artifacts/lending/scenario_exposures.json | Snapshot wallet states, health-factor validation, and scenario shortfall math. |
| E-TIME-001 | artifacts/timeline.csv | Machine-readable timeline assembled from canonical packet and flow artifacts. |
| E-CLAIM-001 | artifacts/claim_registry.jsonl | Claim registry for the report's top-line factual statements. |

Code paths most directly used in this report:

- `code/decoders/canonical_packet.py`
- `code/collectors/canonical_source_validation.py`
- `code/collectors/canonical_routes.py`
- `code/analyzers/canonical_flows.py`
- `code/analyzers/canonical_lending.py`
- `code/reporting/generate_incident_report.py`
- `code/reporting/report_qa.py`

Conclusion: The report is fully anchored to the canonical artifacts listed above, and the claim registry ties top-line statements back to those evidence IDs.
Evidence: E-PACKET-001, E-SOURCE-001, E-ROUTE-001, E-FLOW-001, E-LEND-001, E-TIME-001, E-CLAIM-001
Confidence: confirmed
