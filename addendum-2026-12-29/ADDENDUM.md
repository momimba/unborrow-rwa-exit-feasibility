# Curve and AXIS on Stellar Mainnet

Addendum to [Unborrow RWA Exit Feasibility](https://github.com/momimba/unborrow-rwa-exit-feasibility/blob/67c0bd64f164eaa9a8c5e728770394fb03698d6c/RESULTS.md)

29 December 2026 &emsp; Main observation window 12:55–12:58 UTC

The primary [ledger 66,251,485](https://horizon.stellar.org/ledgers/66251485) closed at 12:55:23 UTC. Follow-up checks continued through 12:58 UTC. Curve’s registry, event index and volume figures carry earlier timestamps in the snapshot.

**NO-GO for production.** Blend and Templar are lending protocols. [Curve](https://news.curve.finance/curve-is-live-on-stellar/) swaps pooled assets and [AXIS](https://axis.markets/docs/learn/what-is-axis/) matches orders. Neither execution venue listed the study’s RWA collateral. Loan sizes are from 28 December.

[Exact contracts, issuers and flags](assets.csv) &emsp; [Reserves, order books, quotes and ledger hashes](snapshot.json)

## Curve

With [the active filter off](https://stellar.curve.finance/dex/stellar/pools/?active=no), Curve’s [registry](https://api2.curve.finance/get_pools/1500) and the [Mainnet factory](https://api.stellarindex.io/v1/contracts/CC2DWZ5RDSC5BZKEDQ5BABNUATX5EFJ4GCOENDXULEDVBHH2OKXFKYS5?limit=500) agreed on four pools. For each token, the [ledger balance](https://developers.stellar.org/docs/data/apis/rpc/api-reference/methods/getLedgerEntries) equaled reserves plus administrator fees.

| Pool in factory order | Reserves in token order, excluding administrator fees |
|---|---:|
| USDC / USDT0 / PYUSD | 16.2170426 / 29.1890701 / 17.4907331 |
| USDT0 / USDC | 987,131.5167120 / 512,968.5389203 |
| USDT0 / USDC #2 | 1.3148239 / 0.6853028 |
| EURC / EURQ | 0.3139754 / 0.9098962 |

EURC/EURQ showed zero dollar value because the registry lacked both prices. The three dollar pools held **512,985.4412657 USDC** in total. That inventory is unavailable against CETES, USTRY, TESOURO or deJAAA on Curve.

## AXIS

The [deployment page](https://axis.markets/docs/developers/networks/) lists seven Mainnet markets. Its CETES pairs are **Testnet only**, with a different issuer. The [contract index](https://api.axis.markets/contract) and ledger confirmed nine Mainnet markets, including XRF/USDC and XLM/AFR. [Eight had orders](https://api.axis.markets/markets?limit=1000).

| Markets | Observed liquidity |
|---|---|
| XLM/USDC, USDT0/USDC, PYUSD/USDC, XRF/USDC, USDC/EURC | Each book displayed about 45.79 USDC for sale |
| XLM/SolvBTC, XLM/AQUA, XLM/XRF | Two-sided orders, no direct USDC leg |
| XLM/AFR | Empty book |

[Depth](https://axis.markets/docs/developers/api/rest/) reflects backing within each book. Makers may share funds across books and receiving limits can prevent fills. AXIS returned no path from the study’s RWA tokens even for 1 USDC. XLM, USDT0 and PYUSD controls succeeded.

## Does either venue improve an exit?

**Blend.** [Horizon](https://developers.stellar.org/docs/data/apis/horizon/api-reference/list-strict-receive-payment-paths) indicated 8,662.8892039 CETES for the frozen loan’s 522.4419932 USDC payoff. Horizon and [Aquarius](https://docs.aqua.network/developers/reference/backend-api) both routed requests for 522.4419932 USDT0 or PYUSD through USDC first. Neither Curve nor AXIS covered Orbit’s separate 7.0566342 oUSD payoff.

For all 14,478.6235747 CETES, the best [Horizon path](https://developers.stellar.org/docs/data/apis/horizon/api-reference/list-strict-send-payment-paths) to USDT0 that avoided USDC indicated only 36.2042826 USDT0 via XLM. Even at a hypothetical 1 USDC per USDT0, that covers under 7% of the payoff. The best of three sampled routes ending on AXIS went through XLM and PYUSD. The combined estimate was **39.30 USDC**, against **873.18 USDC** directly on Horizon.

**Templar.** AXIS found no route for the three largest loans at either their USDC payoffs or the deJAAA quantities modeled at a 2% discount. At [ledger 66,251,509](https://horizon.stellar.org/ledgers/66251509), the Sushi pool still held 2,166,166.53 USDC, **921,312.92 short** of the largest liability before costs. No additional deJAAA bid was verified, so the dealer margin estimates stand. Neither venue binds NEAR repayment, owner withdrawal, HOT delivery and resale into one atomic settlement.

**Eligibility.** The Etherfuse bonds allow new [trustlines](https://developers.stellar.org/docs/tokens/control-asset-access) without prior approval. Revocation and clawback are enabled. Receiving capacity and [contractual payment rights](https://api.etherfuse.com/legal/customer-agreement) need separate checks. [deJAAA eligibility](https://ipfs.centrifuge.io/ipfs/bafkreibaigdkggcqvg67kcgjfmnjnvsaczi5a2csmar356anotdi46leyi) specifies non-US persons and entities. Its custom token supports pausing and blocking. [Centrifuge](https://docs.centrifuge.io/developer/protocol/deployments/#vaults) lists no Stellar deJAAA [redemption vault](https://docs.centrifuge.io/user/concepts/distribution/).

**Limits.** Read-only estimates from separate requests. No firm bid or dealer eligibility was verified. No transactions were simulated or submitted. Revisit when an eligible dealer can demonstrate enforceable delivery and a profitable bid for the full lot.
