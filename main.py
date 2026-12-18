import csv
from collections import defaultdict
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException

DATA_DIR = Path(__file__).parent / "data" / "synthetic"
app = FastAPI(title="Ad Spend Reduction Demo")


def read_csv(filename: str) -> list[dict[str, str]]:
    try:
        with (DATA_DIR / filename).open(newline="", encoding="utf-8") as csv_file:
            return list(csv.DictReader(csv_file))
    except OSError as exc:
        raise HTTPException(status_code=500, detail=f"Unable to read {filename}") from exc


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/campaigns")
def list_campaigns() -> list[dict[str, Any]]:
    campaigns = read_csv("campaigns.csv")
    return [
        {
            **campaign,
            "daily_budget_usd": float(campaign["daily_budget_usd"]),
            "is_synthetic": campaign["is_synthetic"].lower() == "true",
        }
        for campaign in campaigns
    ]


@app.get("/campaigns/underperforming")
def list_underperforming_campaigns() -> list[dict[str, Any]]:
    return [
        {
            "campaign_id": campaign["campaign_id"],
            "campaign_name": campaign["campaign_name"],
            "channel": campaign["channel"],
            "spend_usd": float(campaign["total_spend_usd"]),
            "roas": float(campaign["roas"]),
            "reasons": campaign["flag_reasons"],
        }
        for campaign in read_csv("campaign_summary.csv")
        if campaign["flag_underperforming"].lower() == "true"
    ]


@app.get("/channels/summary")
def summarize_channels() -> list[dict[str, Any]]:
    totals: dict[str, dict[str, float]] = defaultdict(
        lambda: {"spend_usd": 0.0, "revenue_usd": 0.0}
    )
    for campaign in read_csv("campaign_summary.csv"):
        channel = totals[campaign["channel"]]
        channel["spend_usd"] += float(campaign["total_spend_usd"])
        channel["revenue_usd"] += float(campaign["total_revenue_usd"])

    return [
        {
            "channel": name,
            "spend_usd": round(values["spend_usd"], 2),
            "revenue_usd": round(values["revenue_usd"], 2),
            "roas": round(values["revenue_usd"] / values["spend_usd"], 4),
        }
        for name, values in sorted(totals.items())
    ]
