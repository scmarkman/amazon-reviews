from __future__ import annotations

from datetime import datetime, date
from uuid import uuid4

from sqlalchemy import Date, DateTime, Float, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Product(Base):
    __tablename__ = "products"
    asin: Mapped[str] = mapped_column(String(20), primary_key=True)
    marketplace_id: Mapped[str] = mapped_column(String(20), primary_key=True)
    sku: Mapped[str | None] = mapped_column(String(64), nullable=True)
    brand: Mapped[str | None] = mapped_column(String(128), nullable=True)
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class ReviewTopic(Base):
    __tablename__ = "review_topics"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    asin: Mapped[str] = mapped_column(String(20), nullable=False)
    marketplace_id: Mapped[str] = mapped_column(String(20), nullable=False)
    pulled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sentiment: Mapped[str] = mapped_column(String(16), nullable=False)
    topic: Mapped[str] = mapped_column(String(512), nullable=False)
    occurrence_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    star_rating_impact: Mapped[float | None] = mapped_column(Float, nullable=True)
    snippets_json: Mapped[dict | list | None] = mapped_column(JSONB, nullable=True)
    raw_json: Mapped[dict] = mapped_column(JSONB, nullable=False)

    __table_args__ = (
        UniqueConstraint("asin", "marketplace_id", "pulled_at", "sentiment", "topic", name="uq_review_topics_idempotent"),
    )


class ReviewTrend(Base):
    __tablename__ = "review_trends"
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    asin: Mapped[str] = mapped_column(String(20), nullable=False)
    marketplace_id: Mapped[str] = mapped_column(String(20), nullable=False)
    pulled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    sentiment: Mapped[str] = mapped_column(String(16), nullable=False)
    topic: Mapped[str] = mapped_column(String(512), nullable=False)
    month: Mapped[date] = mapped_column(Date, nullable=False)
    occurrence_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    raw_json: Mapped[dict] = mapped_column(JSONB, nullable=False)

    __table_args__ = (
        UniqueConstraint("asin", "marketplace_id", "pulled_at", "sentiment", "topic", "month", name="uq_review_trends_idempotent"),
    )


class PullRun(Base):
    __tablename__ = "pull_runs"
    run_id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
