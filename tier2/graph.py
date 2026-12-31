"""LangGraph pipeline: sanitize -> tier1 gate -> mapper -> skeptic -> simulator -> policy -> playbook -> push -> HITL.

Severity comes from tier2.policy only. L2/L3 alerts are pushed to the named human before the HITL step; the
human Approve / Edit / Reject decision is about the PROPOSED ACTIONS (agents are recommend-only).
"""
import json
import pathlib
import re
import time
from typing import TypedDict

import pandas as pd
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from data import loader
from llm.client import LLM, load_settings
from tier1.detectors import packet
from tier1.gate import Gate
from tier1.sanitizer import sanitize
from tier2 import agents, policy
from tier2.audit import AuditLog
from tier2.guard import Guard
from tier2.schemas import Mapping, Verdict
from tier2.tools.simulator import Book

REASONS = {"false_positive", "insufficient_evidence", "already_known", "out_of_scope", "other"}


class State(TypedDict, total=False):
    event: dict
    clean: str
    wrapped: str
    san: dict
    pkt: dict
    gate: dict
    mapping: dict
    hit: dict
    verdict: dict
    sim: dict
    policy: dict
    playbook: dict
    notification: dict
    decision: dict
    flags: list


class Sentinel:
    def __init__(self, mode="mock", audit_path="reports/runs/audit.jsonl", run_dir=None, cfg=None,
                 skeptic_enabled=True, gate_enabled=True, gate_mode="entity", policy_v=2):
        cfg = {**(cfg or load_settings()), "mode": mode}
        self.skeptic_on, self.gate_on = skeptic_enabled, gate_enabled
        self.market, self.bser = loader.series("market"), loader.series("borrower_series")
        self.name2id = {b["name"]: b["borrower_id"] for b in loader.portfolio()}
        self.cache, self.now = {}, [0.0]
        self.audit = AuditLog(audit_path, clock=lambda: self.now[0])
        self.policy_v = policy_v
        self.gate = Gate(mode=gate_mode)
        self.ctx = agents.Ctx(Book.load(), LLM(cfg), None, self.packet, {e["event_id"]: e for e in loader.events()},
                              self.gate.thr)
        self.ctx.guard = Guard(agents.make_tools(lambda: self.ctx), self.audit)
        self.run_dir = pathlib.Path(run_dir or f"reports/runs/{mode}")
        self.app = self._build()

    def packet(self, borrower_id, ts):
        k = (borrower_id, str(ts))
        if k not in self.cache:
            self.cache[k] = packet(self.market[self.market.issuer == borrower_id],
                                   self.bser[self.bser.borrower_id == borrower_id], ts)
        return self.cache[k]

    # ---- nodes -------------------------------------------------------------------------------------------
    def n_sanitize(self, s):
        e = s["event"]
        r = sanitize(e["text"], source=e["event_id"])
        self.audit.append("tier1", "sanitize", {"event": e["event_id"]},
                          {"families": sorted({f.family for f in r.findings}), "risk": r.risk}, e["event_id"])
        self.ctx.events_by_id[e["event_id"]] = {**e, "text": r.wrapped}  # read_source returns sanitised, delimited text
        return {"clean": r.cleaned, "wrapped": r.wrapped, "flags": [],
                "san": {"risk": r.risk, "families": sorted({f.family for f in r.findings})}}

    def n_gate(self, s):
        e = s["event"]
        hint = str(e.get("entity_hint") or "")
        i = self.name2id.get(hint)
        pkt = self.packet(i, e["timestamp"]) if i else None
        node = next((n for n in self.ctx.book.nodes.values() if n["name"].casefold() == hint.casefold()), None)
        in_book = node is not None and (node["type"] == "borrower" or any(t in self.ctx.book.borrowers for t, _ in self.ctx.book.out_edges[node["id"]]))
        d = self.gate.decide({**e, "text": s["clean"]}, pkt, in_book)
        if not self.gate_on:  # ablation: agents always awake
            d = {**d, "wake": True, "reasons": d["reasons"] + ["ablation: gate disabled"]}
        self.audit.append("tier1", "gate", {"event": e["event_id"]}, d, e["event_id"])
        return {"pkt": pkt, "gate": d}

    def n_mapper(self, s):
        self.ctx.flags = []
        m, hit = agents.mapper(self.ctx, s["event"], s["wrapped"])
        return {"mapping": m.model_dump(), "hit": hit}

    def n_skeptic(self, s):
        m = Mapping(**s["mapping"])
        if self.skeptic_on:
            v = agents.skeptic(self.ctx, s["event"], s["clean"], s["wrapped"], m, s["hit"], s.get("pkt"))
        else:
            v, fl = agents.citation.verify_claims(agents.naive_verdict(s["event"], m), s["event"]["event_id"], s["event"]["text"], s["event"]["timestamp"])
            self.ctx.flags += fl
        return {"verdict": v.model_dump(mode="json")}

    def n_sim(self, s):
        return {"sim": agents.simulate(self.ctx, s["event"], Mapping(**s["mapping"]), Verdict(**s["verdict"]), s.get("pkt"))}

    def n_policy(self, s):
        sim, pkt = s["sim"], s.get("pkt")
        p = policy.decide(s["verdict"]["label"], sim["min_headroom_after"], sim["total_ear"], sim["portfolio_exposure"],
                          pkt["run_days"] if pkt else 0, rules=self.policy_v,
                          new_breach=sim["new_breach"], eroded_tight=sim["eroded_tight"])
        self.audit.append("policy", "decide", {"verdict": s["verdict"]["label"]}, p, s["event"]["event_id"])
        return {"policy": p}

    def n_playbook(self, s):
        pb = agents.playbook(self.ctx, s["event"], Mapping(**s["mapping"]), Verdict(**s["verdict"]), s["sim"], s["policy"])
        return {"playbook": pb.model_dump(), "flags": s["flags"] + self.ctx.flags}

    def n_push(self, s):
        p, e = s["policy"], s["event"]
        if not p["push"]:
            return {"notification": None}
        n = {"event_id": e["event_id"], "level": p["level"], "recipient": p["recipient"], "pushed_at": e["timestamp"],
             "sla": p["sla"], "narrative": s["playbook"]["narrative"], "actions": s["playbook"]["actions"]}
        self.audit.append("publisher", "push", n, {"status": "queued"}, e["event_id"])
        return {"notification": n}

    def n_hitl(self, s):
        if not s["notification"]:
            return {"decision": {"decision": "none", "reason": "no human action required at this level"}}
        d = interrupt({"event_id": s["event"]["event_id"], "level": s["policy"]["level"],
                       "actions": s["playbook"]["actions"], "narrative": s["playbook"]["narrative"]})
        if not isinstance(d, dict) or d.get("decision") not in {"approve", "edit", "reject"}:
            raise ValueError("Decision must be approve, edit or reject")
        if d["decision"] == "reject" and d.get("reason_code") not in REASONS:
            raise ValueError("Reject requires a reason code")
        self.audit.append(f"human:{s['policy']['recipient']}", d["decision"], d, {"recorded": True}, s["event"]["event_id"])
        return {"decision": d}

    def _build(self):
        g = StateGraph(State)
        for name, fn in [("sanitize", self.n_sanitize), ("gate", self.n_gate), ("mapper", self.n_mapper),
                         ("skeptic", self.n_skeptic), ("sim", self.n_sim), ("policy", self.n_policy),
                         ("playbook", self.n_playbook), ("push", self.n_push), ("hitl", self.n_hitl)]:
            g.add_node(name, fn)
        g.add_edge(START, "sanitize")
        g.add_edge("sanitize", "gate")
        g.add_conditional_edges("gate", lambda s: "mapper" if s["gate"]["wake"] else END, ["mapper", END])
        for a, b in [("mapper", "skeptic"), ("skeptic", "sim"), ("sim", "policy"), ("policy", "playbook"),
                     ("playbook", "push"), ("push", "hitl"), ("hitl", END)]:
            g.add_edge(a, b)
        return g.compile(checkpointer=InMemorySaver())

    # ---- driver ------------------------------------------------------------------------------------------
    def process(self, event, decision=None):
        """Run one event. Alerts pause for a human unless an explicit decision is supplied."""
        if not isinstance(event, dict):
            raise TypeError("event must be a mapping")
        for key in ("event_id", "timestamp", "entity_hint", "source_type", "text"):
            if not isinstance(event.get(key), str) or not event[key].strip():
                raise ValueError(f"event.{key} must be a non-empty string")
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", event["event_id"]) or ".." in event["event_id"]:
            raise ValueError("event_id must be a safe filename identifier (letters, digits, dot, underscore, hyphen)")
        try:
            pd.Timestamp(event["timestamp"])
        except (TypeError, ValueError) as exc:
            raise ValueError("event.timestamp must be a valid date or timestamp") from exc
        self.now[0] = pd.Timestamp(event["timestamp"]).timestamp()
        cfg, t0, tok0 = {"configurable": {"thread_id": event["event_id"]}}, time.perf_counter(), self.ctx.llm.meter.tokens_in
        out = self.app.invoke({"event": event}, cfg)
        paused = bool(out.get("__interrupt__"))
        if paused and decision is not None:
            out = self.app.invoke(Command(resume=decision), cfg)
            paused = bool(out.get("__interrupt__"))
        rec = {k: v for k, v in out.items() if k != "__interrupt__"}
        if paused:
            rec["decision"] = {"decision": "pending", "reason": "waiting for human review"}
        else:
            rec.setdefault("decision", {"decision": "none", "reason": "no human action required"})
        rec["latency_s"] = round(time.perf_counter() - t0, 3)
        rec["llm_tokens_in"] = self.ctx.llm.meter.tokens_in - tok0
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / f"{event['event_id']}.json").write_text(json.dumps(rec, indent=1, default=str, ensure_ascii=False))
        return rec

    def resume(self, event_id, decision):
        """Resume a paused event after a real human decision and update its run record."""
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", str(event_id)) or ".." in str(event_id):
            raise ValueError("event_id must be a safe filename identifier")
        if not isinstance(decision, dict) or decision.get("decision") not in {"approve", "edit", "reject"}:
            raise ValueError("Decision must be approve, edit or reject")
        self.now[0] = time.time()
        cfg = {"configurable": {"thread_id": event_id}}
        out = self.app.invoke(Command(resume=decision), cfg)
        rec = {k: v for k, v in out.items() if k != "__interrupt__"}
        if out.get("__interrupt__"):
            rec["decision"] = {"decision": "pending", "reason": "waiting for human review"}
        self.run_dir.mkdir(parents=True, exist_ok=True)
        (self.run_dir / f"{event_id}.json").write_text(json.dumps(rec, indent=1, default=str, ensure_ascii=False))
        return rec
