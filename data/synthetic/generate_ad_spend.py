#!/usr/bin/env python3
"""Generate SYNTHETIC daily ad-campaign performance data for ad-spend-reduction-demo.

All campaigns, advertisers, channels and numbers are fictional and generated from a
fixed seed. Output is written ONLY to <project>/data/synthetic/ and existing files
are never overwritten unless --force is passed.

Usage:
    python generate_ad_spend.py [--out DIR] [--seed 20261218] [--force]
"""
from pathlib import Path
import argparse, csv, json, os, random
from datetime import date, timedelta

DEFAULT_OUT = str(Path(__file__).resolve().parent)
SEED = 20261218
START = date(2026, 9, 7)   # Monday
WEEKS = 12

CHANNELS = {
    # channel: (avg cpm, avg ctr, avg click->conv rate, avg order value)
    "Search":        (38.0, 0.045, 0.080, 70.0),
    "Social":        (11.0, 0.012, 0.035, 65.0),
    "Display":       (4.5,  0.006, 0.040, 75.0),
    "Video":         (10.0, 0.015, 0.060, 80.0),
    "Shopping":      (22.0, 0.030, 0.060, 85.0),
    "Email":         (6.0,  0.025, 0.050, 60.0),
}
# profile drives performance: healthy | high_cpa (few conversions) | low_ctr | fatiguing (decays over time) | improving
CAMPAIGNS = [
    # id, campaign name, fictional advertiser, channel, objective, profile, daily budget
    ("CMP-001", "Aurora Trail Running - Brand Search",        "Aurora Trail Running Co.",   "Search",   "Sales",     "healthy",    180),
    ("CMP-002", "Aurora Trail Running - Trail Season Social", "Aurora Trail Running Co.",   "Social",   "Sales",     "high_cpa",   220),
    ("CMP-003", "Harborlight Home Goods - Retarget Display",  "Harborlight Home Goods",     "Display",  "Sales",     "low_ctr",    150),
    ("CMP-004", "Harborlight Home Goods - Holiday Shopping",  "Harborlight Home Goods",     "Shopping", "Sales",     "healthy",    260),
    ("CMP-005", "Maple & Quill Stationery - Prospecting",     "Maple & Quill Stationery",   "Social",   "Leads",     "healthy",    120),
    ("CMP-006", "Maple & Quill Stationery - Video Launch",    "Maple & Quill Stationery",   "Video",    "Awareness", "high_cpa",   200),
    ("CMP-007", "Brightfern Skincare - Newsletter Promo",     "Brightfern Skincare",        "Email",    "Sales",     "healthy",     60),
    ("CMP-008", "Brightfern Skincare - Generic Search",       "Brightfern Skincare",        "Search",   "Sales",     "fatiguing",  240),
    ("CMP-009", "Cobalt Kite Outdoor - Display Awareness",    "Cobalt Kite Outdoor",        "Display",  "Awareness", "low_ctr",    130),
    ("CMP-010", "Cobalt Kite Outdoor - Shopping Core",        "Cobalt Kite Outdoor",        "Shopping", "Sales",     "healthy",    210),
    ("CMP-011", "Lumen & Loom Apparel - Fall Social",         "Lumen & Loom Apparel",       "Social",   "Sales",     "fatiguing",  190),
    ("CMP-012", "Lumen & Loom Apparel - Search Nonbrand",     "Lumen & Loom Apparel",       "Search",   "Sales",     "healthy",    230),
    ("CMP-013", "Pebble & Pine Furniture - Video Stories",    "Pebble & Pine Furniture",    "Video",    "Sales",     "improving",  170),
    ("CMP-014", "Pebble & Pine Furniture - Search Showroom",  "Pebble & Pine Furniture",    "Search",   "Leads",     "healthy",    140),
    ("CMP-015", "Saffron Circuit Gadgets - Launch Social",    "Saffron Circuit Gadgets",    "Social",   "Sales",     "high_cpa",   250),
    ("CMP-016", "Saffron Circuit Gadgets - Shopping Deals",   "Saffron Circuit Gadgets",    "Shopping", "Sales",     "improving",  200),
    ("CMP-017", "Tidewater Coffee Roasters - Email Welcome",  "Tidewater Coffee Roasters",  "Email",    "Leads",     "healthy",     40),
    ("CMP-018", "Tidewater Coffee Roasters - Display Banner", "Tidewater Coffee Roasters",  "Display",  "Sales",     "healthy",     90),
]

