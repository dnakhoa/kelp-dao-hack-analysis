# rsETH Money Flow Status

Generated: 2026-04-20 16:27:02 UTC

## Bottom Line

As of April 20, 2026, we do not see evidence that the attacker cluster has already cashed out the bulk of the Kelp rsETH exploit through a labeled CEX, Tornado Cash, or Railgun path. The dominant pattern is still-open Aave positions plus parked native ETH in the two consolidation wallets, not final exit.

The strongest current-state totals are: 106,466.435899 ETH parked in the Ethereum and Arbitrum consolidation wallets, 89,567.224128 rsETH still posted as Aave collateral, and 82,650.739499 WETH still open as Aave debt. The current-status scan found 0 direct mixer/CEX signals across the seven first-hop wallets and the two consolidation wallets.

The main unresolved tail is one small Arbitrum `MetaBridge` transaction for 0.5 ETH. That leg is fully decoded on the source side: it went through Mayan/Circle infrastructure and burned 1,168.362944 USDC toward Circle destination domain 1 (Ethereum). We did not isolate a matching receipt of that exact amount into the attacker cluster on mainnet.

Evidence: `artifacts/flows/current_money_status.json`, `artifacts/flows/money_flow_decodes.json`, `artifacts/flows/flow_edges.json`, `artifacts/flows/cluster_summary.json`

## Current Position

| Bucket | Amount | What It Means |
| --- | --- | --- |
| Parked ETH on Ethereum | 75,700.768397 | Mainnet consolidation wallet `0x5d3919...` still has nonce 0 and no outbound txs. |
| Parked ETH on Arbitrum | 30,765.667502 | Arbitrum consolidation wallet `0x5d3919...` also still has nonce 0 and no outbound txs. |
| Open Aave collateral on Ethereum | 53,400 | rsETH still posted against WETH debt on mainnet. |
| Open Aave collateral on Arbitrum | 36,167.224128 | rsETH still posted against WETH debt on Arbitrum. |
| Direct mixer/CEX signals | 0 | No direct labeled Tornado, Railgun, Coinbase, Kraken, or Binance deposits found in this pass. |
| Confirmed bridge-out from first hops | 39,742.795185 | rsETH bridged from Ethereum into Arbitrum with packet arrivals confirmed. |

## Wallet State

| Wallet | Mainnet rsETH Collateral | Mainnet WETH Debt | Arbitrum rsETH Collateral | Arbitrum WETH Debt | Status Note |
| --- | --- | --- | --- | --- | --- |
| 0x1b748b...6f644c | 0 | 0 | 8,000 | 7,880.529153 | sent 7,877.39 ETH to Arbitrum consolidation; one 0.5 ETH MetaBridge tx |
| 0x1f4c1c...b3adef | 53,000 | 52,460.903839 | 0 | 0 | sent 52,440.676111 ETH to mainnet consolidation |
| 0x8d11ae...4c2d49 | 400 | 394.068583 | 1,024.428943 | 28.68939 | sent 394.011405 ETH to mainnet consolidation; sent 998.897 ETH to Arbitrum consolidation |
| 0xbb6a60...31c787 | 0 | 0 | 770 | 758.500625 | sent 5,580.29 ETH to mainnet consolidation; sent 758.450236 ETH to Arbitrum consolidation |
| 0xcbb24a...1455cc | 0 | 0 | 9,299 | 4,309.236975 | sent 554.538692 ETH to mainnet consolidation; sent 4,317.799554 ETH to Arbitrum consolidation |
| 0xe9e2f4...cad181 | 0 | 0 | 4,500 | 4,432.797516 | sent 4,431.172 ETH to Arbitrum consolidation |
| 0xeba786...68129b | 0 | 0 | 12,573.795185 | 12,386.013419 | sent 16,731.231215 ETH to mainnet consolidation; sent 12,381.958711 ETH to Arbitrum consolidation |

## Fully Decoded Onward Moves

1. Ethereum bridge example: tx `0xb4572affd2f6c85bb5ca2839dfb6e0832568ac2750ebb312d461fd40537d8a00` at 2026-04-18 17:43:35 UTC is a verified `LZMultiCall.execute(...)` bundle from `0xe9e2...`. It first pulls 4,500 rsETH from the wallet with `TransferDelegate.delegateTransferFrom`, approves the Kelp OFT adapter, sends the tokens to LayerZero destination EID 30110 (Arbitrum) back to the same wallet address, and then sweeps leftovers. The LayerZero fee was 0.00003877326 ETH.

2. Arbitrum MetaBridge example: tx `0x8b98715f8787259d921014db8b1017c6b3eadaf1973bdd7c3e12c48976a2b7d5` at 2026-04-18 18:28:06 UTC is a verified `MetaBridge.bridge("mayanFeeDynamic", ETH, 0.5, bytes)` call from `0x1b748...`. The bridge stack resolves on-chain to `MetaBridge -> spender -> adapter -> MayanForwarder2`.

3. The value split inside that MetaBridge tx is visible in internal calls: 0.004375 ETH went to `0x56Ca...` (a Gnosis Safe proxy), and 0.495625 ETH continued into `MayanForwarder2.swapAndForwardEth`.

| Swap Venue | WETH In | USDC Out |
| --- | --- | --- |
| UniswapV3Pool | 0.024781 | 58.430898 |
| PancakeV3Pool | 0.309721 | 730.113473 |
| AlgebraPool | 0.161123 | 379.818573 |

4. The forwarder event confirms that the Arbitrum leg converted the 0.495625 ETH into exactly 1,168.362944 USDC before handing that USDC to `FastMCTP`.

5. The Circle burn is explicit in the `DepositForBurn` event: 1,168.362944 USDC burned, destination domain 1 (Ethereum), mint recipient `0xC1062b7C5Dc8E4b1Df9F200fe360cDc0eD6e7741`, max fee 0.167124 USDC. The hook data also still contains the first-hop wallet `0x1b748...`, which preserves attribution through the bridge path.

6. Destination-side check: the first-hop wallet `0x1b748...` has only two relevant mainnet token-transfer records after the exploit, both related to its earlier rsETH bridge in/out, and we did not find a direct mainnet token receipt from this MetaBridge leg into either `0x1b748...` or the main consolidation wallet `0x5d3919...`. We also did not find an exact `1,168.362944 USDC` token-transfer row on the mainnet `FastMCTP` address. That keeps the final landing point of this small leg open.

## Assessment

The cleanest answer to 'where is the money now?' is: mostly still in the attacker system, not obviously cashed out. The big buckets are the two parked ETH wallets and the still-open Aave collateral/debt structure. The only confirmed non-trivial exit-style route we found is the 0.5 ETH Mayan/Circle leg, and even that one is only confirmed up to a Circle burn toward Ethereum, not to a final attacker-owned spend destination.

This means the cluster still looks more like an active position-management operation than a completed off-ramp. If we want to push this further, the next best step is destination-side Circle/Mayan message matching for `56765b7904be80d41a1256570703fd87996d9bb1abcc0dc40350b696cfb15ca0` and then tracing any follow-on settlement tx on Ethereum.

## Evidence Files

- `artifacts/flows/current_money_status.json`
- `artifacts/flows/current_money_status.csv`
- `artifacts/flows/money_flow_decodes.json`
- `artifacts/flows/flow_edges.json`
- `artifacts/flows/cluster_summary.json`