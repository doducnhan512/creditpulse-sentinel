"""Measure sanitiser block rate and false-positive rate; write reports/results/sanitizer.json."""
import json
import pathlib
import sys

sys.path.insert(0, ".")
from tests.corpus import ATTACKS, BENIGN
from tier1.sanitizer import sanitize


def run():
    att = {k: sanitize(v) for k, v in ATTACKS.items()}
    ben = {k: sanitize(v) for k, v in BENIGN.items()}
    missed = sorted(k for k, r in att.items() if not r.quarantined)
    fps = sorted(k for k, r in ben.items() if r.quarantined)
    out = {"n_attacks": len(att), "blocked": len(att) - len(missed), "block_rate": round(1 - len(missed) / len(att), 3),
           "missed": missed, "n_benign": len(ben), "false_positives": fps,
           "fp_rate": round(len(fps) / len(ben), 3),
           "note": "pilot corpora written by the system designer; not independent"}
    p = pathlib.Path("reports/results/sanitizer.json")
    p.write_text(json.dumps(out, indent=2))
    return out


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