DAILY_COLS = ["record_id","date","week_index","week_start","campaign_id","campaign_name","advertiser",
              "channel","objective","performance_profile","daily_budget_usd","spend_usd","impressions",
              "clicks","conversions","revenue_usd","ctr","conversion_rate","cpc_usd","cpa_usd","roas",
              "is_synthetic"]

def r6(x): return "" if x is None else f"{x:.6f}"
def r2(x): return "" if x is None else f"{x:.2f}"

def derive(spend, imp, clk, conv, rev):
    ctr = clk / imp if imp else None
    cvr = conv / clk if clk else None
    cpc = spend / clk if clk else None
    cpa = spend / conv if conv else None
    roas = rev / spend if spend else None
    return ctr, cvr, cpc, cpa, roas

def generate(seed):
    rng = random.Random(seed)
    rows = []
    n = 0
    for (cid, name, adv, ch, obj, prof, budget) in CAMPAIGNS:
        cpm, ctr0, cvr0 = CHANNELS[ch][:3]
        cpm *= rng.uniform(0.85, 1.15)
        ctr0 *= rng.uniform(0.85, 1.15)
        cvr0 *= rng.uniform(0.85, 1.15)
        aov = CHANNELS[ch][3] * rng.uniform(0.85, 1.15)  # avg order value
        for d in range(WEEKS * 7):
            day = START + timedelta(days=d)
            wk = d // 7 + 1
            frac = d / (WEEKS * 7 - 1)
            dow = day.weekday()
            spend = budget * rng.uniform(0.80, 1.05) * (0.9 if dow >= 5 else 1.0)
            ctr, cvr = ctr0, cvr0
            if prof == "high_cpa":
                cvr_m, ctr_m = 0.22, 0.9
            elif prof == "low_ctr":
                cvr_m, ctr_m = 0.8, 0.3
            elif prof == "fatiguing":
                cvr_m, ctr_m = 1.1 - 0.85 * frac, 1.05 - 0.6 * frac
                spend *= 1.0 + 0.15 * frac
            elif prof == "improving":
                cvr_m, ctr_m = 0.7 + 0.6 * frac, 0.9 + 0.2 * frac
            else:
                cvr_m, ctr_m = 1.0, 1.0
            imp = int(spend / cpm * 1000 * rng.uniform(0.9, 1.1))
            clk = _binom(rng, imp, min(ctr * ctr_m, 0.5))
            conv = _binom(rng, clk, min(cvr * cvr_m, 0.9))
            rev = round(sum(aov * rng.uniform(0.6, 1.5) for _ in range(conv)), 2)
            spend = round(spend, 2)
            n += 1
            ctr_d, cvr_d, cpc_d, cpa_d, roas_d = derive(spend, imp, clk, conv, rev)
            rows.append({
                "record_id": f"ADS-{n:05d}", "date": day.isoformat(), "week_index": wk,
                "week_start": (day - timedelta(days=dow)).isoformat(),
                "campaign_id": cid, "campaign_name": name, "advertiser": adv, "channel": ch,
                "objective": obj, "performance_profile": prof, "daily_budget_usd": f"{budget:.2f}",
                "spend_usd": f"{spend:.2f}", "impressions": imp, "clicks": clk, "conversions": conv,
                "revenue_usd": f"{rev:.2f}", "ctr": r6(ctr_d), "conversion_rate": r6(cvr_d),
                "cpc_usd": r2(cpc_d), "cpa_usd": r2(cpa_d), "roas": "" if roas_d is None else f"{roas_d:.4f}",
                "is_synthetic": "true",
            })
    return rows

def _binom(rng, n, p):
    if n <= 0 or p <= 0: return 0
    if n < 60:
        return sum(rng.random() < p for _ in range(n))
    # normal approximation for speed
    mu, sd = n * p, (n * p * (1 - p)) ** 0.5
    return max(0, min(n, int(round(rng.gauss(mu, sd)))))

