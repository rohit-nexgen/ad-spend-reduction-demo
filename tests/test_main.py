from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_campaigns_are_loaded_from_synthetic_data() -> None:
    response = client.get("/campaigns")
    campaigns = response.json()

    assert response.status_code == 200
    assert len(campaigns) == 18
    assert campaigns[0]["campaign_id"] == "CMP-001"
    assert campaigns[0]["is_synthetic"] is True


def test_underperforming_campaigns_include_reasons() -> None:
    response = client.get("/campaigns/underperforming")
    campaigns = response.json()

    assert response.status_code == 200
    assert len(campaigns) == 7
    assert all(campaign["reasons"] for campaign in campaigns)
    assert campaigns[0]["campaign_id"] == "CMP-002"


def test_channel_summary_aggregates_spend_and_roas() -> None:
    response = client.get("/channels/summary")
    channels = response.json()

    assert response.status_code == 200
    assert {channel["channel"] for channel in channels} == {
        "Display",
        "Email",
        "Search",
        "Shopping",
        "Social",
        "Video",
    }
    search = next(channel for channel in channels if channel["channel"] == "Search")
    assert search["spend_usd"] > 0
    assert search["revenue_usd"] > search["spend_usd"]
    assert search["roas"] == round(search["revenue_usd"] / search["spend_usd"], 4)
