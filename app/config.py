from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import os
import yaml
from dotenv import load_dotenv


@dataclass
class Settings:
    db_url: str
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_region: str
    lwa_client_id: str
    lwa_client_secret: str
    lwa_refresh_token: str
    sp_api_endpoint: str
    app_config: dict[str, Any]


def load_settings(config_path: str = "config.yml") -> Settings:
    load_dotenv()
    config_file = Path(config_path)
    if not config_file.exists():
        raise FileNotFoundError(f"Config not found: {config_path}")

    app_config = yaml.safe_load(config_file.read_text()) or {}

    return Settings(
        db_url=os.environ["DATABASE_URL"],
        aws_access_key_id=os.environ["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=os.environ["AWS_SECRET_ACCESS_KEY"],
        aws_region=os.environ.get("AWS_REGION", "us-east-1"),
        lwa_client_id=os.environ["LWA_CLIENT_ID"],
        lwa_client_secret=os.environ["LWA_CLIENT_SECRET"],
        lwa_refresh_token=os.environ["LWA_REFRESH_TOKEN"],
        sp_api_endpoint=os.environ.get("SP_API_ENDPOINT", "https://sellingpartnerapi-na.amazon.com"),
        app_config=app_config,
    )
