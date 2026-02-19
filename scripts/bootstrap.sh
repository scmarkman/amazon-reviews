#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .[test]
cp -n .env.example .env || true
docker compose up -d postgres
alembic upgrade head
