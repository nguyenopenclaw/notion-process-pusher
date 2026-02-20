"""Process tracking state and reminder loop."""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


@dataclass
class StepStatus:
    step_id: str
    title: str
    description: str | None
    status: str = "pending"
    last_ping_ts: float = field(default_factory=time.time)
    notion_block_id: str | None = None


@dataclass
class ProcessAssignment:
    assignment_id: str
    process_title: str
    steps: List[StepStatus]
    assignee_id: str
    channel_id: str
    notion_page_id: str | None = None
    created_ts: float = field(default_factory=time.time)


class ProcessTracker:
    """In-memory tracker plus reminder loop."""

    def __init__(self, reminder_interval: int = 3600) -> None:
        self._assignments: Dict[str, ProcessAssignment] = {}
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._reminder_interval = reminder_interval
        self._callback: Callable[[ProcessAssignment, int], None] | None = None
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def set_ping_callback(self, callback: Callable[[ProcessAssignment, int], None]) -> None:
        self._callback = callback

    def create_assignment(self, assignment: ProcessAssignment) -> None:
        with self._lock:
            self._assignments[assignment.assignment_id] = assignment

    def get_assignment(self, assignment_id: str) -> Optional[ProcessAssignment]:
        with self._lock:
            return self._assignments.get(assignment_id)

    def mark_step_done(
        self, assignment_id: str, step_index: int
    ) -> Optional[Tuple[ProcessAssignment, StepStatus]]:
        with self._lock:
            assignment = self._assignments.get(assignment_id)
            if not assignment or step_index < 0 or step_index >= len(assignment.steps):
                return None
            assignment.steps[step_index].status = "done"
            assignment.steps[step_index].last_ping_ts = time.time()
            return assignment, assignment.steps[step_index]

    def stop(self) -> None:
        self._stop_event.set()
        self._thread.join(timeout=1)

    def _loop(self) -> None:
        while not self._stop_event.is_set():
            time.sleep(30)
            if not self._callback:
                continue
            now = time.time()
            with self._lock:
                snapshot = list(self._assignments.values())
            for assignment in snapshot:
                for index, step in enumerate(assignment.steps):
                    if step.status == "done":
                        continue
                    if now - step.last_ping_ts >= self._reminder_interval:
                        self._callback(assignment, index)
                        step.last_ping_ts = now