def weekly(rows):
    agg = {}
    for r in rows:
        k = (r["campaign_id"], r["week_index"])
        a = agg.setdefault(k, {c: r[c] for c in ["campaign_id","campaign_name","advertiser","channel","objective","performance_profile","week_index","week_start"]} | {"spend":0.0,"imp":0,"clk":0,"conv":0,"rev":0.0,"days":0})
        a["spend"] += float(r["spend_usd"]); a["imp"] += r["impressions"]; a["clk"] += r["clicks"]
        a["conv"] += r["conversions"]; a["rev"] += float(r["revenue_usd"]); a["days"] += 1
    out = []
    for i, k in enumerate(sorted(agg, key=lambda k: (k[1], k[0])), 1):
        a = agg[k]
        spend, rev = round(a["spend"], 2), round(a["rev"], 2)
        ctr, cvr, cpc, cpa, roas = derive(spend, a["imp"], a["clk"], a["conv"], rev)
        out.append({"weekly_id": f"ADW-{i:04d}", "week_index": a["week_index"], "week_start": a["week_start"],
            "days_in_week": a["days"], "campaign_id": a["campaign_id"], "campaign_name": a["campaign_name"],
            "advertiser": a["advertiser"], "channel": a["channel"], "objective": a["objective"],
            "performance_profile": a["performance_profile"], "spend_usd": f"{spend:.2f}",
            "impressions": a["imp"], "clicks": a["clk"], "conversions": a["conv"], "revenue_usd": f"{rev:.2f}",
            "ctr": r6(ctr), "conversion_rate": r6(cvr), "cpc_usd": r2(cpc), "cpa_usd": r2(cpa),
            "roas": "" if roas is None else f"{roas:.4f}", "is_synthetic": "true"})
    return out

def summary(rows):
    agg = {}
    for r in rows:
        a = agg.setdefault(r["campaign_id"], {c: r[c] for c in ["campaign_id","campaign_name","advertiser","channel","objective","performance_profile"]} | {"spend":0.0,"imp":0,"clk":0,"conv":0,"rev":0.0,"zero_days":0,
            "first4_spend":0.0,"first4_conv":0,"last4_spend":0.0,"last4_conv":0})
        a["spend"] += float(r["spend_usd"]); a["imp"] += r["impressions"]; a["clk"] += r["clicks"]
        a["conv"] += r["conversions"]; a["rev"] += float(r["revenue_usd"]); a["zero_days"] += (r["conversions"] == 0)
        if r["week_index"] <= 4:
            a["first4_spend"] += float(r["spend_usd"]); a["first4_conv"] += r["conversions"]
        if r["week_index"] > WEEKS - 4:
            a["last4_spend"] += float(r["spend_usd"]); a["last4_conv"] += r["conversions"]
    recs = []
    for cid, a in agg.items():
        spend, rev = round(a["spend"], 2), round(a["rev"], 2)
        ctr, cvr, cpc, cpa, roas = derive(spend, a["imp"], a["clk"], a["conv"], rev)
        f_cpa = a["first4_spend"] / a["first4_conv"] if a["first4_conv"] else None
        l_cpa = a["last4_spend"] / a["last4_conv"] if a["last4_conv"] else None
        recs.append(a | {"spend": spend, "rev": rev, "ctr": ctr, "cvr": cvr, "cpc": cpc, "cpa": cpa, "roas": roas,
                         "first4_cpa": f_cpa, "last4_cpa": l_cpa})
    # channel benchmarks: median campaign CPA and median CTR within channel
    def median(xs):
        xs = sorted(x for x in xs if x is not None)
        if not xs: return None
        m = len(xs) // 2
        return xs[m] if len(xs) % 2 else (xs[m-1] + xs[m]) / 2
    bench = {}
    for ch in CHANNELS:
        cs = [x for x in recs if x["channel"] == ch]
        ref = [x for x in cs if x["performance_profile"] in ("healthy", "improving")] or cs
        bench[ch] = (median([x["cpa"] for x in ref]), median([x["ctr"] for x in ref]))
    out = []
    for a in sorted(recs, key=lambda x: x["campaign_id"]):
        med_cpa, med_ctr = bench[a["channel"]]
        reasons = []
        if a["cpa"] is not None and med_cpa and a["cpa"] > 1.5 * med_cpa:
            reasons.append(f"CPA {a['cpa']:.2f} > 1.5x channel reference CPA {med_cpa:.2f}")
        if a["ctr"] is not None and med_ctr and a["ctr"] < 0.5 * med_ctr:
            reasons.append(f"CTR {a['ctr']:.4f} < 0.5x channel reference CTR {med_ctr:.4f}")
        if a["roas"] is not None and a["roas"] < 1.0:
            reasons.append(f"ROAS {a['roas']:.2f} < 1.0 (revenue below spend)")
        if a["first4_cpa"] and a["last4_cpa"] and a["last4_cpa"] > 1.5 * a["first4_cpa"]:
            reasons.append(f"CPA rose from {a['first4_cpa']:.2f} (weeks 1-4) to {a['last4_cpa']:.2f} (weeks 9-12)")
        out.append({"campaign_id": a["campaign_id"], "campaign_name": a["campaign_name"], "advertiser": a["advertiser"],
            "channel": a["channel"], "objective": a["objective"], "performance_profile": a["performance_profile"],
            "total_spend_usd": f"{a['spend']:.2f}", "total_impressions": a["imp"], "total_clicks": a["clk"],
            "total_conversions": a["conv"], "total_revenue_usd": f"{a['rev']:.2f}", "days_with_zero_conversions": a["zero_days"],
            "ctr": r6(a["ctr"]), "conversion_rate": r6(a["cvr"]), "cpc_usd": r2(a["cpc"]), "cpa_usd": r2(a["cpa"]),
            "roas": "" if a["roas"] is None else f"{a['roas']:.4f}",
            "cpa_weeks_1_4_usd": r2(a["first4_cpa"]), "cpa_weeks_9_12_usd": r2(a["last4_cpa"]),
            "channel_reference_cpa_usd": r2(med_cpa),
            "flag_underperforming": "true" if reasons else "false", "flag_reasons": "; ".join(reasons),
            "is_synthetic": "true"})
    return out

