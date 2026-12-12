"""audit-log: an optional add-on that records every run as JSON Lines.

Load it beside the core, never into it:

    soa --addon examples/audit_log run "echo hello then remember hi"

Set SOA_AUDIT_LOG to choose the file (default: ./soa-audit.jsonl).
Each line is one event: plan, step, result, error, or done.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any

from soa.addons import AddonManifest


def _safe(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (list, tuple)):
        return [_safe(v) for v in value]
    if isinstance(value, dict):
        return {str(k): _safe(v) for k, v in value.items()}
    return str(value)


class Addon:
    manifest = AddonManifest(
        name="audit-log",
        version="0.1.0",
        description="Append plan, step, result, and error events to a JSONL file.",
        hooks=("before_plan", "after_plan", "before_step", "after_step", "on_error"),
    )

    def __init__(self, path: str | Path | None = None) -> None:
        self.path = Path(path or os.environ.get("SOA_AUDIT_LOG", "soa-audit.jsonl"))
        self._seq = 0

    def _emit(self, event: str, context: Any, **fields: Any) -> None:
        self._seq += 1
        row = {"seq": self._seq, "ts": time.time(), "event": event, "goal": context.goal}
        row.update({k: _safe(v) for k, v in fields.items()})
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")

    def before_plan(self, plan, context):
        self._emit("plan", context, source=plan.source, steps=[s.action for s in plan.steps])
        return plan

    def after_plan(self, plan, report, context):
        self._emit("done", context, ok=report.ok, output=report.output)
        return report

    def before_step(self, step, context):
        self._emit("step", context, action=step.action, args=step.args)
        return step

    def after_step(self, step, result, context):
        self._emit("result", context, action=step.action, ok=result.ok,
                   data=result.data, error=result.error)
        return result

    def on_error(self, step, error, context):
        self._emit("error", context, action=step.action, error=repr(error))
