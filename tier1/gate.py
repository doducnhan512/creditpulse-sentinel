"""Event-driven gate: wake the agent tier only if the anomaly score passes OR the filing is material."""
import json
import pathlib
import re
from dataclasses import dataclass, field

MATERIAL = {  # filing type -> keyword pattern (fixed list from the spec)
    "profit_warning": r"profit warning",
    "auditor_change": r"auditor (?:has )?resign|resignation of (?:its |the )?auditor|change of auditor",
    "share_pledge": r"\bpledg",
    "trading_suspension": r"suspension of trading|trading (?:was |is )?halt|halted",
    "results_delay": r"delay in publi|delay(?:ed)? (?:the )?publication|delayed",
    "winding_up": r"winding-up petition",
    "material_litigation": r"material litigation|lawsuit",
}
CALIB = pathlib.Path("reports/results/tier1_calibration.json")


def filing_types(text: str, source_type: str) -> list[str]:
    if source_type != "filing":  # PR, news and forum posts are soft signals, not filing types
        return []
    return [k for k, p in MATERIAL.items() if re.search(p, text, re.IGNORECASE)]


def threshold(default=0.5) -> float:
    return json.loads(CALIB.read_text())["gate_threshold"] if CALIB.exists() else default


@dataclass
class Gate:
    thr: float = field(default_factory=threshold)
    mode: str = "entity"  # entity: wake if the entity is in the book (deterministic lookup); v1: anomaly score / material filing only
    woken: int = 0
    skipped: int = 0

    def decide(self, event: dict, pkt: dict | None, in_book: bool = False) -> dict:
        types = filing_types(event["text"], event["source_type"])
        score = pkt["anomaly_score"] if pkt else None
        reasons = [f"material filing: {t}" for t in types]
        if score is not None and score >= self.thr:
            reasons.append(f"anomaly_score {score:.2f} >= {self.thr:.2f}")
        if self.mode == "entity" and in_book:
            reasons.append("entity in the book (borrower, or counterparty feeding a borrower)")
        wake = bool(reasons)
        self.woken += wake
        self.skipped += not wake
        return {"wake": wake, "reasons": reasons or ["below threshold, no material filing"], "anomaly_score": score}

    @property
    def avoided_llm_calls(self):  # one agent-tier run per woken event; each skip avoids that run
        return self.skipped
