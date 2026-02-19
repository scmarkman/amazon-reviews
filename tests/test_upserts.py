from unittest.mock import MagicMock

from app.db.repository import upsert_products, upsert_review_topics, upsert_review_trends


def test_upsert_products_calls_execute_for_non_empty_rows():
    session = MagicMock()
    count = upsert_products(
        session,
        [
            {
                "asin": "B000123456",
                "marketplace_id": "ATVPDKIKX0DER",
                "sku": "SKU-1",
                "brand": "BrandA",
                "title": None,
            }
        ],
    )
    assert count == 1
    session.execute.assert_called_once()


def test_upsert_review_topics_calls_execute_for_non_empty_rows():
    session = MagicMock()
    count = upsert_review_topics(
        session,
        [
            {
                "asin": "B000123456",
                "marketplace_id": "ATVPDKIKX0DER",
                "pulled_at": "2024-01-01T00:00:00Z",
                "sentiment": "negative",
                "topic": "Battery",
                "occurrence_pct": 10.0,
                "star_rating_impact": -0.2,
                "snippets_json": ["x"],
                "raw_json": {"a": 1},
            }
        ],
    )
    assert count == 1
    session.execute.assert_called_once()


def test_upsert_review_trends_calls_execute_for_non_empty_rows():
    session = MagicMock()
    count = upsert_review_trends(
        session,
        [
            {
                "asin": "B000123456",
                "marketplace_id": "ATVPDKIKX0DER",
                "pulled_at": "2024-01-01T00:00:00Z",
                "sentiment": "negative",
                "topic": "Battery",
                "month": "2024-01-01",
                "occurrence_pct": 10.0,
                "raw_json": {"a": 1},
            }
        ],
    )
    assert count == 1
    session.execute.assert_called_once()
