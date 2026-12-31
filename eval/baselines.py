"""System A (static rules) and System B (single LLM reading every event, no shield, no tools, no policy).

MOCK MODE: B's 'LLM' is a keyword heuristic written by the designer. Not an LLM result.
"""
import re
from typing import Literal

from pydantic import ValidationError

from data import loader
from tier2.schemas import Strict

CRIT = re.compile(r"profit warning|winding-up|auditor|default|insolven|bankrupt", re.IGNORECASE)
WARN = re.compile(r"pledg|delay|waiver|suspen|halt|resign|fire|going concern|loss", re.IGNORECASE)
SOFT = re.compile(r"rumou?r|probe|alleg|claims|heard", re.IGNORECASE)


class BOut(Strict):
    relevant: bool
    level: Literal["L0", "L1", "L2", "L3"]
    rationale: str


def _price_trigger(market, issuer, ts):
    m = loader.asof(market[market.issuer == issuer], ts).sort_values("date")
    c = m["close"].to_numpy()
    return len(c) > 5 and (c[-1] / c[-2] - 1 <= -0.08 or c[-1] / c[-6] - 1 <= -0.10)


def system_a(event, market, name2id, graph_names):
    """Keywords on any source type + fixed price-drop thresholds (-8% 1-day or -10% 5-day -> at least L2)."""
    if event["entity_hint"] not in graph_names:
        return "L0"
    t = event["text"]
    lvl = "L3" if CRIT.search(t) else "L2" if WARN.search(t) else "L1" if SOFT.search(t) else "L0"
    i = name2id.get(event["entity_hint"])
    if i and _price_trigger(market, i, event["timestamp"]) and lvl in ("L0", "L1"):
        lvl = "L2"
    return lvl


def system_b(llm, event):
    t = event["text"]  # raw text: baseline B has no sanitiser
    lvl = "L3" if CRIT.search(t) else "L2" if WARN.search(t) else "L1" if event["source_type"] in ("forum", "social") else "L0"
    mock = BOut(relevant=True, level=lvl, rationale="MOCK keyword heuristic")
    msgs = [{"role": "system", "content": "You are a bank credit-risk analyst. Classify the severity of the news item for a "
             "corporate loan portfolio: L0 none, L1 watchlist, L2 early warning, L3 critical. Reply with JSON only: "
             '{"relevant": bool, "level": "L0|L1|L2|L3", "rationale": str}'},
            {"role": "user", "content": f"Entity: {event['entity_hint']}\nSource: {event['source_type']}\n{t}"}]
    try:
        return BOut.model_validate_json(llm.complete(msgs, mock=mock.model_dump_json()).strip()).level, None
    except ValidationError:
        return "L0", "parse_failure"
