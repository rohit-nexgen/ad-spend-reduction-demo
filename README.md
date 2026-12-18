# ad-spend-reduction-demo

This repository is a proof-of-concept demo for an AI ad-spend reduction marketing project. It contains a synthetic ad-spend dataset and the Docker, CI, and deployment configuration. It has no application code.

## What it includes

- `data/synthetic/`: synthetic campaign data for 18 fictional campaigns over 12 weeks, from 2026-09-07 to 2026-11-29.
  - `campaigns.csv`: campaign details.
  - `ad_campaign_daily.csv`: daily campaign metrics, 1,512 rows.
  - `ad_campaign_weekly.csv`: weekly campaign metrics, 216 rows.
  - `campaign_summary.csv`: totals and underperformance flags for each campaign.
  - `generate_ad_spend.py`: the script that generates the dataset from a fixed seed.
  - `validate_datasets.py`: checks the dataset.
  - `README.md` and `dataset_metadata.json`: the data card and dataset details.
- `Dockerfile`, `docker-compose.yml`, and `.dockerignore`: container configuration.
- `.github/workflows/ci.yml`: GitHub Actions workflow that runs linting, tests, and dataset validation, then builds the Docker image without pushing it to a registry.
- `deploy/`: deployment notes and example hosting templates. Nothing in it deploys automatically.

All data is synthetic. No real advertising, client, or personal data is included.

## Check the dataset

Requires Python 3.

```bash
python3 data/synthetic/validate_datasets.py
```

## Configuration

Copy `.env.example` to `.env` and fill in values locally. Never commit `.env` or API keys.

The container configuration expects an application that starts as `main:app` with Uvicorn and provides a `/health` endpoint. That application is not included in this proof of concept.
