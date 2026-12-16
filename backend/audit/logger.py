import json
import os
import re
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

TRACE_ID_PATTERN = re.compile(r"^[a-f0-9]{12}$")


class Trace:
    def __init__(self, question, trace_dir):
        self.trace_id = uuid.uuid4().hex[:12]
        self.question = question
        self.trace_dir = trace_dir
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.steps = []
        self.status = "ok"

    @contextmanager
    def step(self, name, inputs=None):
        record = {"name": name, "inputs": inputs or {}, "outputs": {}, "status": "ok"}
        started = time.perf_counter()
        try:
            yield record["outputs"]
        except Exception as exc:
            record["status"] = "error"
            record["error"] = str(exc)
            raise
        finally:
            record["duration_ms"] = round((time.perf_counter() - started) * 1000, 2)
            self.steps.append(record)

    def to_dict(self):
        return {
            "trace_id": self.trace_id,
            "created_at": self.created_at,
            "question": self.question,
            "status": self.status,
            "steps": self.steps,
        }

    def save(self):
        os.makedirs(self.trace_dir, exist_ok=True)
        path = os.path.join(self.trace_dir, f"{self.trace_id}.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump(self.to_dict(), handle, indent=2)
        return path


def load_trace(trace_id, trace_dir):
    if not TRACE_ID_PATTERN.match(trace_id):
        return None
    path = os.path.join(trace_dir, f"{trace_id}.json")
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)
