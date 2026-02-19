from __future__ import annotations

import json
import logging

import typer
from apscheduler.schedulers.blocking import BlockingScheduler

from app.api.sp_api import SpApiClient, SpApiConfig
from app.config import load_settings
from app.db.session import make_session_factory
from app.services.customer_feedback import CustomerFeedbackService
from app.services.pipeline import backfill_feedback, export_topics, export_trends, ingest_asins, pull_feedback, status
from app.utils.logging import configure_logging

app = typer.Typer(help="Amazon reviews data pipeline CLI")
ingest_app = typer.Typer(help="Ingestion commands")
pull_app = typer.Typer(help="Pull commands")
export_app = typer.Typer(help="Export commands")

app.add_typer(ingest_app, name="ingest")
app.add_typer(pull_app, name="pull")
app.add_typer(export_app, name="export")


def bootstrap(config_path: str = "config.yml"):
    settings = load_settings(config_path=config_path)
    configure_logging(settings.app_config.get("logging", {}).get("level", "INFO"))

    SessionLocal = make_session_factory(settings.db_url)
    sp_client = SpApiClient(
        SpApiConfig(
            endpoint=settings.sp_api_endpoint,
            region=settings.aws_region,
            aws_access_key_id=settings.aws_access_key_id,
            aws_secret_access_key=settings.aws_secret_access_key,
            lwa_client_id=settings.lwa_client_id,
            lwa_client_secret=settings.lwa_client_secret,
            lwa_refresh_token=settings.lwa_refresh_token,
        )
    )
    feedback_service = CustomerFeedbackService(sp_client)
    return settings, SessionLocal, feedback_service


@ingest_app.command("asins")
def ingest_asins_cmd(file: str = typer.Option(..., "--file"), config: str = typer.Option("config.yml", "--config")):
    settings, SessionLocal, _ = bootstrap(config)
    default_marketplace = settings.app_config["marketplaces"]["US"]["id"]
    with SessionLocal() as session:
        count = ingest_asins(session, csv_file=file, default_marketplace_id=default_marketplace)
    typer.echo(json.dumps({"ingested": count}))


@pull_app.command("feedback")
def pull_feedback_cmd(
    marketplace: str = typer.Option("US", "--marketplace"),
    since: str | None = typer.Option(None, "--since"),
    dry_run: bool = typer.Option(False, "--dry-run"),
    config: str = typer.Option("config.yml", "--config"),
):
    _ = since
    settings, SessionLocal, feedback = bootstrap(config)
    marketplace_id = settings.app_config["marketplaces"][marketplace]["id"]
    with SessionLocal() as session:
        result = pull_feedback(session, feedback, marketplace_id=marketplace_id, dry_run=dry_run)
    typer.echo(json.dumps(result))


@app.command("backfill")
def backfill_cmd(
    marketplace: str = typer.Option("US", "--marketplace"),
    asins: str = typer.Option("all", "--asins"),
    config: str = typer.Option("config.yml", "--config"),
):
    settings, SessionLocal, feedback = bootstrap(config)
    marketplace_id = settings.app_config["marketplaces"][marketplace]["id"]
    with SessionLocal() as session:
        result = backfill_feedback(session, feedback, marketplace_id=marketplace_id, asins=asins)
    typer.echo(json.dumps(result))


@app.command("status")
def status_cmd(config: str = typer.Option("config.yml", "--config")):
    _, SessionLocal, _ = bootstrap(config)
    with SessionLocal() as session:
        typer.echo(json.dumps(status(session), indent=2))


@export_app.command("topics")
def export_topics_cmd(
    format: str = typer.Option("csv", "--format"),
    out: str = typer.Option("topics.csv", "--out"),
    config: str = typer.Option("config.yml", "--config"),
):
    if format.lower() != "csv":
        raise typer.BadParameter("Only csv is supported")
    _, SessionLocal, _ = bootstrap(config)
    with SessionLocal() as session:
        export_topics(session, out_file=out)
    typer.echo(json.dumps({"exported": out}))


@export_app.command("trends")
def export_trends_cmd(
    format: str = typer.Option("csv", "--format"),
    out: str = typer.Option("trends.csv", "--out"),
    config: str = typer.Option("config.yml", "--config"),
):
    if format.lower() != "csv":
        raise typer.BadParameter("Only csv is supported")
    _, SessionLocal, _ = bootstrap(config)
    with SessionLocal() as session:
        export_trends(session, out_file=out)
    typer.echo(json.dumps({"exported": out}))


@app.command("scheduler")
def scheduler_cmd(config: str = typer.Option("config.yml", "--config")):
    settings, SessionLocal, feedback = bootstrap(config)
    scheduler = BlockingScheduler(timezone="UTC")

    for market, meta in settings.app_config["marketplaces"].items():
        cadence = meta.get("weekly_cron", "0 2 * * 1")
        minute, hour, day, month, dow = cadence.split()

        def _job(mid=meta["id"], market_name=market):
            logging.info("scheduled_pull_start", extra={"market": market_name})
            with SessionLocal() as session:
                pull_feedback(session, feedback, marketplace_id=mid, dry_run=False)

        scheduler.add_job(_job, "cron", minute=minute, hour=hour, day=day, month=month, day_of_week=dow, id=f"pull-{market}")

    scheduler.start()


if __name__ == "__main__":
    app()