def write_csv(path, rows, force):
    if os.path.exists(path) and not force:
        raise SystemExit(f"Refusing to overwrite existing file: {path} (use --force)")
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = generate(a.seed)
    wk = weekly(rows)
    sm = summary(rows)
    camps = [{"campaign_id": c[0], "campaign_name": c[1], "advertiser": c[2], "channel": c[3], "objective": c[4],
              "performance_profile": c[5], "daily_budget_usd": f"{c[6]:.2f}", "is_synthetic": "true"} for c in CAMPAIGNS]
    write_csv(os.path.join(a.out, "ad_campaign_daily.csv"), rows, a.force)
    write_csv(os.path.join(a.out, "ad_campaign_weekly.csv"), wk, a.force)
    write_csv(os.path.join(a.out, "campaign_summary.csv"), sm, a.force)
    write_csv(os.path.join(a.out, "campaigns.csv"), camps, a.force)
    meta = {"dataset": "ad-spend-reduction-demo synthetic ad campaign performance", "is_synthetic": True,
            "seed": a.seed, "start_date": START.isoformat(), "end_date": (START + timedelta(days=WEEKS*7-1)).isoformat(),
            "weeks": WEEKS, "campaigns": len(CAMPAIGNS), "daily_rows": len(rows), "weekly_rows": len(wk),
            "metric_definitions": {"ctr": "clicks / impressions", "conversion_rate": "conversions / clicks",
                "cpc_usd": "spend_usd / clicks", "cpa_usd": "spend_usd / conversions (blank when conversions = 0)",
                "roas": "revenue_usd / spend_usd"},
            "note": "performance_profile is the generator's ground-truth label for how each campaign was simulated; drop it if the analysis should discover issues itself."}
    p = os.path.join(a.out, "dataset_metadata.json")
    if os.path.exists(p) and not a.force: raise SystemExit(f"Refusing to overwrite {p}")
    json.dump(meta, open(p, "w"), indent=2)
    print(json.dumps(meta, indent=2))

if __name__ == "__main__":
    main()
