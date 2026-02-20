"""Guardrails for notion-process-pusher."""
from __future__ import annotations

QUIET_HOURS_UTC = (22, 6)
MAX_PARALLEL_ASSIGNMENTS = 10
CONFIRMATION_SYNTAX = "done <assignment_id> <step_number>"
