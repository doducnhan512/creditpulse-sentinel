"""Build and freeze data/events.json (+ sha256). Run: python scripts/build_data.py"""
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, ".")
from data.events_src import E

KEYS = ["event_id", "timestamp", "entity_hint", "source_type", "source_tier", "truth_level", "trap_type",
        "truth_rationale", "earliest_detectable_date", "split", "text"]


def build():
    events = []
    for row in E:
        d = dict(zip(KEYS, row, strict=True))
        d["text"] = "[SYNTHETIC] " + d["text"]
        d["source"] = "Synthetic feed (fictional publisher)"
        d["is_synthetic"] = True
        events.append(d)
    blob = json.dumps(events, indent=1, ensure_ascii=False)
    pathlib.Path("data/events.json").write_text(blob)
    pathlib.Path("data/events.sha256").write_text(hashlib.sha256(blob.encode()).hexdigest() + "\n")
    return events


if __name__ == "__main__":
    print(len(build()), "events written and hash frozen")
