# How the KelpDAO Bridge Failure Became an Aave Crisis

## Part I — The Complete Story

### **What to know**

- This was **not an Aave code exploit**. The first confirmed break happened at Kelp's Ethereum bridge vault, which released approximately **116,500 rsETH** in a single transaction, causing the vault balance to crash from roughly **116,724 rsETH** to just **224 rsETH**.
- The attacker immediately used **Aave like a pawn shop**. About **53,400 rsETH** was posted as collateral in the initial wave, allowing them to borrow roughly **52,834 WETH** right away. The attacker then added more collateral over time, and the open position now stands at roughly **89,567 rsETH** collateral securing a debt of **82,656 WETH**.
- This remains a **live lending problem**. The attacker still maintains that open Aave position, and nearly **39,743 rsETH** was bridged onward across chains before the Arbitrum freeze took effect.
- The funds are **not** fully gone, but the picture is complicated. Approximately **75,701 ETH** remains in the attacker's Ethereum consolidation wallet (`0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc`). On Arbitrum, however, the Security Council took emergency action to freeze roughly **30,766 ETH**, which has been moved to the null address `0x0000000000000000000000000000000000000da0`.
- **Breaking Disclosure:** The Arbitrum funds were frozen by a **confidential 9-of-12 vote** [of the Security Council](https://x.com/griffgreen/status/2046473818164625819?s=46&t=FRRoHmAlM4x9Qsk7ETYLuA), not a public DAO vote. The Council temporarily upgraded the bridge contract to **impersonate the attacker's wallet** and forge a transaction in their name—a revelation that has infuriated users who now see L2 "decentralization" as a façade.
- **Most Recent:** After Arbitrum froze about **30,766 ETH**, the attacker split the remaining Ethereum stash into new wallets and has laundered about **45,000 ETH** via THOR Chain into BTC. Roughly **30,000 ETH** is left over and can be laundered soon using the same route.
- **Crucial Anomaly:** Our investigation reveals a significant discrepancy. The "receipt" meant to justify the Ethereum unlock appeared **12.5 hours late**, is valued at only **0.001 rsETH**, and points to a different actor. In plain English: **The paperwork does not match the withdrawal; something is off with the Ethereum network's ledger state.**
- Aave's own public report outlines two grim endgames. If losses are socialized across all rsETH, bad debt is **$123.7 million**. If isolated to bridged L2 rsETH, the hole grows to **$230.1 million**. The community is **furious** that [Aave's governance discussions](https://governance.aave.com/) appear to be steering toward socializing these losses rather than backstopping them.
- **The Blame Spiral:** [**LayerZero posted on X**](https://link/) it "would not take responsibility," asserting this was solely Kelp's faulty 1-of-1 configuration. **Kelp DAO fired back**, claiming the configuration was set following **LayerZero's explicit instruction**. Meanwhile, [**Aave's governance thread**](https://link/) suggests socializing the loss—a move that has infuriated a community that feels Aave was complicit in allowing the risky collateral in the first place.
- The market treated this as systemic risk. Aave's TVL plunged from **$26.4 billion** to **nearly $20 billion**. DeFi TVL dropped **$13 billion** in two days, and **over 15 protocols** paused LayerZero OFT routes to reassess exposure.

> *The easiest mistake is to call this an "Aave hack." Aave was where the damage became visible. It was **not** where the break began.*
> 

---

### How The Hack Happened

The first door that opened was Kelp’s Ethereum bridge vault. That vault was holding the real rsETH meant to back cross-chain copies.

Kelp’s Ethereum bridge vault is easiest to understand as a warehouse holding the real goods: it stored the real rsETH on Ethereum so that copies on other chains were supposed to be backed by something real.

- On **April 18**, that warehouse effectively handed over about **116,500 rsETH** to the attacker, and its balance crashed from about **116,724 rsETH** to about **224 rsETH** in the same transaction, which is the clearest hard proof of where the damage began.
- The access was gained due to a failure in LayerZero security feature called DVN, letting the hacker signed a fake transaction. Essentially, their DVN act like a door lock with fingerprint technology. The door lock got compromised, letting the thief to open Kelp DAO warehouse using a fake fingerprint.
- After getting those real assets, the attacker went to Aave, which in simple terms worked like a pawn shop or lender: they put up the stolen rsETH as if it were valuable property and borrowed out cash-like assets, in this case ETH.
- That is why Aave looked like the center of the crisis even though it was really the **second victim** and the place where the attacker turned the bridge failure into usable value.

Aave’s own report shows this was also very close to becoming even worse, because another packet for **40,000 rsETH** was reportedly verified too, but the transfer failed only because Kelp froze the destination in time.

### A Strange Ethereum Network Finding

The public narrative suggests a simple bridge verification. The on-chain reality is murkier (detailed in Part II).

We identified a "receipt" transaction that arrived **half a day late**, involved negligible value, and pointed to the **wrong address**. It is the equivalent of a warehouse losing a truckload of gold and producing a receipt for a paperclip. 

**The withdrawal happened, but the official explanation on Ethereum remains inconsistent. There might be something odd with the Ethereum network validation.**

---

### Where The Money Is Now

At first, the stolen funds looked like they disappeared into **seven wallets**. That was only the first stop. The attacker then used **Aave** to turn part of the stolen rsETH into spendable ETH and split the money across Ethereum and Arbitrum. 

- On Ethereum, the biggest stash first sat in `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` with about **75,701 ETH**.
- On Arbitrum, about **30,766 ETH** was later frozen after Arbitrum said its Security Council had stepped in, with the funds now sitting in `0x0000000000000000000000000000000000000da0` instead of the attacker’s original wallet. *(More detail, including the seizure transaction, is in Part II.)*
- By **April 21 (GMT+7)**, the story changed again. After the Arbitrum freeze, the attacker emptied the old Ethereum stash wallet and split the remaining ETH into new branches. The ETH has then been laundered using a THOR Chain exit route, and **about 45,000 ETH has been converted into BTC.**
- **Roughly 35,000 ETH remained** in multiple wallets, but can soon be laundered using the same exit route.

**We guess that after the Arbitrum action, the attacker is actively looking to exit his stolen funds, fearing another seizure will happen to his stolen ETH. THOR Chain BTC is the cleanest escape route for now.** 

THOR Chain is receiving comments from both sides for not seizing the hacker funds. They have [publicly stated that they’re fully decentralised](https://x.com/THORChain/status/2046680596525580328?s=20), following the BTC memo, and would not alter anything regarding policy or power.

### **Arbitrum’s Intervention: The Decentralization Paradox**

Arbitrum’s decision to freeze approximately 30,766 ETH linked to the exploit is, on the surface, a protective measure. It prevents the attacker from liquidating that portion of the stolen funds and, in theory, preserves value for potential recovery efforts. **However, characterizing this as a "necessary trade-off" misses the gravity of what just occurred.**

From our deeper analysis, Arbitrum's action was not a community vote. It was a **closed-door decision by 12 people**. Security Council member **Griff Green** [confirmed on X](https://x.com/griffgreen/status/2046473818164625819) that the process required **9-of-12 approval** and that *"the internal meeting processes are confidential."*

The method was even more revealing: the Council temporarily upgraded Arbitrum's core bridge contract to **impersonate the attacker's wallet**, moving funds without the private key. Let that sink in. 

This is fundamentally different from a smart contract "pause" or an asset freeze. This is the chain's governance saying: **"We can act as any address we want, whenever we want, if 9 people agree in a confidential meeting.**

If 12 people in a confidential meeting can forge a signature to stop a thief today, they can forge one to seize funds, silence a critic, or enforce a regulatory order tomorrow. **So, is Arbitrum really decentralized ?**

---

### Who Is Holding The Bill?

The theft started at Kelp's bridge, but the balance-sheet pain landed squarely on Aave. This has transformed the event from a pure security breach into a contentious governance battle over who gets left holding the empty bag.

Aave's internal risk report outlines two starkly different endgames for absorbing the bad debt:

1. **Scenario A (Socialized):** Losses are spread across all rsETH pools on all chains. Estimated cost to the Aave ecosystem: **$123.7 million**.
2. **Scenario B (Isolated):** Damage is concentrated almost entirely on bridged L2 rsETH holders, effectively punishing those who held the asset on networks like Arbitrum. The estimated cost balloons to **$230.1 million**.

The [Aave governance thread](https://governance.aave.com/) has become a pressure cooker. The community's fury is palpable, and the central grievance is simple: Aave's risk stewards and governance delegates approved rsETH as a collateral asset. They collected fees on every borrow that used it. Now, when the collateral turned out to be backed by a bridge with a catastrophic security failure, the proposal on the table is to socialise the loss among all depositors rather than drawing from the protocol's treasury or safety module.

The community's stance is crystallised in a single, angry refrain echoing through the forums: *"You were happy to take a cut when times were good. Now that times are bad, you hand the bill to us."* The outcome of this governance vote will set a precedent that could reshape how every DeFi protocol handles "collateral contamination" from bridge exploits for years to come.

---

### Who Needs to Take Responsibility? The Airbnb Analogy

The blame game between the three main parties is now a public spectacle, with each entity pointing fingers at the other two. To make sense of the liability chain, consider this analogy:

- **Aave** is the **Mansion Owner**. They own a valuable property, set the rules for who can enter, collect rent (borrowing fees), and allow the house to be filled with expensive furnishings (collateral).
- **Kelp DAO** is the **Property Manager**. They were entrusted with the keys to the front door and the responsibility of keeping the house secure.
- **LayerZero** is a s**ecurity company**. They designed, installed, and monitored the lock and alarm system on the front door.

**Here is exactly what broke:**

- **Kelp** configured the security with a **1-of-1 lock**. This is the digital equivalent of securing a bank vault with a single padlock from a hardware store. It created a single point of catastrophic failure.
- **LayerZero** [posted publicly on X](https://x.com/LayerZero_Labs) that it "would not take responsibility" for the breach, pinning the blame entirely on Kelp's decision to use that thin security model. However, **Kelp DAO immediately pushed back**, claiming the configuration was set according to **LayerZero's explicit instruction and documentation**. Complicating LayerZero's defence further: their own incident post-mortem quietly admits that the attackers poisoned the **RPC infrastructure used by the LayerZero Labs DVN (Decentralised Verifier Network)** and used DDoS attacks to force failover to compromised nodes.
- **Aave** then enters the picture. The mansion owner didn't just let the property manager and security company bicker. Aave had designed the interior layout of the house so that anyone who made it past the front door could immediately walk to the basement, pick up the most valuable furniture, and walk out with a loan against it. The protocol's risk parameters allowed rsETH to be used in recursive borrowing loops, amplifying the blast radius.

This is why the "Airbnb Analogy" matters. **No single party is blameless.** Kelp chose the weak lock. LayerZero's security infrastructure appears to have been compromised, and their instructions may have enabled the weak setup. And Aave's risk management failed to cap the exposure to a bridge-dependent asset. The wider ecosystem understood this distributed liability immediately. Within hours, **Ethena, Morpho, WBTC, and more than a dozen other protocols** [paused their LayerZero OFT routes](https://x.com/search?q=LayerZero%20OFT%20pause) to audit their own setups, fearing they were one compromised verifier away from the same fate.

---

### Why the Market Panicked

Users did not wait for a polished post-mortem or a governance vote. They voted with their wallets, and the verdict was swift and brutal.

- **Aave's Total Value Locked (TVL):** Plummeted from approximately **$26.4 billion** to **nearly $20 billion** in the immediate aftermath of the exploit. That is a **$6.4 billion** exodus in a matter of hours, a clear signal that depositors no longer felt safe parking assets in a protocol that had just been used as a liquidity off-ramp for a nine-figure heist.
- **Broader DeFi TVL:** The contagion spread beyond Aave. Data from DeFiLlama showed the total value locked across all decentralised finance protocols shed **more than $13 billion** over the following two days. This was not a localised Aave problem; it was a sector-wide flight to safety.

The market wasn't pricing this as a "weird rsETH token glitch." It was pricing a **systemic confidence shock**. 

The underlying fear driving the sell-off was simple: *If a bridge-backed asset can be compromised and then used to drain liquidity from the largest lending protocol in DeFi, what other collateral types are ticking time bombs?* Lenders pulled funds, borrowers repaid positions, and the entire ecosystem took a step back to reassess the hidden risks embedded in omnichain tokens and the verification networks that secure them.

---

### What Happens Next?

The Arbitrum freeze changes the immediate recovery calculus, but it does nothing to fix the structural decay that made this disaster possible.

- **Short-term (Governance Limbo):** The existence of the frozen 30,766 ETH on Arbitrum introduces a new, messy variable. While it reduces the theoretical "maximum loss," it also opens a complex governance and legal track. Who has a claim to those frozen funds? Victims of the Kelp bridge exploit? Aave depositors who suffered bad debt? Arbitrum's Security Council has stated the funds can only be moved by further governance action, which means this will likely become a protracted, multi-party negotiation involving lawyers, law enforcement, and token holders. The final bill will be smaller, but the settlement process will be slow and painful.
- **Long-term (The Breaker Box Problem):** The lasting lesson from this incident is not simply "don't use 1-of-1 verification." The far more dangerous discovery is the issue of **hidden correlation**. Many protocols believe they are safe because they use a **2-of-2** or **3-of-3** multisig verification setup. But if all three of those verifiers rely on the same underlying RPC provider, the same cloud hosting service, or the same failover logic that LayerZero's DVN used, then the "multiple" signatures are an illusion.

> *Three locks do not make a door safer if all three are wired to the same breaker box. Flip the switch once, and the whole system goes dark.*
> 

DeFi is now heading toward an inevitable tightening: **tighter collateral caps on bridge-dependent assets, harsher scrutiny on any protocol using LayerZero's OFT standard, and a permanent, baked-in risk discount for any token that relies on cross-chain messaging.**

### Conclusion

This was never just a hack. It was a stress test of the assumptions holding DeFi together—and those assumptions failed. The Kelp exploit exposed a fragile stack where bridge security is only as strong as a single compromised verifier, where infrastructure providers like LayerZero build security systems that break under pressure and then publicly disclaim all responsibility when they do, where Layer 2 "decentralization" comes with an emergency off-switch, and where lending protocols collect fees on risk they later refuse to underwrite. The money is frozen, but the trust is gone. 

Until the industry addresses the hidden correlations in verification infrastructure and the misalignment of risk incentives, the next nine-figure incident is not a question of *if*, but *when*.

# Part II — Detailed Forensic Summary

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
| Main Ethereum consolidation wallet | Ethereum | `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` | Largest still-attacker-controlled ETH stash in the latest pass. |
| Former Arbitrum consolidation wallet | Arbitrum | `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` | Sent its ETH onward and now holds only dust after the freeze move. |
| Arbitrum frozen / intermediary wallet | Arbitrum | `0x0000000000000000000000000000000000000da0` | Holds the ~30,765.667 ETH moved in the Arbitrum security response. |

### 1.2 Confirmed hard facts

| Item | What is confirmed |
| --- | --- |
| Ethereum release | Ethereum tx `0x1ae232da212c45f35c1525f851e4c41d529bf18af862d9ce9fd40bf709db4222` called `lzReceive` and released about **116,500 rsETH** from `0x85d456B2DfF1fd8245387C0BfB64Dfb700e98Ef3` to `0x8B1b6c9A6DB1304000412dd21Ae6A70a82d60D3b`. |
| Lockbox drain | The adapter balance dropped from about **116,723.521 rsETH** to about **223.521 rsETH** in the same execution. |
| Route shape | The relevant Kelp directions resolve to **1 required DVN, 0 optional DVNs, 42 confirmations**. |
| First monetization step | The attacker split funds across seven wallets, posted rsETH to Aave, and borrowed WETH against it within minutes. |
| Current state | About **75,700.768 ETH** still sits in `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` on Ethereum; about **30,765.667 ETH** on Arbitrum now appears frozen in `0x0000000000000000000000000000000000000da0`; about **89,567.224 rsETH** remains posted on Aave; and about **82,655.778 WETH** debt is still open. |
| Cash-out status | We do **not** currently see a direct labeled CEX, Tornado Cash, or Railgun off-ramp for the bulk of the funds. |

## 2. Mechanism: how the bridge invariant broke

### 2.1 The normal model

Kelp’s Ethereum-side OFTAdapter is supposed to work like a lockbox. Tokens are locked on Ethereum when they move out to remote chains, and then unlocked on Ethereum only when a valid remote-chain message proves that the remote representation was burned or debited. The simple invariant is:

> Canonical rsETH locked in the Ethereum adapter should be enough to back the remote-chain rsETH claims.
> 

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

The most important addition from our own on-chain work is not the destination release — that part is already clear. It is the mismatch in the supposed source-side paperwork.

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

- The Ethereum unlock is fully proven.
- The latter Unichain packet does exist.
- That later packet does **not** economically explain the Ethereum unlock.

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
| `0x1f4c1c2e610f089d6914c4448e6f21cb0db3adef` | 53,000.000 | 52,464.641 | 0 | 0 | Sent about 52,440.676 ETH to the main Ethereum consolidation wallet. |
| `0x8d11aeac74267dd5c56d371bf4ae1afa174c2d49` | 400.000 | 394.097 | 1,024.429 | 28.691 | Split value across Ethereum and Arbitrum; still has open positions on both chains. |
| `0xeba786c9517a4823a5cfd9c72e4e80bf8168129b` | 0 | 0 | 12,573.795 | 12,386.543 | One of the largest Arbitrum rsETH borrowers; sent ETH into both consolidation tracks. |
| `0xcbb24a6b4dafaaa1a759a2f413ea0eb6ae1455cc` | 0 | 0 | 9,299.000 | 4,309.421 | Large Arbitrum rsETH collateral position remains open. |
| `0x1b748b680373a1dd70a2319261328cab2a6f644c` | 0 | 0 | 8,000.000 | 7,880.866 | Also sent one small **0.5 ETH** MetaBridge / Mayan / Circle transaction. |
| `0xbb6a6006eb71205e977eceb19fcad1c8d631c787` | 0 | 0 | 770.000 | 758.533 | Smaller Arbitrum rsETH-backed WETH position still open. |
| `0xe9e2f48bb0018276391aec240abb46e8c3cad181` | 0 | 0 | 4,500.000 | 4,432.987 | Bridged rsETH onward and later sent ETH into the Arbitrum consolidation wallet. |

### 3.3 Where the money appears to be now

| Bucket | Amount | Address / location | Interpretation |
| --- | --- | --- | --- |
| Ethereum consolidation wallet | **75,700.768 ETH** | `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` on Ethereum | Largest mainnet stash wallet in the current pass; still looks attacker-controlled. |
| Former Arbitrum consolidation wallet | **0.0001 ETH** | `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` on Arbitrum | Previously held the Arbitrum stash; now only dust remains after the freeze move. |
| Arbitrum frozen / intermediary wallet | **30,765.667 ETH** | `0x0000000000000000000000000000000000000da0` on Arbitrum | Holds the transferred Arbitrum ETH and appears to be the freeze bucket used in the Arbitrum response. |
| Open Aave collateral | **89,567.224 rsETH** | Ethereum + Arbitrum | The attacker system still has a very large live collateral footprint. |
| Open Aave WETH debt | **82,655.778 WETH** | Ethereum + Arbitrum | The attacker system still has a large live debt footprint. |
| Confirmed bridge-out from first hops | **39,742.795 rsETH** | Ethereum → Arbitrum | These bridge-outs are fully reconciled in our flow graph. |
| Direct labeled CEX / mixer signals | **0 found** | seven first-hop wallets + consolidation wallets + frozen intermediary | Bulk cash-out is still not visible through the common labeled exits checked in this pass. |

### 3.4 Arbitrum freeze/seizure update

| Item | Finding |
| --- | --- |
| Source wallet | `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` on Arbitrum |
| Destination wallet | `0x0000000000000000000000000000000000000da0` on Arbitrum |
| Amount moved | **30,765.667 ETH** |
| Timing | `2026-04-21 03:35:08 UTC` |
| Transaction | `0x5618044241dade84af6c41b7d84496dc9823700f98b79751e257608dac570f6b` |
| Source state after move | only about **0.0001 ETH** remained |
| Destination state | holds the transferred ETH, has one transaction in history, zero contract code, and nonce 0 |
| Public context | Arbitrum said its Security Council took emergency action to freeze the **30,766 ETH** on Arbitrum One connected to the KelpDAO exploit. |

Our working interpretation is that this Arbitrum bucket is no longer an ordinary attacker-controlled float. The current split is now clearer: one large Ethereum stash still looks attacker-controlled, one large Arbitrum stash appears seized, and the live Aave positions remain open.

### **Money movement after the seizure**

| Address | Role | Current status |
| --- | --- | --- |
| `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` | Former Ethereum consolidation wallet | Emptied; now dust only after three outbound transfers |
| `0xf9802c5eb6b972ba686afa7ca615910ea8310b85` | Active Ethereum distribution branch | Received **25,000 ETH**; still holds **15,211.473674 ETH** after sending out **9,788.52525 ETH** |
| `0x62c72510016732333e68177d388a8111643fc64e` | Ethereum parking wallet A | Holds **25,000.0001 ETH**; no outgoing transactions |
| `0xd4b87bab0ee142182f7f6da030aefe3e7f171530` | Ethereum parking wallet B | Holds **25,701.761125 ETH**; no outgoing transactions |
| `0x0000000000000000000000000000000000000da0` | Arbitrum seized / frozen bucket | Holds **30,765.667402 ETH** |

### 3.5 The Latest THOR Chain BTC Exit

In the latest flow snapshot, the old Ethereum consolidation wallet `0x5d3919F12bCc35c26Eee5F8226A9bee90c257Ccc` is effectively empty, the first active branch wallet `0xf9802c5eb6b972ba686afa7ca615910ea8310b85` has also been largely drained, `0x62c72510016732333e68177d388a8111643fc64e` has been cut down to about **5,418.556148 ETH**, and `0xd4b87bab0ee142182f7f6da030aefe3e7f171530` still holds about **25,701.761226 ETH** untouched; across the tracked Ethereum exit tree, about **31,120.317595 ETH** remains parked. 

**The dominant off-ramp is now the BTC branch:** we tracked **267** THOR-style memo transactions totalling **35,997.229786 ETH**, spread across **20** sender wallets and **150** `bc1...` destinations, which accounts for about **80.75%** of the roughly **44,580.450814 ETH** already moved out of the parked mainnet stash. 

By contrast, Umbra appears marginal at just **5** transactions totalling **297.8 ETH**. At the same time, about **30,765.667402 ETH** remains frozen on Arbitrum in `0x0000000000000000000000000000000000000da0`, and the Aave layer is still open at roughly **53,400 rsETH** collateral against **52,865.813026 WETH** debt on Ethereum, plus **36,167.224128 rsETH** collateral against **29,799.433575 WETH** debt on Arbitrum. 

The disciplined conclusion is that the bulk of the actively moved Ethereum-side funds is now being routed toward BTC using the THOR Chain route. We still do not see a final labelled CEX, Tornado Cash, or Railgun landing in this pass. 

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

### Scenario 1: uniform socialisation of losses

| Reserve | Bad debt | Shortfall |
| --- | --- | --- |
| Ethereum WETH | **$91.8M** | **1.54%** |
| Mantle WETH | **$10.4M** | **9.54%** |
| Arbitrum WETH | **$10.3M** | **3.11%** |
| Base WETH | **$6.1M** | **3.00%** |
| Ethereum wstETH | **$3.1M** | **0.10%** |
| Total | **$123.7M** | — |

### Scenario 2: losses isolated to L2 rsETH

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

## 6. Responsibility, reliability, unresolved issues, and next checks

### 6.1 Responsibility map

| Actor | Evidence-backed role |
| --- | --- |
| Attacker cluster | Executed the exploit, split the released rsETH, monetized part of it through Aave, bridged funds onward, and consolidated large ETH balances. |
| KelpDAO | Owned the affected rsETH application path and route configuration; still controls major recovery and loss-allocation decisions. |
| LayerZero Labs | Operated a verification path that its own note says was targeted through downstream RPC compromise and failover manipulation. |
| Aave | Did not originate the exploit, but provided the borrow surface that turned compromised rsETH into borrowed WETH and wstETH. |
| Arbitrum Security Council | Not part of the exploit path, but intervened after the fact to freeze the Arbitrum ETH bucket linked to the attacker cluster. |
| Aave lenders / bridged-rsETH holders | Likely first-line economic shock absorbers until final recovery and loss-allocation terms are known. |

### 6.2 Reliability and accountability: who deserves criticism

| Actor | Fair criticism | Public references |
| --- | --- | --- |
| Aave | Aave is right that its contracts were not hacked. But governance deliberately expanded rsETH borrowing power and size: it added WETH to the rsETH LST E-Mode on Core to unlock rsETH/WETH looping and explicitly said it expected up to **$1B** of rsETH inflows, then lifted the Ethereum Core rsETH supply cap from **480,000** to **530,000** shortly before the exploit. The later public scenario tables now show user-facing bad-debt outcomes of **$123.7M** to **$230.1M**. In other words, Aave did not start the fire, but it stacked more dry wood around it. | [Incident report](https://governance.aave.com/t/rseth-incident-report-april-20-2026/24580); [WETH e-mode proposal](https://governance.aave.com/t/direct-to-aip-add-weth-to-the-rseth-lst-e-mode-on-aave-core-instance/23425); [supply-cap increase](https://governance.aave.com/t/risk-stewards-change-of-supply-caps-on-aave-v3-core-mantle-2026-04-09/24428) |
| LayerZero | LayerZero is right that Kelp ran a fragile **1/1** route. But its own X statement says attackers poisoned RPC infrastructure used by the LayerZero Labs DVN and used DDoS pressure to force failover toward compromised nodes. Framing the incident as only customer misconfiguration understates LayerZero’s own operational failure. | [LayerZero X post](https://x.com/LayerZero_Core/status/2046081551574983137); [official incident note](https://layerzero.network/blog/kelpdao-incident-statement) |
| KelpDAO | Kelp is right to reject the idea that this was purely its own configuration mistake: its X response says two LayerZero-hosted RPC nodes were compromised and a third was DDoS’d. But Kelp still chose the thin security route and, as of Aave’s April 20 report, no final public loss-allocation or recovery plan had been confirmed. Pointing outward without a concrete restitution plan weakens trust further. | [Kelp X follow-up](https://x.com/KelpDAO/status/2046332070277091807); [Aave incident report](https://governance.aave.com/t/rseth-incident-report-april-20-2026/24580) |

### 6.3 Main unresolved questions

| Open question | Why it matters | Current status |
| --- | --- | --- |
| What do the off-chain DVN / RPC / failover logs show? | Needed to independently test LayerZero’s operational account of the exploit path. | Still open. |
| Why does the later same-identity Unichain packet not match the Ethereum unlock? | This is the biggest remaining source-side inconsistency in the public chain record. | Still open. |
| What legal or governance path will control the frozen Arbitrum ETH? | The seized `0x0000000000000000000000000000000000000da0` bucket could materially change the final loss picture depending on how it is handled. | Still open. |
| Where does the small Mayan / Circle leg land on Ethereum? | It is the only decoded non-trivial exit-style path we have so far. | Still open. |
| How will Kelp allocate the remaining bridge backing and any recovery? | This determines whether losses are spread broadly or concentrated on remote-chain rsETH. | Still open. |
| Are there other routes whose nominal `2/2` or `3/3` hides shared dependencies? | This is the main systemic-risk question for the rest of the ecosystem. | Needs route-by-route dependency review. |
| Will the remaining attacker-controlled Ethereum ETH begin moving toward exchanges or mixers? | That is the main signal that the cluster is shifting from staging to final exit. | Ongoing monitoring required. |

## Appendix A — minimal method note

| Workstream | What we did | Main output |
| --- | --- | --- |
| Packet verification | Decoded the exploit receive and reconciled it to adapter balance changes and ERC-20 transfers. | Confirmed the Ethereum unlock was real. |
| Source-side validation | Searched for a matching Unichain packet and compared time, amount, recipient, and economics. | Found a later same-identity packet that does not economically explain the unlock. |
| Route review | Extracted route peers, required / optional DVNs, and confirmations. | Confirmed the relevant routes were `1 required / 0 optional / 42 confirmations`. |
| Flow tracing | Followed the seven first-hop wallets, Ethereum and Arbitrum positions, and consolidation wallets. | Showed the funds are mostly still parked, pledged, or frozen, not clearly cashed out. |
| Exposure review | Combined our on-chain tracing with Aave’s public April 20 scenario tables. | Framed the current lender exposure and the plausible bad-debt envelopes. |

## Appendix B — selected public references

- **[P1]** Aave governance initial incident thread:
    
    https://governance.aave.com/t/rseth-incident-2026-04-18/24481
    
- **[P2]** Aave April 20 incident report with public bad-debt scenarios:
    
    https://governance.aave.com/t/rseth-incident-report-april-20-2026/24580
    
- **[P3]** LayerZero official incident statement:
    
    https://layerzero.network/blog/kelpdao-incident-statement
    
- **[P4]** LayerZero V2 integration checklist and DVN guidance:
    
    https://docs.layerzero.network/v2/tools/integration-checklist
    
    https://docs.layerzero.network/v2/concepts/modular-security/security-stack-dvns
    
- **[P5]** LayerZero OFT / OApp documentation:
    
    https://docs.layerzero.network/v2/developers/evm/oapp/overview
    
    https://docs.layerzero.network/v2/developers/evm/oft/quickstart
    
- **[P6]** KelpDAO incident acknowledgements on X:
    
    https://x.com/KelpDAO/status/2045595819035046148
    
    https://x.com/KelpDAO/status/2046332070277091807
    
- **[P7]** Ecosystem pause examples after the incident:
    
    Ethena: https://x.com/ethena/status/2045604492239159793
    
    Morpho: https://x.com/Morpho/status/2045760409244725340
    
    WBTC: https://medium.com/@wbtc-network/wbtc-temporarily-pauses-layerzero-cross-chain-transfers-following-rseth-incident-09b3069d8cf4
    
    Compiled pause list: https://www.binance.com/en/square/post/314114119378897
    
- **[P8]** Market-impact reporting on Aave / DeFi TVL:
    
    https://www.coindesk.com/tech/2026/04/19/aave-records-usd6-billion-tvl-drop-as-kelp-hack-exposes-structural-risk-at-defi-lender
    
    https://www.coindesk.com/markets/2026/04/20/defi-tvl-drops-more-than-usd13-billion-in-two-days-following-kelp-dao-hack
    
- **[P9]** Aave governance posts relevant to rsETH blast-radius and collateral settings:
    
    https://governance.aave.com/t/direct-to-aip-add-weth-to-the-rseth-lst-e-mode-on-aave-core-instance/23425
    
    https://governance.aave.com/t/risk-stewards-change-of-supply-caps-on-aave-v3-core-mantle-2026-04-09/24428
    
- **[P10]** LayerZero and Arbitrum X posts used for accountability and seizure updates:
    
    https://x.com/LayerZero_Core/status/2046081551574983137
    
    https://x.com/arbitrum/status/2046435443680346189