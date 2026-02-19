from app.services.customer_feedback import normalize_topics, normalize_trends


def test_normalize_topics_parses_nested_payload():
    payload = {
        "topics": [
            {
                "sentiment": "negative",
                "items": [
                    {
                        "topicName": "Battery",
                        "occurrencePercentage": 23.4,
                        "starRatingImpact": -0.8,
                        "snippets": ["Battery dies quickly"],
                    }
                ],
            }
        ]
    }
    rows = normalize_topics("B000123456", "ATVPDKIKX0DER", payload)
    assert len(rows) == 1
    assert rows[0]["sentiment"] == "negative"
    assert rows[0]["topic"] == "Battery"
    assert rows[0]["star_rating_impact"] == -0.8


def test_normalize_trends_parses_month_series():
    payload = {
        "trends": [
            {
                "sentiment": "positive",
                "topicName": "Packaging",
                "series": [{"month": "2024-05", "occurrencePercentage": 11.2}],
            }
        ]
    }
    rows = normalize_trends("B000123456", "ATVPDKIKX0DER", payload)
    assert len(rows) == 1
    assert rows[0]["topic"] == "Packaging"
    assert str(rows[0]["month"]) == "2024-05-01"
