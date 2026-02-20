"""Slack Bolt wiring for Notion process tracking."""
from __future__ import annotations

import uuid
from typing import Any, Dict

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler

from .notion_sync import NotionProcessClient
from .tracker import ProcessAssignment, ProcessTracker, StepStatus

COMMAND_PREFIX = "track process"


def build_slack_handler(
    *,
    bot_token: str,
    app_token: str,
    tracker: ProcessTracker,
    notion_client: NotionProcessClient,
    config: Dict[str, Any],
) -> SocketModeHandler:
    app = App(token=bot_token)

    def ping_callback(assignment: ProcessAssignment, step_index: int) -> None:
        step = assignment.steps[step_index]
        app.client.chat_postMessage(
            channel=assignment.channel_id,
            text=(
                f"🔁 Напоминание по процессу '{assignment.process_title}': шаг {step_index + 1} "
                f"— {step.title}. Ответь 'done {assignment.assignment_id} {step_index + 1}' после выполнения."
            ),
        )

    tracker.set_ping_callback(ping_callback)

    def _assign_process(channel_id: str, process_ref: str, assignee_id: str) -> str:
        document = notion_client.fetch_process(process_ref)
        checklist_info = notion_client.create_checklist_page(document, document.steps, assignee_id)
        page_id: str | None = None
        block_ids: list[str] = []
        if checklist_info:
            page_id, block_ids = checklist_info

        steps: list[StepStatus] = []
        for idx, step in enumerate(document.steps):
            notion_block_id = block_ids[idx] if idx < len(block_ids) else None
            steps.append(
                StepStatus(
                    step_id=step.step_id,
                    title=step.title,
                    description=step.description,
                    notion_block_id=notion_block_id,
                )
            )

        assignment_id = str(uuid.uuid4())
        tracker.create_assignment(
            ProcessAssignment(
                assignment_id=assignment_id,
                process_title=document.title,
                steps=steps,
                assignee_id=assignee_id,
                channel_id=channel_id,
                notion_page_id=page_id,
            )
        )
        steps_text = "\n".join([f"{idx + 1}. {step.title}" for idx, step in enumerate(steps)])
        message_lines = [
            f"📋 Стартуем процесс '{document.title}'. Исполнитель <@{assignee_id}>",
            f"ID назначения: {assignment_id}",
            "Шаги:",
            steps_text,
            f"Подтверждай каждый шаг командой 'done {assignment_id} <номер шага>'",
        ]
        if page_id:
            public_page_id = page_id.replace("-", "")
            message_lines.append(f"Notion checklist: https://www.notion.so/{public_page_id}")
        app.client.chat_postMessage(
            channel=channel_id,
            text="\n".join(message_lines),
        )
        return assignment_id

    def _parse_assign_command(text: str) -> tuple[str, str]:
        lowered = text.lower()
        if not lowered.startswith(COMMAND_PREFIX):
            raise ValueError("Используй формат: 'track process <notion-slug> for @user'.")
        try:
            _, after_prefix = text.split(COMMAND_PREFIX, 1)
        except ValueError:
            raise ValueError("Не удалось понять команду.")
        parts = after_prefix.strip().split(" for ", 1)
        if len(parts) != 2:
            raise ValueError("Добавь исполнителя через 'for @user'.")
        process_ref = parts[0].strip()
        assignee = parts[1].strip()
        if not assignee.startswith("<@"):
            raise ValueError("Используй @упоминание исполнителя.")
        assignee_id = assignee.strip("<@>")
        return process_ref, assignee_id

    @app.event("app_mention")
    def handle_mentions(body, event, say):  # type: ignore[override]
        text = (event.get("text") or "").strip()
        try:
            process_ref, assignee_id = _parse_assign_command(text)
        except ValueError as exc:
            say(str(exc))
            return
        assignment_id = _assign_process(event["channel"], process_ref, assignee_id)
        say(f"Создано назначение {assignment_id} для <@{assignee_id}>.")

    @app.event("message")
    def handle_messages(body, event, say):  # type: ignore[override]
        text = (event.get("text") or "").strip().lower()
        channel_type = event.get("channel_type")
        if channel_type != "im":
            return
        if text.startswith(COMMAND_PREFIX):
            try:
                process_ref, assignee_id = _parse_assign_command(text)
            except ValueError as exc:
                say(str(exc))
                return
            assignment_id = _assign_process(event["channel"], process_ref, assignee_id)
            say(f"Назначено {assignment_id} для <@{assignee_id}>.")
            return
        if text.startswith("done"):
            parts = text.split()
            if len(parts) != 3:
                say("Используй 'done <assignment_id> <номер шага>'.")
                return
            _, assignment_id, step_str = parts
            try:
                step_index = int(step_str) - 1
            except ValueError:
                say("Номер шага должен быть числом.")
                return
            result = tracker.mark_step_done(assignment_id, step_index)
            if result:
                assignment, step = result
                if step.notion_block_id:
                    notion_client.update_checklist_block(step.notion_block_id, True)
                say(f"✅ Шаг '{step.title}' отмечен как выполнен.")
            else:
                say("Не нашёл такое назначение или шаг.")

    return SocketModeHandler(app, app_token)
