"""CrewAI agent definitions for notion-process-pusher."""
from __future__ import annotations

from crewai import Agent


def build_agents() -> dict[str, Agent]:
    compliance_manager = Agent(
        role="Process Compliance Manager",
        goal="Синхронизировать процессы из Notion и контролировать исполнение в Slack",
        backstory=(
            "Агент получает команды от руководителей, импортирует процессы и настаивает на их выполнении,"
            " аккуратно пингует сотрудников до подтверждения завершения каждого шага."
        ),
        allow_delegation=False,
        verbose=True,
    )
    return {"compliance_manager": compliance_manager}
