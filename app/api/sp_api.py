from __future__ import annotations

import hashlib
import hmac
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timezone
from urllib.parse import urlencode, urlparse

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

logger = logging.getLogger(__name__)


@dataclass
class SpApiConfig:
    endpoint: str
    region: str
    aws_access_key_id: str
    aws_secret_access_key: str
    lwa_client_id: str
    lwa_client_secret: str
    lwa_refresh_token: str


class SpApiClient:
    service = "execute-api"

    def __init__(self, config: SpApiConfig, timeout_s: int = 30):
        self.config = config
        self.http = httpx.Client(timeout=timeout_s)
        self._access_token: str | None = None

    @retry(reraise=True, stop=stop_after_attempt(5), wait=wait_exponential(multiplier=1, min=1, max=16), retry=retry_if_exception_type(httpx.HTTPError))
    def lwa_access_token(self) -> str:
        if self._access_token:
            return self._access_token
        resp = self.http.post(
            "https://api.amazon.com/auth/o2/token",
            data={
                "grant_type": "refresh_token",
                "refresh_token": self.config.lwa_refresh_token,
                "client_id": self.config.lwa_client_id,
                "client_secret": self.config.lwa_client_secret,
            },
        )
        resp.raise_for_status()
        self._access_token = resp.json()["access_token"]
        return self._access_token

    def _sign(self, method: str, url: str, headers: dict[str, str], body: str = "") -> dict[str, str]:
        parsed = urlparse(url)
        host = parsed.netloc
        t = datetime.now(timezone.utc)
        amz_date = t.strftime("%Y%m%dT%H%M%SZ")
        date_stamp = t.strftime("%Y%m%d")

        canonical_uri = parsed.path
        canonical_querystring = parsed.query

        payload_hash = hashlib.sha256(body.encode("utf-8")).hexdigest()

        signed_headers = "content-type;host;x-amz-access-token;x-amz-date"
        canonical_headers = (
            f"content-type:{headers.get('content-type', 'application/json')}\n"
            f"host:{host}\n"
            f"x-amz-access-token:{headers['x-amz-access-token']}\n"
            f"x-amz-date:{amz_date}\n"
        )

        canonical_request = "\n".join(
            [method, canonical_uri, canonical_querystring, canonical_headers, signed_headers, payload_hash]
        )

        credential_scope = f"{date_stamp}/{self.config.region}/{self.service}/aws4_request"
        string_to_sign = "\n".join(
            [
                "AWS4-HMAC-SHA256",
                amz_date,
                credential_scope,
                hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
            ]
        )

        def sign(key, msg):
            return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

        k_date = sign(("AWS4" + self.config.aws_secret_access_key).encode("utf-8"), date_stamp)
        k_region = sign(k_date, self.config.region)
        k_service = sign(k_region, self.service)
        k_signing = sign(k_service, "aws4_request")
        signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

        authorization_header = (
            f"AWS4-HMAC-SHA256 Credential={self.config.aws_access_key_id}/{credential_scope}, "
            f"SignedHeaders={signed_headers}, Signature={signature}"
        )

        headers["x-amz-date"] = amz_date
        headers["Authorization"] = authorization_header
        return headers

    @retry(reraise=True, stop=stop_after_attempt(5), wait=wait_exponential(multiplier=1, min=1, max=16), retry=retry_if_exception_type(httpx.HTTPError))
    def request(self, method: str, path: str, params: dict | None = None, json_body: dict | None = None) -> dict:
        params = params or {}
        json_body = json_body or {}
        query = urlencode(params, doseq=True)
        url = f"{self.config.endpoint}{path}"
        if query:
            url = f"{url}?{query}"
        body = json.dumps(json_body) if method.upper() in {"POST", "PUT", "PATCH"} else ""
        headers = {
            "content-type": "application/json",
            "x-amz-access-token": self.lwa_access_token(),
        }
        signed = self._sign(method.upper(), url, headers=headers, body=body)
        resp = self.http.request(method, url, headers=signed, content=body if body else None)

        if resp.status_code == 429:
            logger.warning("rate_limited", extra={"path": path})
        resp.raise_for_status()
        return resp.json() if resp.content else {}

    def validate_auth(self) -> bool:
        _ = self.lwa_access_token()
        return True
