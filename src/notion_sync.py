"""Wrapper for fetching process data from Notion."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from notion_client import Client


@dataclass
class ProcessStep:
    step_id: str
    title: str
    description: Optional[str]


@dataclass
class ProcessDocument:
    process_id: str
    title: str
    steps: List[ProcessStep]


class NotionProcessClient:
    def __init__(self, api_key: str, database_id: str) -> None:
        self._client = Client(auth=api_key)
        self._database_id = database_id

    def fetch_process(self, reference: str) -> ProcessDocument:
        """Fetch process description by ID or title."""
        query = self._client.databases.query(
            **{
                "database_id": self._database_id,
                "filter": {
                    "or": [
                        {"property": "Name", "title": {"contains": reference}},
                        {"property": "Slug", "rich_text": {"equals": reference}},
                    ]
                },
            }
        )
        results = query.get("results", [])
        if not results:
            raise ValueError("Process not found in Notion database.")
        page = results[0]
        title = page["properties"].get("Name", {}).get("title", [{}])[0].get("plain_text", reference)
        steps = self._fetch_steps(page["id"])
        return ProcessDocument(process_id=page["id"], title=title, steps=steps)

    def _fetch_steps(self, page_id: str) -> List[ProcessStep]:
        children = self._client.blocks.children.list(page_id)
        steps: List[ProcessStep] = []
        for block in children.get("results", []):
            block_type = block.get("type")
            if block_type == "numbered_list_item":
                text = block[block_type]["rich_text"]
                title = "".join(chunk.get("plain_text", "") for chunk in text)
                steps.append(
                    ProcessStep(
                        step_id=block["id"],
                        title=title or "Step",
                        description=None,
                    )
                )
            elif block_type == "heading_3":
                text = block[block_type]["rich_text"]
                title = "".join(chunk.get("plain_text", "") for chunk in text)
                steps.append(
                    ProcessStep(
                        step_id=block["id"],
                        title=title or "Heading",
                        description=None,
                    )
                )
        if not steps:
            steps.append(ProcessStep(step_id=page_id, title="Check Notion process", description=None))
        return steps
