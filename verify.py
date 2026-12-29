"""Verify the frozen research package offline. Python 3.9+, standard library."""
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from decimal import Decimal as D
from pathlib import Path

from calculate import ROOT, TITLES, build, check, csv_text, read


def integrity():
    expected = {}
    manifest = ROOT / "SHA256SUMS"
    for line in manifest.read_text(encoding="utf-8").splitlines():
        digest, name = line.split("  ", 1)
        path = ROOT / name
        check(not Path(name).is_absolute() and ROOT in path.resolve().parents and
              name not in expected and not path.is_symlink(), "Invalid path in manifest")
        check(re.fullmatch("[0-9a-f]{64}", digest), "Invalid checksum")
        expected[name] = digest
    required = {"README.md", "SOURCES.md", "METHODS.md", "RESULTS.md", "NOTICE",
                "Unborrow-RWA-Exit-Feasibility.pdf", "calculate.py", "verify.py"}
    for subdir in ("figures", "tables", "data"):
        required.update(p.relative_to(ROOT).as_posix() for p in (ROOT / subdir).iterdir()
                        if p.is_file() and not p.name.startswith("."))
    check(required <= set(expected), "Unlisted research file or incomplete manifest")
    for name, digest in expected.items():
        check(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, "Hash mismatch: " + name)
    print(f"PASS  {len(expected)} file checksums")


def audit():
    tables, summary = build()
    for name, table in tables.items():
        saved = ROOT / "tables" / (name + ".csv")
        check(saved.read_bytes() == csv_text(table).encode("utf-8"), "Rebuild differs: " + name)
    check(summary == json.loads((ROOT / "tables" / "summary.json").read_text(encoding="utf-8")),
          "Summary differs")
    b = read("blend")
    check(b["snapshot"]["ledger"] == 66233502 and sum(b["batchKeys"]) == 456 and
          b["returnedKeys"] == 416 and summary["blend"]["unique"] == 30, "Blend sample")
    for version, counts in [("v1", (0, 6, 3, 8)), ("v2", (0, 4, 3, 5)), ("v2.1", (1, 0, 0, 0))]:
        census = Counter(TITLES[p["status"]] for p in b["pools"] if p["version"] == version)
        check(tuple(census[x] for x in ("active", "on ice", "frozen", "setup")) == counts, version)
    check(len(tables["reconciliation"]) == 17 and len(tables["collateral"]) == 7 and
          summary["blend"]["rates"] == 20 and summary["blend"]["position_rows"] == 77 and
          summary["blend"]["debtor_rows"] == 39, "Blend reconciliation")
    matches = {(r["pool"], r["status"], r["debt"]) for r in tables["deployments"] if r["debt"]}
    check(matches == {("Orbit", 4, "7.0566342 oUSD"), ("Etherfuse", 4, "522.4419932 USDC")}, "Blend debt")
    excluded = {(r["pool"], r["debt"], r["debt_asset"]) for r in summary["blend"]["excluded_bond_posters"]}
    check(excluded == {("YieldBlox", "6.1940008", "EURC"), ("Etherfuse", "3.1024864", "USTRY")},
          "Excluded debtors with bonds")
    print("PASS  Blend | 30 deployments, 17 debt reserves, 7 bond reserves, 2 qualifying positions")
    t = summary["templar"]
    check(read("templar")["height"] == 231067792 and
          (t["markets"], t["positions"], t["accounts"]) == (7, 12, 10), "Templar sample")
    check((t["principal"], t["liability"], t["top_pct"]) ==
          ("3557679.4092564", "3594000.0446061", "99.9968"), "Templar totals")
    check(summary["bridge"]["count"] == 19 and summary["bridge"]["refuel_one_bp"] == 15 and
          summary["bridge"]["seconds_min_median_max"][1] == "13.85", "Bridge observations")
    print("PASS  Templar | 12 positions, token mapping, custody and 19 completed withdrawals")
    check(summary["replay"]["swaps"] == 1897 and summary["replay"]["sales"] == 917 and
          summary["replay"]["last_30_days"] == "16245.4564237", "Sushi history")
    check(summary["pricing"]["cap_usdc"] == "2165908.3210235" and
          tables["thresholds"][0]["cash_gap"] == "921312.9245552", "Capacity")
    scenarios = {(r["account"], r["discount_bp"]): r for r in tables["dealer"]}
    check(all(r["net_1d"] == "" and D(r["unfilled_dejaaa"]) > 0
              for r in tables["dealer"] if r["account"] == "N6"), "Incomplete sales")
    check(scenarios["N5", 200]["net_1d"] == "67.2540" and
          scenarios["N5", 300]["half_depth_stress"] == "-396.1795" and
          scenarios["N9", 300]["net_stress"] == "-1890.5894", "Standalone economics")
    pair = {r["discount_bp"]: r["net_1d"] for r in tables["sequential"]}
    check((pair[200], pair[300]) == ("-7417.2377", "-2376.4265"), "Shared liquidity")
    print("PASS  Sushi | 1,897 swaps, terminal price, maximum output and dealer scenarios")
    comp = read("comparisons")["stellarTestnet"]
    u = comp["unborrow"]
    check(D(u["capUSDC"]) == D(u["refundUSDC"]) + D(u["netUSDC"]) and
          not u["after"]["liabilities"] and u["status"] == "SUCCESS", "Testnet close")
    f = next(x["balanceChangesUSDC"] for x in comp["octarine"] if x["entry"] == "fill")
    check(D(f["vaultToAggregator"]) == D(f["fee"]) + D(f["netViaRouterToSeller"]), "Facility fill")
    check(summary["keyring"]["unassigned_usdc"] == "0.000001", "Keyring selected legs")
    for name in ("blend", "templar", "settlement"):
        svg = ET.parse(ROOT / "figures" / (name + ".svg")).getroot()
        check(svg.findtext("{*}title") and svg.findtext("{*}desc"), "SVG description")
    print(f"PASS  Comparisons, figure descriptions, {len(tables)} tables and summary")


if __name__ == "__main__":
    try:
        integrity()
        audit()
    except (OSError, ValueError, KeyError, ET.ParseError) as error:
        sys.exit("FAIL  " + str(error))
