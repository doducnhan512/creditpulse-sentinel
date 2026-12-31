"""Hash-chained, append-only audit log (JSONL). Any edit, deletion or reorder breaks verification."""
import hashlib
import json
import pathlib
import time

GENESIS = "0" * 64


def _h(x) -> str:
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()


class AuditLog:
    def __init__(self, path, clock=time.time):
        self.path, self.clock = pathlib.Path(path), clock
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def _entries(self):
        return [json.loads(line) for line in self.path.read_text().splitlines() if line] if self.path.exists() else []

    def append(self, agent_id, tool, args, result, event_id=None, status="ok"):
        es = self._entries()
        e = {"seq": len(es), "ts": self.clock(), "event_id": event_id, "agent_id": agent_id, "tool": tool,
             "status": status, "args_hash": _h(args), "result_hash": _h(result),
             "prev_hash": es[-1]["hash"] if es else GENESIS}
        e["hash"] = _h(e)
        with self.path.open("a") as f:
            f.write(json.dumps(e, sort_keys=True) + "\n")
        return e

    def verify(self):
        """Return (ok, first_bad_seq or None)."""
        prev = GENESIS
        for i, e in enumerate(self._entries()):
            body = {k: v for k, v in e.items() if k != "hash"}
            if e["seq"] != i or e["prev_hash"] != prev or _h(body) != e["hash"]:
                return False, i
            prev = e["hash"]
        return True, None
