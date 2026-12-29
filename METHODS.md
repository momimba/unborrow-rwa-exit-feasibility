# Methods and reproduction

[Decision and results](RESULTS.md) &emsp; [Sources](SOURCES.md) &emsp; [Calculator](calculate.py) &emsp; [Checks](verify.py)

## What can be reproduced

Use Python 3.9+ from the package root. The programs read only local files and write results to standard output. No SDK, key or RPC connection is involved.

```sh
python3 -B verify.py
python3 -B calculate.py
python3 -B calculate.py collateral
python3 -B calculate.py dealer
```

The second command prints [summary.json](tables/summary.json). A table name prints the corresponding CSV. The ten names are `deployments`, `reconciliation`, `collateral`, `paths`, `markets`, `loans`, `sales`, `thresholds`, `dealer` and `sequential`. Empty economic fields mean a full sale is unavailable under the stated assumptions. The blank deployment count marks one missing setup reserve list.

The verifier recomputes these files, checks reference values and validates [SHA-256 hashes](SHA256SUMS). Hashes detect changes relative to this copy. They do not authenticate the publisher. Use LF line endings. To test other assumptions, work on a copy of [assumptions.json](data/assumptions.json) in a duplicate directory and run the calculator. Its numbers should then differ from the frozen baseline.

**Boundary.** The inputs are selected public observations from 28 December 2026 UTC, plus historical events and public examples. They omit borrower addresses and raw authorization data. Account labels preserve within-sample overlaps only. Balances and times can still be matched to public records. This is an offline calculation audit. It cannot independently rediscover deployments, prove index completeness, re-fetch historical state or validate a binding quote. Historical RPC reconstruction can require archive access. Different reads have different timestamps.

## Blend

