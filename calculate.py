"""Rebuild the 28 December 2026 tables from public, address-minimized inputs.

Run with Python 3.9+ and no dependencies. All arithmetic is local. For the
sources, classification rule, units and rounding conventions see METHODS.md.
"""
import base64
import csv
import hashlib
import io
import json
import sys
from collections import Counter
from datetime import datetime
from decimal import Decimal as D, ROUND_CEILING, ROUND_HALF_UP, getcontext
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
getcontext().prec = 90
ONE, RATE, Q = 10**7, 10**12, 2**96
BONDS = {"CETES", "USTRY", "TESOURO", "CPCT"}
TITLES = {0: "active", 1: "active", 2: "on ice", 3: "on ice",
          4: "frozen", 5: "frozen", 6: "setup"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def read(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf-8"))


def rows(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def csv_text(table):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(table[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(table)
    return stream.getvalue()


def fmt(x, digits=7):
    return format(D(x), f".{digits}f")


def ceil(n, d):
    return -(-n // d)


def round_up(x):
    return int(x.to_integral_value(rounding=ROUND_CEILING))


def seconds(iso_utc):
    return int(datetime.fromisoformat(iso_utc.replace("Z", "+00:00")).timestamp())


def rates_at(reserve, timestamp, backstop):
    """Project one frozen snapshot to its own closing second, without a write."""
    old, curve = reserve["stored"], reserve["interestInputs"]
    b, d = int(old["b_rate"]), int(old["d_rate"])
    bs, ds = int(reserve["bShares"]), int(reserve["dShares"])
    supply, debt = bs * b // RATE, ceil(ds * d, RATE)
    dt = timestamp - int(old["last_time"])
    check(dt >= 0, "Negative accrual time")
    if not (dt and bs and debt):
        return b, d
    u = ONE if debt >= supply else ceil(debt * ONE, supply)
    target, mod = curve["util"], int(old["ir_mod"])
    base, first, second = curve["r_base"], curve["r_one"], curve["r_two"]

    def segment(delta, width, slope):
        return ceil(ceil(delta * ONE, width) * slope, ONE)

    if u <= target:
        ir = ceil((base + segment(u, target, first)) * mod, ONE)
    elif u <= 9_500_000:
        ir = ceil((base + first + segment(u - target, 9_500_000 - target, second)) * mod, ONE)
    else:
        ir = ceil((base + first + second) * mod, ONE)
        ir += segment(u - 9_500_000, 500_000, curve["r_three"])
    year_fraction = dt * RATE // 31_536_000
    d = ceil(d * (RATE + ceil(year_fraction * ir, ONE)), RATE)
    growth = ceil(ds * d, RATE) - debt
    if growth:
        b = (supply + growth - growth * backstop // ONE) * RATE // bs
    return b, d


def blend(inputs, tables, totals):
    inventory, bonds, loans, rates, audit = [], [], [], {}, []
    counts = Counter()
    exclusions = []
    close = seconds(inputs["snapshot"]["closedUTC"])
    for pool in inputs["pools"]:
        name, code, version = pool["name"], pool["status"], pool["version"]
        rs, positions = pool["reserves"], pool.get("positions", [])
        check([r["index"] for r in rs] == list(range(len(rs))), "Reserve order")
        counts[TITLES[code]] += 1
        check(rs or code == 6, "Missing live reserve list")
        if code == 6:
            check(not any(int(r["bShares"]) or int(r["dShares"]) for r in rs), "Setup balances")
        snapshot = {}
        for r in rs:
            sym = r["symbol"]
            if "stored" not in r:
                if sym in BONDS and code != 6:
                    check(int(r["bShares"]) == 0 and int(r["dShares"]) == 0,
                          "Additional RWA book requires position data")
                continue
            b, d = rates_at(r, close, pool["backstopTake1e7"])
            check((b, d) == (int(r["rateCheck"]["bRate"]), int(r["rateCheck"]["dRate"])),
                  "Rate mismatch for " + name + " " + sym)
            rates[name, sym] = b, d
            snapshot[str(r["index"])] = (b, d)
            check(r["decimals"] == 7, "Unexpected Blend scale")
            if not positions:
                continue
            idx = str(r["index"])

            def shares(field, debtors_only=False):
                return sum(int(p[field].get(idx, 0)) for p in positions
                           if not debtors_only or p["liabilities"])

            check(shares("liabilities") == int(r["dShares"]), "Reserve debt does not reconcile")
            audit.append(dict(pool=name, token=sym, debt_shares_accounts=shares('liabilities'),
                              debt_shares_pool=r["dShares"], reserve_debt=fmt(D(ceil(int(r["dShares"])*d, RATE))/ONE),
                              bond_shares_accounts=shares("collateral")+shares("supply") if sym in BONDS else "",
                              bond_shares_pool=r["bShares"] if sym in BONDS else "",
                              b_rate=b, d_rate=d))
            if sym in BONDS:
                bs = int(r["bShares"])
                check(shares("collateral") + shares("supply") == bs, "Bond supply does not reconcile")
                bonds.append(dict(pool=name, token=sym, factor_pct=fmt(D(r["cFactor"]) / 100000, 2),
                                  deposited=fmt(D(bs * b // RATE) / ONE),
                                  posted=fmt(D(shares("collateral") * b // RATE) / ONE),
                                  posted_by_debtors=fmt(D(shares("collateral", True) * b // RATE) / ONE)))
        cases = []
        for pos in positions:
            if not pos["liabilities"]:
                continue
            col = [rs[int(i)] for i, qty in pos["collateral"].items() if int(qty)]
            if not any(r["symbol"] in BONDS for r in col):
                continue
            pledge = {}
            for r in col:
                i = str(r["index"])
                raw = int(pos["collateral"][i]) * snapshot[i][0] // RATE
                pledge[r["symbol"]] = fmt(D(raw) / ONE)
            check(len(pos["liabilities"]) == 1, "Split a multi-debt position explicitly")
            i, raw = next(iter(pos["liabilities"].items()))
            due = D(ceil(int(raw) * snapshot[i][1], RATE)) / ONE
            asset = rs[int(i)]["symbol"]
            result = dict(pool=name, debt_asset=asset, debt=fmt(due), collateral=pledge)
            if not all(r["symbol"] in BONDS and r["cFactor"] > 0 for r in col):
                reason = "mixed collateral"
                if not any(r["symbol"] in BONDS and r["cFactor"] > 0 for r in col):
                    reason = "zero credit for bonds"
                exclusions.append(dict(**result, reason=reason))
                continue
            cases.append(f"{fmt(due)} {asset}")
            loans.append(result)
        inventory.append(dict(generation=version, pool=name, contract=pool["id"],
                              deployment_ledger=pool["deploymentLedger"], status=code,
                              label=inputs["statuses"][code],
                              reserves_in_order=" | ".join(r["symbol"] for r in rs) or "List unavailable",
                              qualifying_positions=len(cases) if rs else "", debt=" | ".join(cases)))
    tables["deployments"] = sorted(inventory, key=lambda x: (x["generation"], x["deployment_ledger"]))
    tables["reconciliation"] = audit
    tables["collateral"] = sorted(bonds, key=lambda x: (x["pool"], x["token"]))
    totals["blend"] = dict(statuses=dict(counts), generations=dict(Counter(p["version"] for p in inputs["pools"])),
                           unique=len({p["id"] for p in inputs["pools"]}), rates=len(rates),
                           position_rows=sum(len(p.get("positions", [])) for p in inputs["pools"]),
                           debtor_rows=sum(bool(x["liabilities"]) for p in inputs["pools"]
                                           for x in p.get("positions", [])), loans=loans,
                           excluded_bond_posters=exclusions)
    return next(x for x in loans if x["debt_asset"] == "USDC"), rates["Fixed v2.1", "USDC"][1]


def blend_costs(loan, flash_rate, venues, terms, tables, totals):
    due = D(loan["debt"])
    quote = []
    for token, p in venues["etherfuse"]["paths"].items():
        balance = D(loan["collateral"][token])
        check(due == D(p["targetUSDC"]), "Path output differs from debt")
        quote.append(dict(bond=token, units=fmt(balance), units_for_payoff=p["sourceNeeded"],
                          sufficient=balance >= D(p["sourceNeeded"]), all_units_to_usdc=p["wholeHoldingUSDC"],
                          week_usdc_both_directions=fmt(sum(D(v[1]) for v in p["dailyUSDCAndTrades"]))))
    tables["paths"] = quote
    base = D(venues["etherfuse"]["paths"]["CETES"]["sourceNeeded"])
    expense = D(terms["fixedUSDC"]) + due * D(terms["simpleApr"]) * terms["days"] / 365
    need = base * (due + expense) / due / (1 - D(terms["adverseMoveBp"]) / 10000)
    shares = ceil(int(due * ONE) * RATE, flash_rate)
    payoff = D(ceil(shares * flash_rate, RATE)) / ONE
    pair = venues["aquarius"]["cetes"]
    units = D(pair["tokenReserve"]) * payoff / (D(pair["usdcReserve"]) - payoff)
    units /= 1 - D(pair["feeBps"]) / 10000
    totals["blend_model"] = dict(gross_usdc=fmt(due * terms["grossSpreadBp"] / 10000),
                                expenses_usdc=fmt(expense), break_even_cetes=fmt(need),
                                flash_repayment=fmt(payoff), flash_cetes=fmt(D(round_up(units * ONE)) / ONE))


def check_tokens(t, custody, pool):
    """Match the HOT identifiers to XDR contract values and Stellar StrKeys."""
    import binascii
    alphabet = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
    near, stellar = custody["near"], custody["stellar"]
    check(near["hash"] == t["hash"] and near["height"] == t["height"], "Different NEAR blocks")
    for sym, token in t["tokens"].items():
        mt = token["nep245"]
        prefix, bridge, name = mt["token_id"].split(":")
        chain, encoded = name.split("_")
        check((mt["contract_id"], prefix, bridge, int(chain)) ==
              ("intents.near", "nep245", "v2_1.omni.hot.tg", near["bridgeChainId"]), "HOT namespace")
        value = 0
        for char in encoded:
            value = value * 58 + alphabet.index(char)
        data = bytes(len(encoded) - len(encoded.lstrip("1"))) + value.to_bytes((value.bit_length()+7)//8, "big")
        check(len(data) == 40 and data[:8] == bytes.fromhex("0000001200000001"), "Expected contract SCVal")
        versioned = b"\x10" + data[8:]
        checksum = binascii.crc_hqx(versioned, 0).to_bytes(2, "little")
        check(base64.b32encode(versioned + checksum).decode() == token["stellar"], sym + " token")
    check(pool["token0"] == t["tokens"]["USDC"]["stellar"] and
          pool["token1"] == t["tokens"]["deJAAA"]["stellar"] == stellar["deJAAA"]["contract"], "Pair")
    check((t["tokens"]["USDC"]["decimals"], stellar["deJAAA"]["decimals"]) == (7, 18), "Pair scale")
    supply, hot, balance = near["custodyViews"]
    check(supply["args"]["token_id"] == t["tokens"]["deJAAA"]["nep245"]["token_id"], "Intents asset")
    check(hot["value"] == stellar["treasuryDeJAAAraw"], "Historical treasury comparison")
    check(int(supply["value"]) <= int(balance["value"]) <= int(hot["value"]), "Nested balances")
    for dep in near["deployments"]:
        m = next(m for m in t["markets"] if m["market"] == dep["market"])
        check(dep["currentCodeHash"] == dep["october"]["code_hash"] == m["codeHash"], "Code identity")
        check(int(dep["intentsDeJAAAraw"]) == D(m["totalPosted"])*10**18, "Market custody")


def templar(t, tables, totals):
    loans, series, markets = [], [], []
    for m in t["markets"]:
        check(m["borrow"] == "USDC", "Borrow asset")
        ps = m["positions"]
        check(D(m["totalPosted"]) == sum(D(p["posted"]) for p in ps), "Collateral mismatch")
        check(D(m["principal"]) == sum(D(p["principal"]) for p in ps), "Principal mismatch")
        if "principalHistory" in m:
            h = m["principalHistory"]
            series.append(h)
            change = sum(D(x["principalChangeUSDC"]) for x in h["changes"])
            check(D(h["startingPrincipal"]) + change == D(m["principal"]), "Sampled principal")
        markets.append(dict(market=m["market"], asset=m["collateral"], positions=len(ps),
                            posted=m["totalPosted"], principal=m["principal"],
                            liability=fmt(sum(D(p[k]) for p in ps for k in ("principal","interest","fees","pending")))))
        for p in ps:
            debt = sum(D(p[field]) for field in ("principal", "interest", "fees", "pending"))
            loans.append(dict(market=m["market"], account=p["borrower"], asset=m["collateral"],
                              posted=p["posted"], principal=p["principal"], interest=p["interest"],
                              fees=p["fees"], pending=p["pending"], liability=fmt(debt)))
    loans.sort(key=lambda x: -D(x["principal"]))
    total = sum(D(x["principal"]) for x in loans)
    top = sum(D(x["principal"]) for x in loans[:3])
    for loan in loans:
        loan["principal_pct"] = fmt(100*D(loan["principal"])/total, 6)
    tables["markets"] = markets
    tables["loans"] = loans
    totals["templar"] = dict(
        markets=len(t["markets"]), accounts=len({x["account"] for x in loans}), positions=len(loans),
        principal=fmt(total), liability=fmt(sum(D(x["liability"]) for x in loans)),
        top_three=fmt(top), top_pct=fmt(100*top/total, 4), rest=fmt(total-top),
        by_asset={sym: fmt(sum(D(x["principal"]) for x in loans if x["asset"] == sym))
                  for sym in sorted(t["tokens"]) if sym != "USDC"},
        samples=sum(h["observationsAfterCutoffIncludingCurrent"] for h in series),
        changes=sum(len(h["changes"]) for h in series),
        change=fmt(total-sum(D(h["startingPrincipal"]) for h in series)))
    return loans[:3]


def bridge(totals):
    events = rows("withdrawals")
    payouts, times, refuel, one_bp = [], [], 0, 0
    for r in events:
        debit, credit = int(r["intents_debit_raw"]), int(r["stellar_credit_raw"])
        duration = seconds(r["stellar_close_utc"]) - D(r["intents_burn_ns"])/10**9
        check(duration > 0 and int(r["hot_burn_ns"]) > int(r["intents_burn_ns"]), "Withdrawal timing")
        times.append(duration)
        payouts.append(D(credit)/10**18)
        if int(r["via_refuel"]):
            refuel += 1
            one_bp += debit-credit == debit//10000
        else:
            check(debit == credit, "Direct withdrawal deduction")
    totals["bridge"] = dict(count=len(events), refuel=refuel, refuel_one_bp=one_bp,
                            sum_dejaaa=fmt(sum(payouts), 18), max_dejaaa=fmt(max(payouts), 18),
                            seconds_min_median_max=[fmt(x, 2) for x in (min(times), median(times), max(times))])


def sqrt_limit(tick):
    """Q96 for the positive even ticks used here. Round reciprocal factors to Q128."""
    check(tick > 0 and tick % 2 == 0, "Outside this snapshot's tick domain")
    x = 2**128
    for i in range(1, tick.bit_length()):
        if tick & (1 << i):
            factor = D(2**128) / D("1.0001")**(2**(i-1))
            x = (x * int(factor.to_integral_value(rounding=ROUND_HALF_UP))) >> 128
    return ceil((2**256 - 1) // x, 2**32)


def replay(pool, tables, totals):
    """Both swap directions. One USDC-in swap crosses the observed 252810 tick."""
    records = rows("swaps")
    evidence = pool["replayCheck"]
    digest = hashlib.sha256()
    sales, ledgers = [], set()
    s = int(evidence["initialSqrtPriceX96"])
    edge = sqrt_limit(pool["range"]["crossedPositionTicks"][1])
    last = 0
    check(pool["feeMillionths"] == 500, "Expected 5 bp fee")
    for r in records:
        ledger, a, b, liq = (int(r[k]) for k in ("ledger", "usdc_raw", "dejaaa_raw", "liquidity"))
        check(last <= ledger <= pool["ledger"] and a*b < 0 and liq > 0, "Bad swap")
        ledgers.add(ledger)
        last = ledger
        digest.update(f"{ledger},{r['transaction']},{a},{b},{liq}\n".encode())
        if a < 0:
            end = s + (b*9995//10000)*Q//liq
            error = (liq*Q*(end-s))//(s*end) + a
            sales.append((r["closed_utc"][:10], -a))
        else:
            if ledger == evidence["crossingLedger"]:
                prior = int(pool["range"]["netMintedLiquidity"])
                net = ceil(prior*Q*(s-edge), s*edge)
                a -= ceil(net*10000, 9995)
                b += prior*(s-edge)//Q
                s = edge
            end = ceil(liq*Q*s, liq*Q+(a*9995//10000)*s)
            error = liq*(s-end)//Q + b
        check(error == 0, "Swap mismatch at ledger " + str(ledger))
        s = end
    check(digest.hexdigest() == evidence["orderedInputSHA256"], "Event sequence digest")
    check(s == int(pool["slot0"]["sqrt_price_x96"]), "End price mismatch")
    check((len(records), len(ledgers)) == (evidence["eventsChecked"], evidence["ledgers"]), "History length")
    window = []
    for start, stop in ((sales[0][0], "2026-12-29"), ("2026-11-28", "2026-12-28"),
                        ("2026-12-21", "2026-12-28")):
        values = [D(q)/ONE for d, q in sales if start <= d < stop]
        window.append(dict(from_utc=start, until_exclusive_utc=stop if start != sales[0][0] else pool["history"]["throughUTC"],
                           sales=len(values), usdc_out=fmt(sum(values)), maximum=fmt(max(values)),
                           median=fmt(median(values))))
    tables["sales"] = window
    totals["replay"] = dict(swaps=len(records), ledgers=len(ledgers), sales=len(sales),
                            max_sale=window[0]["maximum"], last_30_days=window[1]["usdc_out"])


class Range:
    """USDC out for deJAAA in. No price extrapolation above the observed range."""

    def __init__(self, p):
        self.s = int(p["slot0"]["sqrt_price_x96"])
        self.liquidity = int(p["liquidity"])
        spacing = p["tickSpacing"]
        initialized = sorted((256*word["k"][1]+bit)*spacing for word in p["wordsReturned"]
                             for bit in range(256) if int(word["v"]) & (1 << bit))
        lo, hi = p["range"]["startTick"], p["range"]["endTick"]
        check(initialized == [lo, hi] and sqrt_limit(lo) < self.s < sqrt_limit(hi), "Range mismatch")
        check(self.liquidity == int(p["range"]["netMintedLiquidity"]), "Liquidity mismatch")
        end_word = ((p["slot0"]["tick"] // spacing // 256 + 1)*256 - 1)*spacing
        check(end_word == 253430 and end_word < hi, "Unexpected bitmap boundary")
        self.ends = [sqrt_limit(end_word), sqrt_limit(hi)]
        self.cash = D(p["tokenBalancesRaw"]["balance0"])/ONE
        self.spot = (D(Q)/self.s)**2 * 10**11

    def sell(self, raw, start=None, liquidity=None):
        s, liq, output = start or self.s, liquidity or self.liquidity, 0
        for limit in self.ends:
            if s >= limit or not raw:
                continue
            cost = ceil(ceil(liq*(limit-s), Q)*10000, 9995)
            if raw < cost:
                end = s + (raw*9995//10000)*Q//liq
                raw = 0
            else:
                end, raw = limit, raw-cost
            output += (liq*Q*(end-s))//(s*end)
            s = end
        check(D(output)/ONE <= self.cash, "Reserve overdraw")
        return D(output)/ONE, s, raw


def economics(top, ref, pool, terms, tables, totals):
    venue = Range(pool)
    nav = D(ref["lastPriceUpdate"]["tokenPrice"]) / 10**ref["priceScale"]
    cap, _, unfilled = venue.sell(10**30)
    half = int(venue.liquidity * D(terms["reducedLiquidityFraction"]))
    stress = 1 - D(terms["stressProceedsLossBp"])/10000

    def delivered(q):
        return q - q*terms["bridgeBp"]//10000

    def lot(due, bp):
        return round_up(due * 10**18 / (nav*(1 - D(bp)/10000)))

    def hurdle(due, stressed):
        days = terms["stressDays" if stressed else "baseDays"]
        return due * (1 + D(terms["otherExpenseBp"])/10000 + D(terms["simpleApr"])*days/365) + D(terms["fixedUSDC"])

    def breakeven(due, posted, stressed):
        # Smallest gross token quantity whose proceeds cover the all-in hurdle.
        target = hurdle(due, stressed) / (stress if stressed else 1)
        if venue.sell(delivered(posted))[0] < target:
            return ""
        low, high = 0, posted
        while high - low > 1:
            mid = (low+high)//2
            if venue.sell(delivered(mid))[0] >= target:
                high = mid
            else:
                low = mid
        check(venue.sell(delivered(high))[2] == 0, "Threshold beyond range")
        return fmt((1 - due * 10**18 / (high*nav))*10000, 4)

    limits, single, both, smaller = [], [], [], []
    for case in top:
        name, due = case["account"], D(case["liability"])
        check(case["asset"] == "deJAAA", "Only deJAAA priced")
        posted = int(D(case["posted"])*10**18)
        base, adverse = hurdle(due, False), hurdle(due, True)
        if due < cap:
            smaller.append(case)
        limits.append(dict(account=name, liability=fmt(due), outside_cost_1d=fmt(base-due, 4),
                           outside_cost_7d=fmt(adverse-due, 4), required_usdc_1d=fmt(base, 4),
                           cash_gap=fmt(max(0, due-venue.cash)), range_gap=fmt(max(0, due-cap)),
                           break_even_bp=breakeven(due, posted, False),
                           stress_break_even_bp=breakeven(due, posted, True)))
        for bp in terms["discountsBp"]:
            qty = lot(due, bp)
            check(qty <= posted, "Dealer lot exceeds posted balance")
            units = delivered(qty)
            out, _, rest = venue.sell(units)
            thin, _, remaining = venue.sell(units, liquidity=half)
            single.append(dict(
                account=name, discount_bp=bp, gross_dejaaa=fmt(D(qty)/10**18, 18),
                owner_retains=fmt(D(posted-qty)/10**18, 18), delivered=fmt(D(units)/10**18, 18),
                whole_lot_bid_needed=fmt(base*10**18/units, 9),
                unfilled_dejaaa=fmt(D(rest)/10**18, 18),
                full_sale_usdc=fmt(out) if not rest else "",
                avg_usdc_per_unit=fmt(out*10**18/units, 9) if not rest else "",
                net_1d=fmt(out-base, 4) if not rest else "",
                net_bp_on_debt=fmt((out-base)*10000/due, 4) if not rest else "",
                net_stress=fmt(out*stress-adverse, 4) if not rest else "",
                half_depth_1d=fmt(thin-base, 4) if not remaining else "",
                half_depth_stress=fmt(thin*stress-adverse, 4) if not remaining else ""))
    first, second = sorted(smaller, key=lambda x: D(x["liability"]))
    for bp in terms["discountsBp"]:
        state, proceeds = venue.s, []
        for pos in (first, second):
            out, state, rest = venue.sell(delivered(lot(D(pos["liability"]), bp)), start=state)
            check(rest == 0, "Incomplete sequential trade")
            proceeds.append(out)
        base, adverse = (sum(hurdle(D(p["liability"]), flag) for p in smaller) for flag in (False, True))
        both.append(dict(discount_bp=bp, first=first["account"], first_usdc=fmt(proceeds[0]),
                         second=second["account"], second_usdc=fmt(proceeds[1]), total_usdc=fmt(sum(proceeds)),
                         net_1d=fmt(sum(proceeds)-base, 4), net_stress=fmt(sum(proceeds)*stress-adverse, 4)))
    tables.update(thresholds=limits, dealer=single, sequential=both)
    totals["pricing"] = dict(nav_usd=fmt(nav, 14), spot_usdc=fmt(venue.spot), below_bp=fmt((1-venue.spot/nav)*10000, 2),
                             cash_usdc=fmt(venue.cash), to_edge_dejaaa=fmt(D(10**30-unfilled)/10**18, 18),
                             cap_usdc=fmt(cap), smaller_principal=fmt(sum(D(p["principal"]) for p in smaller)))


def build():
    tables, totals = {}, {}
    v, terms, t, c = (read(n) for n in ("venues", "assumptions", "templar", "custody"))
    check(D(terms["usdPerUSDC"]) == 1, "This model assumes USDC parity")
    loan, rate = blend(read("blend"), tables, totals)
    blend_costs(loan, rate, v, terms["blend"], tables, totals)
    check_tokens(t, c, v["sushi"])
    top = templar(t, tables, totals)
    bridge(totals)
    replay(v["sushi"], tables, totals)
    economics(top, c["centrifuge"], v["sushi"], terms["templar"], tables, totals)
    e = read("comparisons")["ethereumMainnet"]
    sale = e["keyringSale"]
    check(e["keyringRequest"]["requestId"] == e["keyringFinalized"]["requestId"], "Receipt ID")
    totals["keyring"] = dict(unassigned_usdc=fmt(D(sale["buyerFundingUSDC"]) -
                               sum(D(sale[x]) for x in ("repayUSDC", "sellerNetUSDC", "feeLegUSDC")), 6))
    return tables, totals


if __name__ == "__main__":
    result, summary = build()
    if len(sys.argv) == 1:
        print(json.dumps(summary, indent=2))
    elif len(sys.argv) == 2 and sys.argv[1] in result:
        print(csv_text(result[sys.argv[1]]), end="")
    else:
        sys.exit("Usage: python3 calculate.py [" + "|".join(result) + "]")
