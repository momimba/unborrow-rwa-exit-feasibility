# Results

[Report](Unborrow-RWA-Exit-Feasibility.pdf) &emsp; [Calculations](METHODS.md) &emsp; [Source register](SOURCES.md)

**Decision on 28 December 2026 &emsp; NO-GO.** A voluntary exit needs a borrower who wants to close, a dealer able to take the collateral and a way to turn it into USDC. The evidence supports loan balances and some historical sales. No position met all three conditions with verified terms.

**Observed** covers ledger data, indexed events and published rules. **Calculated** refers to quantities derived from those records. **Model** denotes conditional economics. **Unverified** identifies a missing assurance. No exit request, signed bid or production transaction was solicited.

## Blend on Stellar

[Ledger 66,233,502](https://horizon.stellar.org/ledgers/66233502) &emsp; 11:56:35 UTC &emsp; [All 30 deployments, contracts and reserves](tables/deployments.csv)

| Generation | Active | On ice | Frozen | Setup | Total |
|---|---:|---:|---:|---:|---:|
| V1 | 0 | 6 | 3 | 8 | 17 |
| V2 | 0 | 4 | 3 | 5 | 12 |
| V2.1 | 1 | 0 | 0 | 0 | 1 |
| **Total** | **1** | **10** | **6** | **13** | **30** |

**Observed.** Fixed V2.1 listed XLM, USDC and EURC. No active pool had qualifying RWA debt. One setup pool lacked a reserve list. The [screen](METHODS.md#blend) covers deployments found through the three Blend factories. Independently developed forks fall outside the count.

**Calculated.** In three legacy bond pools, 77 position records included 39 with liabilities. We require every posted asset to be an eligible bond with a positive collateral factor. This conservative rule avoids assigning all of a mixed loan to a small bond balance.

| V2 pool | What the debt records show | Qualifying liability |
|---|---|---:|
| Etherfuse, Admin Frozen | 11 debtors. Of 823.4019975 USDC in reserve debt, one loan relied entirely on 14,478.6235747 CETES, 465.3921848 USTRY and 2,049.6517005 TESOURO. | **522.4419932 USDC** |
| Orbit, Admin Frozen | Four debt entries. The backstop carried 181.7784291 oUSD without collateral. Two loans used XLM. One had 239.8423577 CETES. No USDC reserve. | **7.0566342 oUSD** |
| YieldBlox, On Ice | 24 debtors. Both bond factors were zero. | None |

Keep the debts in their own currencies. The USDC starting segment is **one frozen candidate** under a broader collateral policy. No take-up rate can be inferred.

**Why deposits overstate the opportunity.** Etherfuse had 107,004.3627982 CETES deposited, 106,619.2506898 posted and 14,478.6235754 posted by debtors. Of the four debtor records with bonds, two [fail the screen](tables/summary.json). The Etherfuse loan for 3.1024864 USTRY mixed 0.0000007 CETES and 0.0000190 USTRY with 10.1712225 USDC. The YieldBlox loan for 6.1940008 EURC received no borrowing credit for its bonds. [All seven bond reserves](tables/collateral.csv) reconcile to the [share totals](tables/reconciliation.csv).

### Could the USDC loan close?

[Blend’s frozen status rules](https://docs.blend.capital/tech-docs/core-contracts/lending-pool/pool-management) still permit repayment and withdrawal. After the 28 August freeze, a borrower [repaid](https://horizon.stellar.org/transactions/fc1206d8a3c7d919ef415fbe52d2fbb211465e91136b6fbe5e6da042dce1701d/operations) and [withdrew USTRY](https://horizon.stellar.org/transactions/00b1a46447b90a5230fe17b21c473e5a27e92ee3be58655871a3313c9109ddc5/operations) in separate transactions on 30 August. In the 30 days ending at the snapshot the index showed eight ordinary withdrawals, no repayments and no collateral withdrawals. The Etherfuse oracle and all 11 debtor entries returned zero live-until values. Restoration may be needed.

**Indicative prices.** Near 12:00 UTC, [Horizon paths](tables/paths.csv) required 8,693.5753942 CETES for the payoff. Selling all USTRY or TESOURO separately returned only 504.85 or 470.58 USDC. The path could change before a sale. [Issuer requirements](SOURCES.md#etherfuse) cover trustlines, revocation, clawback, claim rights and dealer onboarding. Stellar redemption depends on market liquidity and has no assured completion date.

**Model.** An assumed gross spread of 50 basis points (bp) pays 2.61 USDC. Fixed and funding costs consume 1.52. With a 0.5% adverse price move, modeled break-even rises to **8,762.60 CETES**. An external flash loan with a same-transaction Aquarius sale would require about **8,702.76 CETES** under the separate pool model. The observed [flash transaction](https://horizon.stellar.org/transactions/a5c7a80b5fa0a80ca401b952797bc344dbc89a40775ade0706fec9cc43d2141d) demonstrates the funding primitive only. Neither route was tested on this loan.

**Design implication.** The historical Unborrow flow handles XLM collateral. An RWA version would need a separate adapter that checks issuer permissions, caps dealer spend, enforces the agreed payout and retained balances and confirms all debt shares clear. No shared-pool change is assumed. A dealer still bears resale risk after settlement.

## Templar on NEAR

Block **231,067,792** &emsp; 11:57:22.748 UTC &emsp; [Seven markets](tables/markets.csv) &emsp; [Twelve positions](tables/loans.csv)

**Observed and calculated.** The loans run on NEAR and use representations of Stellar assets. Ten account labels cover 12 positions because two accounts each appear twice. Eight loans use deJAAA. Four small CETES and USTRY loans add 0.2300015 USDC principal. Three other deployments have no debt.

| Account | USDC principal | Share | Recorded USDC liability | Posted deJAAA |
|---|---:|---:|---:|---:|
| N6 | 3,055,140.1717917 | 85.8745% | 3,087,479.4562845 | 3,393,621.27 |
| N9 | 358,000.0000000 | 10.0627% | 360,222.8749841 | 378,557.13 |
| N5 | 144,423.9900000 | 4.0595% | 146,181.2380291 | 203,403.00 |
| Other nine | 115.2474647 | 0.0032% | 116.4753084 | Mixed assets |
| **Total** | **3,557,679.4092564** | **100%** | **3,594,000.0446061** | — |

The three largest held **3,557,564.1617917 USDC** of principal (99.9968%, calculated before rounding). Liability includes interest and fees. A live payoff can change. Over 30 days, 128 comparisons across the four funded books showed one net principal change, **+0.37 USDC**. Offsetting actions can disappear between samples. Annual exit demand remains unknown.

![Three loans hold 99.9968 percent of principal. The largest liability exceeds all cash at the observed Sushi venue.](figures/templar.svg)

### Asset, custody and sale

Both funded deJAAA markets hold [NEP-245 balances](data/templar.json) on `intents.near`. HOT chain 1100 maps the collateral to Stellar contract `CC64WBDGS6QQP22QTTIACYIXT3WF7BBQEYOQPLTP7GTKYY7PZ74QYGSL`. The debt maps to Stellar USDC. The [issuer metadata](https://ipfs.centrifuge.io/ipfs/bafkreibaigdkggcqvg67kcgjfmnjnvsaczi5a2csmar356anotdi46leyi) describes Open Market Factory’s Series 2 notes with exposure to the Janus Henderson AAA CLO Fund through JAAA. JAAA has its own token. The [custody reconciliation](METHODS.md#identity-and-custody) traces related balances without treating them as liquidity.

**Eligibility.** The issuer specifies non-US persons and entities. The stated $10,000 initial investment and a 0% note expense ratio do not establish a Stellar redemption minimum or a zero-cost sale. A dealer needs independent legal and compliance review of its jurisdiction, resale rights, custody and venue approval. Stellar deJAAA uses a custom Soroban balance with pause, block and upgrade controls. A classic account taking USDC needs an authorized trustline with room. No account-specific eligibility was established.

| Conversion path | What could be verified on 28 December |
|---|---|
| [Centrifuge vaults](https://docs.centrifuge.io/developer/protocol/deployments/#vaults) | Seven linked vaults on six EVM networks use request-based redemption. No Stellar deJAAA vault appeared. [Native distribution](https://docs.centrifuge.io/user/concepts/distribution/) excludes Stellar. HOT returns the Stellar token. |
| [RWA Trader](https://bd.docs.centrifuge.io/derwa-integration-guide/) or OTC | The distributor describes an agreement and a request-and-claim process. No Stellar endpoint, approved dealer, firm block bid, fees or payout deadline was verified. |
| [NEAR Intents](https://docs.near-intents.org/integration/verifier-contract/intent-types-and-execution#token_diff) | A willing counterparty could exchange balances. The 1Click list included only XLM and USDC for Stellar. No committed deJAAA solver depth was established. |
| Other Stellar venues | No match across 388 Aquarius pools, three open orders or the Soroswap index. The token cannot trade directly on the classic Stellar order book. Private deals and incomplete indexing remain possible. |
| **Sushi V3** | The only verified secondary sales into USDC in this review. A successful swap after delivery can settle on Stellar. No onward bid was reserved. |

**Time and scale.** Across [19 successful HOT withdrawals](data/withdrawals.csv), the median from Intents burn to Stellar close was 13.85 seconds (9.12–258.83). The largest paid 965.9034 deJAAA. This excludes failed requests, owner delivery, loan servicing and resale. No end-to-end time or fee at loan size was verified.

**Pricing evidence.** The 24 December fund reference was **1.06070861270434 USD** per note. The Templar collateral cache was 1.06044237 USD, over nine hours old against a 120-second limit. Eligibility requires fresh prices. At [Stellar ledger 66,235,913](https://horizon.stellar.org/ledgers/66235913), 15:17:32 UTC on 28 December, Sushi’s implied spot was **1.0493325 USDC**, 107.25 bp below the fund mark at parity. None of these prices commits a buyer.

Of [1,897 indexed swaps](data/swaps.csv), 917 paid USDC for deJAAA. The [largest sale](https://horizon.stellar.org/transactions/ae741f20b257300e577c21ed85316be0cf717b9954702bafc95339331fc0e2db/operations) paid **52,650.22 USDC**. Over 28 November–27 December, 809 sales paid **16,245.46 USDC combined**, with a median of 20.29. The final seven days contributed 201.61. [Volume windows](tables/sales.csv) measure past activity.

### Dealer economics

**Observed cash and modeled capacity.** Sushi held 2,166,166.53 USDC. Modeled output stops at **2,165,908.32 USDC** at the upper tick. N6 exceeds the cash by 921,312.92 and estimated range output by 921,571.14 USDC before costs. N9 and N5 each fit separately. Together they represent 502,423.99 USDC of principal. Neither has a firm exit price.

A discount lets the dealer take more units for the same payoff. The [model](METHODS.md#dealer-model) assumes an agreed quantity reaches the dealer, a 1 bp bridge deduction and a 5 bp swap fee. Outside costs are 100 USDC per loan, 10 bp of debt and 12% annual funding. Base uses one day. Stress uses seven days and 0.5% lower proceeds.

| Account | Net at 2% discount | Net at 3% | Stress at 3% | Break-even discount, base / stress |
|---|---:|---:|---:|---:|
| N6 | No full sale | No full sale | No full sale | — |
| N9 | −3,003.92 | +627.13 | −1,890.59 | 2.829% / 3.515% |
| N5 | +67.25 | +1,568.34 | +539.77 | 1.955% / 2.641% |

At a 2% discount, N5 leaves just 4.60 bp on the debt. The required whole-lot bid on its 140,613.18 delivered deJAAA is 1.041691 USDC per unit after the modeled bridge deduction. No buyer committed to that floor.

Each row starts with the same pool. **Selling N5 then N9 at 3% without replenishment loses 2,376.43 USDC** after both costs. Halving active liquidity turns N5’s standalone stress result at 3% into a **396.18 USDC loss**. A dealer cannot count the same depth twice. [Standalone sales](tables/dealer.csv), [Thresholds](tables/thresholds.csv), [Sequential sales](tables/sequential.csv)

## Settlement and related work

![Unborrow’s historical Blend close pays and delivers in one transaction. Templar separates repayment, owner withdrawal, bridge delivery and sale.](figures/settlement.svg)

**Unborrow.** A [26 December Stellar Testnet receipt](https://horizon-testnet.stellar.org/transactions/69bef9f2790e9b7e06f3f00eae9aaf90273141bf3efea6d371207067a45c15ae) shows a 1.0050000 USDC cap, 0.0049965 refunded, 1.0000035 repaid and 2.45 XLM delivered with no remaining debt shares. A later sale falls outside that transaction. This is a historical XLM example.

**Templar.** [Tagged source](SOURCES.md#templar-and-near-intents) accepts payment for another account. Withdrawal selects the owner and pays that owner. The dealer could extinguish debt and receive nothing. NEAR calls complete independently. An Intents batch cannot roll back a later HOT payout or sale. A message-bearing multi-token withdrawal can lack an automatic refund. Live bytecode provenance and a binding owner-to-dealer transfer both require independent verification.

**Octarine.** [Stellar-RFQ](SOURCES.md#octarine) demonstrates Testnet order fills, manual redemption and a facility drawing idle Blend supply. It could source dealer bids or resell released inventory. It also competes for order flow. It would compete directly for loan exits if a facility funded repayment, bound consent and verified zero debt against delivery. No such close or Stellar Mainnet deployment was verified in scope.

**Keyring Unwind.** An [Ethereum transaction on 25 September](https://etherscan.io/tx/0xc7389b1ff814f514e10f9c6aba0102d1a3f570babefc5abe05fa1e674d80dfd2) shows buyer-funded repayment and mGLOBAL delivery, the closest voluntary-sale precedent. A separate [24 September request](https://etherscan.io/tx/0x7be694bb3686aec0a5c236b66bb21d58fc692e12b7c758229b3e1fefec31c5c9) [finalized on 29 October](https://etherscan.io/tx/0x4fded6026a308ed678158cfcffc1228ae4ff0161cb6da2dbd5cb4a91ac90906b), 35 calendar days later. This issuer path and risk-triggered liquidation have distinct settlement rules. Neither establishes a deJAAA payout schedule.

## When to reconsider

1. **Demand.** Document recurring borrower requests in active eligible pools, or signed interest from the concentrated Templar book. Establish likely frequency and compare borrower cost with self-repayment and flash alternatives.
2. **Control.** Independently verify the deployed build, custody, authorizations and recovery on every failed leg. Require enforceable delivery against payment or explicitly approved, bounded counterparty exposure.
3. **Conversion.** Obtain written eligibility and firm whole-lot USDC terms, including size, expiry, fees, timing and fallback. Require positive stressed net margin after shared liquidity, funding, legal and loss costs.

Until all three hold for a specific route, keep production work closed.
