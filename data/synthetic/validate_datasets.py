#!/usr/bin/env python3
"""Validate the SYNTHETIC dataset for ad-spend-reduction-demo (read-only).

Paths are resolved relative to this file, so the check runs from any working
directory and inside a checkout of this repository alone. Uses only the Python
standard library. Exits with status 1 if any check fails.
"""
import csv, hashlib, json, os, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent          # <project>/data/synthetic
PROJECT = HERE.parent.parent                    # repository root
results = []

def check(name, cond, detail=""):
    results.append((bool(cond), name, detail))

def rd(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def close(a, b, tol):
    return abs(a - b) <= tol

def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def scan_personal_data():
    email_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    phone_re = re.compile(r"\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b")
    hits = []
    for p in HERE.rglob("*"):
        if not p.is_file() or p.suffix == ".pyc" or "__pycache__" in p.parts:
            continue
        t = p.read_text(encoding="utf-8", errors="ignore")
        for e in email_re.findall(t):
            if e.split("@")[1] not in ("example.com", "example.org", "example.net"):
                hits.append((str(p.relative_to(HERE)), e))
        for ph in phone_re.findall(t):
            if "555-01" not in ph:
                hits.append((str(p.relative_to(HERE)), ph))
    check("no non-reserved emails or phone numbers in this project's data files", not hits, f"hits={hits[:5]}")

def finish():
    for ok, name, detail in results:
        print(("PASS" if ok else "FAIL"), "-", name, ("| " + detail) if detail else "")
    passed = sum(ok for ok, *_ in results)
    print(f"\n{passed}/{len(results)} checks passed")
    sys.exit(0 if passed == len(results) else 1)

ADS = HERE
daily = rd(ADS / "ad_campaign_daily.csv"); weekly = rd(ADS / "ad_campaign_weekly.csv")
summ = rd(ADS / "campaign_summary.csv"); camps = rd(ADS / "campaigns.csv")
check("ads daily rows == 18 campaigns x 84 days", len(daily) == 18 * 84, str(len(daily)))
check("ads daily record_id unique", len({r["record_id"] for r in daily}) == len(daily))
check("ads (campaign,date) unique", len({(r["campaign_id"], r["date"]) for r in daily}) == len(daily))
check("ads weekly rows == 18 x 12", len(weekly) == 216, str(len(weekly)))
check("ads summary rows == 18", len(summ) == 18 and len(camps) == 18)
dates = sorted({r["date"] for r in daily})
check("ads 84 distinct dates, 12 weeks", len(dates) == 84 and len({r["week_index"] for r in daily}) == 12, f"{dates[0]}..{dates[-1]}")
check("ads schema consistent (all daily rows have same columns, no missing keys)",
      all(tuple(r.keys()) == tuple(daily[0].keys()) and None not in r.values() for r in daily))
bad = 0; zero_conv = 0; zero_blank_ok = 0
for r in daily + weekly:
    s, imp, clk, cv, rev = float(r["spend_usd"]), int(r["impressions"]), int(r["clicks"]), int(r["conversions"]), float(r["revenue_usd"])
    if not (0 <= cv <= clk <= imp and s >= 0 and rev >= 0): bad += 1
    if imp and r["ctr"] and not close(float(r["ctr"]), clk / imp, 1e-6): bad += 1
    if clk and r["conversion_rate"] and not close(float(r["conversion_rate"]), cv / clk, 1e-6): bad += 1
    if clk and r["cpc_usd"] and not close(float(r["cpc_usd"]), s / clk, 0.0051): bad += 1
    if cv == 0:
        zero_conv += 1
        if r["cpa_usd"] == "": zero_blank_ok += 1
        else: bad += 1
    elif not close(float(r["cpa_usd"]), s / cv, 0.0051): bad += 1
    if s and r["roas"] and not close(float(r["roas"]), rev / s, 1e-4): bad += 1
check("ads metric arithmetic (CTR, CVR, CPC, CPA, ROAS) on daily+weekly", bad == 0, f"mismatches={bad}")
check("ads zero-conversion rows have blank CPA", zero_conv == zero_blank_ok, f"{zero_conv} zero-conversion rows")
agg = {}
for r in daily:
    k = (r["campaign_id"], r["week_index"]); a = agg.setdefault(k, [0.0, 0, 0, 0])
    a[0] += float(r["spend_usd"]); a[1] += int(r["impressions"]); a[2] += int(r["clicks"]); a[3] += int(r["conversions"])
wb = sum(1 for w in weekly if not (close(float(w["spend_usd"]), agg[(w["campaign_id"], w["week_index"])][0], 0.011)
         and [int(w["impressions"]), int(w["clicks"]), int(w["conversions"])] == agg[(w["campaign_id"], w["week_index"])][1:]))
check("ads weekly totals == sum of daily", wb == 0, f"mismatches={wb}")
flagged = [r["campaign_id"] for r in summ if r["flag_underperforming"] == "true"]
profiles_bad = {r["campaign_id"] for r in summ if r["performance_profile"] in ("high_cpa", "low_ctr", "fatiguing")}
check("ads underperforming campaigns flagged", len(flagged) >= 4, f"flagged={flagged}")
check("ads flags align with simulated bad profiles", set(flagged) == profiles_bad, f"bad profiles={sorted(profiles_bad)}")
check("ads is_synthetic column true everywhere", all(r["is_synthetic"] == "true" for r in daily + weekly + summ + camps))

scan_personal_data()
finish()
