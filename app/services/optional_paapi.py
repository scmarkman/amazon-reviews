"""Optional Product Advertising API integration placeholder.

Feature flagged because legal/commercial eligibility differs by account.
"""

from __future__ import annotations


class ProductAdvertisingClient:
    def __init__(self, enabled: bool = False):
        self.enabled = enabled

    def fetch_rating_summary(self, asin: str, marketplace: str) -> dict | None:
        if not self.enabled:
            return None
        raise NotImplementedError(
            "PA-API module is feature-flagged and intentionally stubbed until account-level eligibility is confirmed."
        )
