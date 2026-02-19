# Amazon Reviews Feedback Pipeline (Official APIs Only)

## Implementation Plan (before coding)
1. Build a Python CLI-first project (`review-pipeline`) with modular services for ingest, pull, backfill, status, export, and scheduler.
2. Implement SP-API authentication via LWA OAuth token + AWS SigV4 signing.
3. Persist ASIN/product metadata and Customer Feedback outputs in Postgres with JSONB raw payloads and idempotent upserts.
4. Add Alembic migrations + Docker Compose for local infrastructure.
5. Add retry/rate-limit-safe pull workflow, partial-failure handling, structured JSON logs, and per-ASIN success/failure counters.
6. Add unit tests for normalization/parsing and upsert paths.

## Exact SP-API endpoints used in this repo
Customer Feedback API v2024-06-01 endpoints implemented:
- `GET /customerFeedback/2024-06-01/reviewTopics` (ASIN-level topics with sentiment, occurrence %, impact, snippets when present)
- `GET /customerFeedback/2024-06-01/reviewTrends` (ASIN-level six-month topic trends)
- `GET /customerFeedback/2024-06-01/browseNodeReviewTopics` (browse-node benchmark topics; optional if browseNodeId mapping exists)
- `GET /customerFeedback/2024-06-01/browseNodeReviewTrends` (browse-node benchmark trends; optional if browseNodeId mapping exists)

Auth endpoint:
- `POST https://api.amazon.com/auth/o2/token` (LWA refresh-token exchange)

> No scraping, no HTML parsing, no browser automation, no CAPTCHA/bot evasion.

---

## Features
- CSV ASIN ingestion (`asin`, `marketplace_id` optional, `sku` optional, `brand` optional)
- Multi-marketplace config via `config.yml` (US included, extensible)
- SP-API pull pipeline for review topics/trends (official only)
- Postgres storage with raw JSONB for forward compatibility
- Idempotent upserts to avoid duplicates across repeated pulls
- Pull run tracking (`pull_runs`) with partial-failure support
- JSON structured logs
- Weekly scheduler mode (APScheduler) + cron example
- Dry-run mode for auth validation and pull planning
- CSV exporters for topics/trends
- Dashboard-ready SQL examples

## Repository structure
- `app/` source code
- `migrations/` Alembic migration scripts
- `scripts/` helper scripts and cron example
- `docker-compose.yml` Postgres + pgAdmin
- `.env.example` secrets template
- `data/sample_asins.csv` sample input

## Quick start
```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .[test]
cp .env.example .env
docker compose up -d postgres
alembic upgrade head
```

## Credentials and permissions
Populate `.env`:
- `LWA_CLIENT_ID`
- `LWA_CLIENT_SECRET`
- `LWA_REFRESH_TOKEN`
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_REGION`
- `SP_API_ENDPOINT`
- `DATABASE_URL`

You must request/enable SP-API access for relevant roles such as Brand Analytics / Selling Partner Insights in your Amazon developer account where applicable.

## Configuration
`config.yml`:
- `marketplaces.<CODE>.id`: marketplace ID (US preconfigured as `ATVPDKIKX0DER`)
- `marketplaces.<CODE>.weekly_cron`: cron schedule for built-in scheduler
- `pipeline.refresh_cadence`
- `pipeline.rate_limit_per_second`
- `features.paapi_summary` (stub flag)

## CLI
### Ingest ASINs
```bash
review-pipeline ingest asins --file data/sample_asins.csv
```

### Pull customer feedback
```bash
review-pipeline pull feedback --marketplace US
review-pipeline pull feedback --marketplace US --since 7d
review-pipeline pull feedback --marketplace US --dry-run
```

### Backfill
```bash
review-pipeline backfill --marketplace US --asins all
review-pipeline backfill --marketplace US --asins B000123456,B000654321
```

### Status
```bash
review-pipeline status
```

### Exports
```bash
review-pipeline export topics --format csv --out topics.csv
review-pipeline export trends --format csv --out trends.csv
```

### Scheduler mode
```bash
review-pipeline scheduler --config config.yml
```

## Data model
Required tables:
- `products` (`asin`, `marketplace_id`, `sku`, `brand`, `title`, `created_at`, `updated_at`)
- `review_topics` (`asin`, `marketplace_id`, `pulled_at`, `sentiment`, `topic`, `occurrence_pct`, `star_rating_impact`, `snippets_json`, `raw_json`)
- `review_trends` (`asin`, `marketplace_id`, `pulled_at`, `sentiment`, `topic`, `month`, `occurrence_pct`, `raw_json`)
- `pull_runs` (`run_id`, `started_at`, `finished_at`, `status`, `error_summary`)

## Dashboard-ready query examples
Top negative topics by occurrence for a brand:
```sql
SELECT p.brand, rt.topic, AVG(rt.occurrence_pct) AS avg_occurrence
FROM review_topics rt
JOIN products p
  ON p.asin = rt.asin
 AND p.marketplace_id = rt.marketplace_id
WHERE rt.sentiment = 'negative'
  AND p.brand = 'BrandA'
GROUP BY 1, 2
ORDER BY avg_occurrence DESC
LIMIT 20;
```

Topics with highest star rating impact:
```sql
SELECT asin, marketplace_id, topic, AVG(star_rating_impact) AS avg_impact
FROM review_topics
GROUP BY 1,2,3
ORDER BY avg_impact DESC
LIMIT 20;
```

Trend lines for a topic across last 6 months:
```sql
SELECT asin, marketplace_id, topic, month, occurrence_pct
FROM review_trends
WHERE topic = 'Battery'
  AND month >= date_trunc('month', now()) - interval '6 months'
ORDER BY asin, month;
```

## Optional PA-API module
`app/services/optional_paapi.py` is a feature-flagged stub. It is intentionally not enabled by default until legal/contractual eligibility and reliability are confirmed for your account.

## Testing
```bash
pytest
```

## Limitations (official API constraints)
- Amazon official APIs generally do **not** provide bulk export of every individual review full text + reviewer identity.
- This project therefore stores the richest official signals available from Customer Feedback API: topics, sentiment splits, occurrence percentages, trend lines, star-rating impact, and API-provided snippets when available.
- No scraping/HTML parsing/browser automation is used or supported.
