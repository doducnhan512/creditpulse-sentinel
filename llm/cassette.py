"""Cassette store: key = sha256(model, messages, params); one JSON file per entry."""
import hashlib
import json
from pathlib import Path


def key(model, messages, params):
    blob = json.dumps({"m": model, "msgs": messages, "p": params}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


class Cassette:
    def __init__(self, directory):
        self.dir = Path(directory)

    def get(self, k):
        f = self.dir / f"{k}.json"
        return json.loads(f.read_text()) if f.exists() else None

    def put(self, k, entry):
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / f"{k}.json").write_text(json.dumps(entry, ensure_ascii=False, indent=1))