[Input](data/blend.json) &emsp; [Reserve reconciliation](tables/reconciliation.csv) &emsp; [Protocol references](SOURCES.md#blend-and-stellar)

1. The original screen enumerated factory deployment events and checked membership, backstop and code hash. It matched 17 post-setup pools to the lending index. Group status codes 0–1 as active, 2–3 as on ice, 4–5 as frozen and 6 as setup. The deployment table retains the administrative variants. Count contract IDs once, even when names repeat.
2. Five ledger-entry batches at ledger 66,233,502 returned 416 of 456 keys. The missing keys were 39 liquidation auctions and one setup reserve list. A second RPC at 66,233,510 matched the 77 selected position records. Zero live-until values flag possible restoration work.
3. Identify CETES, USTRY, TESOURO and the screened CPCT credit token using the recorded reserve IDs. The frozen data use these symbols consistently within each pool. Exclude ordinary currency balances, synthetic FX, crypto and staking or yield claims. In both post-setup V1 CPCT pools, CPCT supply and debt shares were zero. Neither pool had USDC debt. Include debt only when every nonzero posted asset is in scope and has positive collateral factor. Exclude empty collateral, debt-free accounts, mixed collateral and bonds held as ordinary supply.
4. For the three populated bond pools, sum account debt shares by index and match all 17 reserve totals. Reconcile ordinary supply plus posted shares to each of seven bond reserves. Calculate three quantities separately for each bond, covering all deposits, all collateral, and collateral held by accounts with debt. Only the subsequent loan test attributes debt.
5. Project stored rates through ledger close using `rates_at` and compare all 20 recorded rate pairs, including Fixed V2.1. Utilization and the three interest bands use scale 10⁷, rates use 10¹² and a year has 31,536,000 seconds. Growth credited to suppliers excludes the backstop take. Debt is `ceil(shares × d_rate / 10¹²) / 10⁷`. Supply uses floor and `b_rate`. Round the aggregate once per reserve. Account payoffs may sum slightly higher.

A balance of 5,091,900,979 debt shares at a projected USDC rate of 1,026,025,437,790 produce 522.4419932 USDC in the Etherfuse pool. The stored rate alone gives 522.4134848.

**Blend model.** Let `D` be that liability and `q` the observed strict-receive CETES input. Gross at 50 bp is `0.005 × D`. Modeled units to break even after a 0.5% adverse move are `q × (D + 1 + 0.12 × D × 3/365) / (D × 0.995)`, assuming linear depth. The external flash comparison rounds borrowing shares and repayment up at Fixed V2.1’s USDC rate. For repayment `F`, estimate `CETES reserve × F / (USDC reserve − F) / 0.999`, rounded up to seven decimals. [Path and pool inputs](data/venues.json) come from later ledgers. Routing, authorization and resource limits were untested.

## Identity and custody

[Market views](data/templar.json) &emsp; [Custody and oracle evidence](data/custody.json) &emsp; [Source contracts](SOURCES.md#templar-and-near-intents)

The registry, view methods, block hash and seven contract names are in the input. Reconcile each market’s posted amount and principal to its positions. Add interest, fees and pending amounts to principal for the recorded liability. Rank by principal. Divide the sum of the three largest by principal across all seven. Position counts and distinct account counts answer different questions. History keeps the starting balances, sample counts and deltas for the four funded markets.

Both `ixlmdejaaa-ixlmusdc-1.v1.tmplr.near` and `ixlmdejaaa-ixlmusdc-2.v1.tmplr.near` use `intents.near`. Split each `nep245:v2_1.omni.hot.tg:1100_…` ID at the chain prefix. Decode the Base58 suffix as a 40-byte XDR SCVal. Verify the address and contract discriminants, encode the last 32 bytes as a Stellar contract StrKey and compare with the pool tokens. Exact IDs and decimals are preserved in `tokens`.

| Layer | deJAAA units, rounded | Reading |
|---|---:|---|
| Two Templar balances | 3,975,743.366280 | Matches posted collateral exactly before rounding |
| Intents supply | 4,009,206.363802 | HOT balance held by Intents was 0.1 higher, unexplained |
| HOT supply on NEAR | 4,009,206.618131 | Matched later Stellar treasury balance at ledger 66,235,786 |
| Stellar supply | 17,909,652.914833 | Related Ethereum escrow held 17,909,652.914981 at block 26,729,573 |

These claims overlap. The Ethereum address had no code at that block. Near-equality across clocks establishes neither redemption rights nor usable liquidity.

For [successful withdrawals](data/withdrawals.csv), the original join used the bridge nonce, token, amount and matching NEAR receipt tree. The reduced rows support timing and deduction arithmetic. Subtract the Intents burn timestamp in nanoseconds from the Stellar close time in seconds after conversion to the same units. Of 16 refueled transfers, 15 deducted one basis point rounded down. Three direct transfers had no deduction. The [example pairs](SOURCES.md#withdrawals) support spot checks. The file omits nonces and identities.

## Dealer model

[Pricing inputs](data/venues.json) &emsp; [Model assumptions](data/assumptions.json) &emsp; [Reference calculations](tables/thresholds.csv)

All monetary results assume one USDC equals one USD. A basis point is 0.01%. The NAV reference `P` is the last recorded fund share update divided by 10¹⁸. A redeemable Stellar price was unverified. Use liability `D` and hypothetical discount `h` as a fraction.

1. Dealer gross lot in raw units is `ceil(10¹⁸ × D / (P × (1 − h)))`. Confirm it fits posted collateral. Leave the excess with the owner. Deduct `floor(gross / 10,000)` for the assumed bridge route.
2. Sushi token 0 is USDC with seven decimals. Token 1 is deJAAA with 18. Set `Q = 2⁹⁶`, `S = sqrt_price_x96` and `L = active liquidity`. Spot is `(Q / S)² × 10¹¹`. At 5 bp, net token input is `floor(raw × 9,995 / 10,000)`. Advance to `S′ = S + floor(net × Q / L)`. Output in raw USDC is `floor(L × Q × (S′ − S) / (S × S′))`.
3. Split input at bitmap boundary 253430. Round the input to each boundary up, then continue with any remainder. Stop at initialized tick 254780. No additional depth is assumed. The upper bitmap word returned zero live-until, so restoration may be needed. Show no full-sale margin if units remain. Test half depth by halving `L` and rounding down.
4. Outside cost for `t` days equals `100 + 0.001 × D + 0.12 × D × t/365`. Base net is proceeds less debt and one day of costs. Stress multiplies proceeds by 0.995 and uses seven days. The whole-lot bid threshold divides the base funding requirement by delivered units. Binary search gives the least gross input covering each hurdle, then invert the lot formula for the discount.
5. Standalone rows reset the pool. Sequential rows carry N5’s ending price into N9 and charge both fixed costs. No replenishment, arbitrage or other flow intervenes. The model omits new debt accrual, default, failed delivery, new legal onboarding, taxes and unpriced operational losses. A positive row is conditional.

**Historical check.** [Swap inputs](data/swaps.csv) use signed pool deltas. Negative USDC denotes a sale of deJAAA. Replay both directions from the recorded initial price using each event’s liquidity, including the 252810 crossing at ledger 64,704,349. Within-ledger order was reconstructed by matching integer outputs. Hash the first five comma-separated fields of each ordered row with LF and no header. The 1,897 outputs across 853 ledgers and terminal price match the saved checks. This validates historical arithmetic, with no assurance of future liquidity. The rolling windows use complete UTC days ending before 28 December.
