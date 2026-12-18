# ad-spend-reduction-demo

This repository is a proof-of-concept demo for an AI ad-spend reduction marketing project. It includes a small FastAPI application that serves the synthetic ad-spend data, alongside the Docker, CI, and deployment configuration.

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
- `main.py`: FastAPI endpoints for health, campaigns, underperforming campaigns, and channel summaries.
- `requirements.txt`: application and test dependencies.
- `.github/workflows/ci.yml`: GitHub Actions workflow that runs linting, tests, and dataset validation, then builds the Docker image without pushing it to a registry.
- `deploy/`: deployment notes and example hosting templates. Nothing in it deploys automatically.

All data is synthetic. No real advertising, client, or personal data is included.

## Check the dataset

Requires Python 3.

```bash
python3 data/synthetic/validate_datasets.py
```

## Run the application

Install dependencies and start the API locally:

```bash
python3 -m pip install -r requirements.txt
python3 -m uvicorn main:app --reload
```

The API is available at `http://localhost:8000`; interactive API documentation is at `/docs`. It reads campaign data directly from `data/synthetic/`. To run it in Docker, use `docker compose up --build`.
