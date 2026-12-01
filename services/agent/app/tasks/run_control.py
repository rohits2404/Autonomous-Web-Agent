"""Cooperative cancel for in-flight agent runs (one browser task at a time)."""

from __future__ import annotations


class RunControl:
    def __init__(self) -> None:
        self._cancelled: set[str] = set()

    def request_cancel(self, task_id: str) -> None:
        self._cancelled.add(task_id)

    def is_cancelled(self, task_id: str | None) -> bool:
        if not task_id:
            return False
        return task_id in self._cancelled

    def clear(self, task_id: str) -> None:
        self._cancelled.discard(task_id)


run_control = RunControl()