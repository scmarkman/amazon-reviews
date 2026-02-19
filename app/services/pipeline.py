from __future__ import annotations

import csv
import logging
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select, text

from app.db.models import Product
from app.db.repository import (
    finish_run,
    get_status_snapshot,
    start_run,
    upsert_products,
    upsert_review_topics,
    upsert_review_trends,
)
from app.services.customer_feedback import CustomerFeedbackService, normalize_topics, normalize_trends

logger = logging.getLogger(__name__)


@dataclass
class PullMetrics:
    success: Counter
    failed: Counter


def ingest_asins(session, csv_file: str, default_marketplace_id: str) -> int:
    records = []
    with open(csv_file, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            records.append(
                {
                    "asin": row["asin"].strip(),
                    "marketplace_id": (row.get("marketplace_id") or default_marketplace_id).strip(),
                    "sku": (row.get("sku") or None),
                    "brand": (row.get("brand") or None),
                    "title": None,
                }
            )
    count = upsert_products(session, records)
    session.commit()
    return count


def pull_feedback(session, feedback: CustomerFeedbackService, marketplace_id: str, dry_run: bool = False, asins: list[str] | None = None):
    started = datetime.now(timezone.utc)
    run = start_run(session, started_at=started)
    metrics = PullMetrics(success=Counter(), failed=Counter())

    asin_rows = asins or [p.asin for p in session.scalars(select(Product).where(Product.marketplace_id == marketplace_id)).all()]

    try:
        if dry_run:
            feedback.client.validate_auth()
            logger.info("dry_run", extra={"asin_count": len(asin_rows), "marketplace_id": marketplace_id})
            finish_run(session, run.run_id, datetime.now(timezone.utc), "dry_run")
            session.commit()
            return {"run_id": run.run_id, "dry_run": True, "asin_count": len(asin_rows)}

        pulled_at = datetime.now(timezone.utc)
        for asin in asin_rows:
            try:
                topics_raw = feedback.fetch_topics(asin=asin, marketplace_id=marketplace_id)
                trends_raw = feedback.fetch_trends(asin=asin, marketplace_id=marketplace_id)
                upsert_review_topics(session, normalize_topics(asin, marketplace_id, topics_raw, pulled_at=pulled_at))
                upsert_review_trends(session, normalize_trends(asin, marketplace_id, trends_raw, pulled_at=pulled_at))
                metrics.success[asin] += 1
            except Exception as exc:  # noqa: BLE001
                metrics.failed[asin] += 1
                logger.exception("asin_pull_failed", extra={"asin": asin, "marketplace_id": marketplace_id, "error": str(exc)})
                session.rollback()
                continue

        finish_run(
            session,
            run.run_id,
            datetime.now(timezone.utc),
            "completed" if not metrics.failed else "partial_failure",
            error_summary=f"failed_asins={list(metrics.failed.keys())}" if metrics.failed else None,
        )
        session.commit()
        return {
            "run_id": run.run_id,
            "status": "completed" if not metrics.failed else "partial_failure",
            "success": dict(metrics.success),
            "failed": dict(metrics.failed),
        }
    except Exception as exc:  # noqa: BLE001
        finish_run(session, run.run_id, datetime.now(timezone.utc), "failed", error_summary=str(exc))
        session.commit()
        raise


def backfill_feedback(session, feedback: CustomerFeedbackService, marketplace_id: str, asins: str):
    if asins == "all":
        asin_list = [p.asin for p in session.scalars(select(Product).where(Product.marketplace_id == marketplace_id)).all()]
    else:
        asin_list = [a.strip() for a in asins.split(",") if a.strip()]
    return pull_feedback(session, feedback, marketplace_id=marketplace_id, asins=asin_list)


def export_topics(session, out_file: str):
    data = session.execute(
        text(
            """
            SELECT asin, marketplace_id, pulled_at, sentiment, topic, occurrence_pct, star_rating_impact
            FROM review_topics
            ORDER BY pulled_at DESC
            """
        )
    ).mappings()
    with open(out_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["asin", "marketplace_id", "pulled_at", "sentiment", "topic", "occurrence_pct", "star_rating_impact"],
        )
        writer.writeheader()
        for row in data:
            writer.writerow(dict(row))


def export_trends(session, out_file: str):
    data = session.execute(
        text(
            """
            SELECT asin, marketplace_id, pulled_at, sentiment, topic, month, occurrence_pct
            FROM review_trends
            ORDER BY month DESC
            """
        )
    ).mappings()
    with open(out_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["asin", "marketplace_id", "pulled_at", "sentiment", "topic", "month", "occurrence_pct"],
        )
        writer.writeheader()
        for row in data:
            writer.writerow(dict(row))


def status(session) -> dict:
    return get_status_snapshot(session)
