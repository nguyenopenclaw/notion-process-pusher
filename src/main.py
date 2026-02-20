"""Entry point for the notion-process-pusher agent."""
from __future__ import annotations

import os
import signal
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

from .notion_sync import NotionProcessClient
from .slack_app import build_slack_handler
from .tracker import ProcessTracker


def load_config() -> dict:
    config_path = Path(__file__).resolve().parent.parent / "config.yaml"
    with config_path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def main() -> None:
    load_dotenv()
    config = load_config()

    slack_bot_token = os.getenv("SLACK_BOT_TOKEN")
    slack_app_token = os.getenv("SLACK_APP_TOKEN")
    notion_api_key = os.getenv("NOTION_API_KEY")
    notion_database_id = os.getenv("NOTION_DATABASE_ID")
    notion_parent_page_id = os.getenv("NOTION_PARENT_PAGE_ID")

    missing = [
        name
        for name, value in [
            ("SLACK_BOT_TOKEN", slack_bot_token),
            ("SLACK_APP_TOKEN", slack_app_token),
            ("NOTION_API_KEY", notion_api_key),
            ("NOTION_DATABASE_ID", notion_database_id),
            ("NOTION_PARENT_PAGE_ID", notion_parent_page_id),
        ]
        if not value
    ]
    if missing:
        raise RuntimeError(f"Missing required environment variables: {', '.join(missing)}")

    notion_client = NotionProcessClient(
        api_key=notion_api_key,
        database_id=notion_database_id,
        parent_page_id=notion_parent_page_id,
    )
    tracker = ProcessTracker()

    handler = build_slack_handler(
        bot_token=slack_bot_token,
        app_token=slack_app_token,
        tracker=tracker,
        notion_client=notion_client,
        config=config,
    )

    def _shutdown(signum, frame):  # type: ignore[unused-argument]
        tracker.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, _shutdown)
    signal.signal(signal.SIGTERM, _shutdown)

    handler.start()


if __name__ == "__main__":
    main()
