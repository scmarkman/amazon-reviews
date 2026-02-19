from __future__ import annotations

from datetime import datetime
from typing import Iterable

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.db.models import Product, PullRun, ReviewTopic, ReviewTrend


def upsert_products(session: Session, products: Iterable[dict]) -> int:
    rows = list(products)
    if not rows:
        return 0
    stmt = insert(Product).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Product.asin, Product.marketplace_id],
        set_={
            "sku": stmt.excluded.sku,
            "brand": stmt.excluded.brand,
            "title": stmt.excluded.title,
            "updated_at": func.now(),
        },
    )
    session.execute(stmt)
    return len(rows)


def upsert_review_topics(session: Session, rows: Iterable[dict]) -> int:
    data = list(rows)
    if not data:
        return 0
    stmt = insert(ReviewTopic).values(data)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_review_topics_idempotent",
        set_={
            "occurrence_pct": stmt.excluded.occurrence_pct,
            "star_rating_impact": stmt.excluded.star_rating_impact,
            "snippets_json": stmt.excluded.snippets_json,
            "raw_json": stmt.excluded.raw_json,
        },
    )
    session.execute(stmt)
    return len(data)


def upsert_review_trends(session: Session, rows: Iterable[dict]) -> int:
    data = list(rows)
    if not data:
        return 0
    stmt = insert(ReviewTrend).values(data)
    stmt = stmt.on_conflict_do_update(
        constraint="uq_review_trends_idempotent",
        set_={
            "occurrence_pct": stmt.excluded.occurrence_pct,
            "raw_json": stmt.excluded.raw_json,
        },
    )
    session.execute(stmt)
    return len(data)


def start_run(session: Session, started_at: datetime) -> PullRun:
    run = PullRun(started_at=started_at, status="running")
    session.add(run)
    session.flush()
    return run


def finish_run(session: Session, run_id: str, finished_at: datetime, status: str, error_summary: str | None = None):
    run = session.get(PullRun, run_id)
    if run:
        run.finished_at = finished_at
        run.status = status
        run.error_summary = error_summary


def get_status_snapshot(session: Session) -> dict:
    last_run = session.execute(select(PullRun).order_by(PullRun.started_at.desc()).limit(1)).scalar_one_or_none()
    return {
        "last_run": {
            "run_id": last_run.run_id if last_run else None,
            "status": last_run.status if last_run else None,
            "started_at": last_run.started_at.isoformat() if last_run else None,
            "finished_at": last_run.finished_at.isoformat() if last_run and last_run.finished_at else None,
            "error_summary": last_run.error_summary if last_run else None,
        },
        "products": session.scalar(select(func.count()).select_from(Product)),
        "review_topics": session.scalar(select(func.count()).select_from(ReviewTopic)),
        "review_trends": session.scalar(select(func.count()).select_from(ReviewTrend)),
    }
