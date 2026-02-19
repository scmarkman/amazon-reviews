from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.api.sp_api import SpApiClient

REVIEW_TOPICS_ENDPOINT = "/customerFeedback/2024-06-01/reviewTopics"
REVIEW_TRENDS_ENDPOINT = "/customerFeedback/2024-06-01/reviewTrends"
BROWSE_NODE_TOPICS_ENDPOINT = "/customerFeedback/2024-06-01/browseNodeReviewTopics"
BROWSE_NODE_TRENDS_ENDPOINT = "/customerFeedback/2024-06-01/browseNodeReviewTrends"


class CustomerFeedbackService:
    def __init__(self, client: SpApiClient):
        self.client = client

    def fetch_topics(self, asin: str, marketplace_id: str) -> dict[str, Any]:
        return self.client.request(
            "GET",
            REVIEW_TOPICS_ENDPOINT,
            params={"asin": asin, "marketplaceId": marketplace_id},
        )

    def fetch_trends(self, asin: str, marketplace_id: str) -> dict[str, Any]:
        return self.client.request(
            "GET",
            REVIEW_TRENDS_ENDPOINT,
            params={"asin": asin, "marketplaceId": marketplace_id},
        )

    def fetch_browse_node_topics(self, browse_node_id: str, marketplace_id: str) -> dict[str, Any]:
        return self.client.request(
            "GET",
            BROWSE_NODE_TOPICS_ENDPOINT,
            params={"browseNodeId": browse_node_id, "marketplaceId": marketplace_id},
        )

    def fetch_browse_node_trends(self, browse_node_id: str, marketplace_id: str) -> dict[str, Any]:
        return self.client.request(
            "GET",
            BROWSE_NODE_TRENDS_ENDPOINT,
            params={"browseNodeId": browse_node_id, "marketplaceId": marketplace_id},
        )


def normalize_topics(asin: str, marketplace_id: str, response: dict[str, Any], pulled_at: datetime | None = None) -> list[dict]:
    pulled_at = pulled_at or datetime.now(timezone.utc)
    rows = []
    for sentiment_block in response.get("topics", []):
        sentiment = sentiment_block.get("sentiment", "unknown")
        for topic in sentiment_block.get("items", []):
            rows.append(
                {
                    "asin": asin,
                    "marketplace_id": marketplace_id,
                    "pulled_at": pulled_at,
                    "sentiment": sentiment,
                    "topic": topic.get("topicName", "unknown"),
                    "occurrence_pct": topic.get("occurrencePercentage"),
                    "star_rating_impact": topic.get("starRatingImpact"),
                    "snippets_json": topic.get("snippets"),
                    "raw_json": topic,
                }
            )
    return rows


def normalize_trends(asin: str, marketplace_id: str, response: dict[str, Any], pulled_at: datetime | None = None) -> list[dict]:
    pulled_at = pulled_at or datetime.now(timezone.utc)
    rows = []
    for sentiment_block in response.get("trends", []):
        sentiment = sentiment_block.get("sentiment", "unknown")
        topic_name = sentiment_block.get("topicName", "unknown")
        for point in sentiment_block.get("series", []):
            rows.append(
                {
                    "asin": asin,
                    "marketplace_id": marketplace_id,
                    "pulled_at": pulled_at,
                    "sentiment": sentiment,
                    "topic": topic_name,
                    "month": datetime.strptime(point["month"], "%Y-%m").date(),
                    "occurrence_pct": point.get("occurrencePercentage"),
                    "raw_json": point,
                }
            )
    return rows
