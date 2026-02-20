"""CrewAI tasks for orchestrating the compliance workflow."""
from __future__ import annotations

from crewai import Task


def build_tasks(agents):
    track_process_task = Task(
        description="Импортируй процесс из Notion и отслеживай исполнение в Slack",
        expected_output="Отчёт о статусе каждого шага и подтверждения сотрудников",
        agent=agents["compliance_manager"],
    )
    return {"tracking": track_process_task}
