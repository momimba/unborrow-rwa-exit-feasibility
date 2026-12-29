# Unborrow RWA Exit Feasibility: Blend and Templar

28 December 2026 &emsp; Stellar and NEAR Mainnet snapshots &emsp; Historical Testnet comparisons

**Can a dealer repay a loan in USDC, receive an agreed share of the released real-world asset (RWA) collateral and sell it at a profit?**

**NO-GO for production.** Across 30 Blend deployments, the only active pool had no qualifying collateral. Two frozen pools held one qualifying loan each, **522.4419932 USDC** and **7.0566342 oUSD**. Only the first matches a USDC payoff.

[Read the six-page report](Unborrow-RWA-Exit-Feasibility.pdf) &emsp; [Detailed results](RESULTS.md) &emsp; [Methods](METHODS.md) &emsp; [Primary sources](SOURCES.md)

![Blend Mainnet. One active deployment has no qualifying RWA debt. Two loans in frozen pools pass the collateral test.](figures/blend.svg)

Templar held **3,557,679.41 USDC** of principal across 12 positions in the seven selected NEAR markets. Three loans accounted for **99.9968%**. The largest liability exceeded the observed Sushi pool’s USDC balance by **921,312.92 USDC**. A dealer paying first has no verified guarantee of collateral delivery.

Even assuming delivery, [selling the two smaller lots in sequence](tables/sequential.csv) at a modeled 3% discount loses **2,376.43 USDC** without pool replenishment. No firm bid, Stellar deJAAA redemption route or borrower mandate was verified. [Reconsideration criteria](RESULTS.md#when-to-reconsider) cover demand, control of collateral and executable prices.

[Curve and AXIS addendum](addendum-2026-12-29/ADDENDUM.md) &emsp; 29 December 2026, 12:55–12:58 UTC
## Reproduce offline

Use Python 3.9 or later from this directory. No dependencies, network access or wallet are required.

```sh
python3 -B verify.py
python3 -B calculate.py
python3 -B calculate.py sequential
```

[Inputs](data/) &emsp; [Calculated tables](tables/) &emsp; [File checksums](SHA256SUMS)

Original materials are licensed under [Apache 2.0](LICENSE). See [NOTICE](NOTICE) for scope and attribution.
