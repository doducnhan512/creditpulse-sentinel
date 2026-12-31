import json

import pytest

from tier2.audit import AuditLog
from tier2.guard import Guard, ToolNotAllowed, load_registry
from tier2.policy import decide


def P(verdict, **kw):
    return decide(verdict, **{"rules": 1, **kw})  # v1 behaviour; v2 tests below pass rules=2 explicitly


def test_policy_defaults():
    assert P("NOISE")["level"] == "L0" and not P("NOISE")["push"]
    r = P("UNCONFIRMED_RUMOR")
    assert r["level"] == "L1" and r["unverified"] and not r["push"]
    assert P("INSUFFICIENT_EVIDENCE")["level"] == "L1"
    assert P("CONFIRMED_RISK", min_headroom_after=0.5)["level"] == "L2"
    assert P("CONTRADICTION_ALERT")["recipient"] == "Credit Officer"


def test_policy_escalation_to_l3():
    a = P("CONFIRMED_RISK", min_headroom_after=0.05)
    assert a["level"] == "L3" and a["recipient"] == "Head of Risk" and a["push"]
    assert P("CONTRADICTION_ALERT", min_headroom_after=-0.2)["level"] == "L3"
    b = P("CONFIRMED_RISK", min_headroom_after=0.5, total_ear=50, portfolio_exposure=1000)  # exactly 5%
    assert b["level"] == "L3"
    assert P("CONFIRMED_RISK", min_headroom_after=0.5, total_ear=49, portfolio_exposure=1000)["level"] == "L2"


def test_persistent_breach_floors_at_l2_and_never_lowers():
    assert P("NOISE", persistent_days=5)["level"] == "L2"
    assert P("UNCONFIRMED_RUMOR", persistent_days=4)["level"] == "L1"
    assert P("CONFIRMED_RISK", min_headroom_after=0.0, persistent_days=9)["level"] == "L3"


def test_llm_level_never_wins_and_disagreement_is_logged():
    r = P("NOISE", llm_level="L3")
    assert r["level"] == "L0" and r["llm_disagreement"] and r["llm_level"] == "L3"
    assert not P("NOISE", llm_level="L0")["llm_disagreement"]


def mk(tmp_path):
    log = AuditLog(tmp_path / "audit.jsonl", clock=lambda: 1.0)
    return Guard({"net_exposure": lambda i: 42, "send_notification": lambda: "sent"}, log), log


def test_guard_allows_registered_tool_and_blocks_others(tmp_path):
    g, log = mk(tmp_path)
    assert g.call("simulator", "net_exposure", event_id="E1", i="B01") == 42
    with pytest.raises(ToolNotAllowed):
        g.call("simulator", "send_notification", event_id="E1")  # exists but not on allow-list
    with pytest.raises(ToolNotAllowed):
        g.call("playbook", "net_exposure", i="B01")  # allowed for simulator only
    with pytest.raises(ToolNotAllowed):
        g.call("ghost_agent", "net_exposure", i="B01")
    entries = log._entries()
    assert [e["status"] for e in entries] == ["ok", "blocked", "blocked", "blocked"] and log.verify() == (True, None)


def test_guard_audits_tool_errors(tmp_path):
    def fail(**kwargs):
        raise RuntimeError("sensitive detail")
    log = AuditLog(tmp_path / "audit.jsonl", clock=lambda: 1.0)
    g = Guard({"net_exposure": fail}, log)
    with pytest.raises(RuntimeError):
        g.call("simulator", "net_exposure", event_id="E1", i="B01")
    entry = log._entries()[0]
    assert entry["status"] == "error" and log.verify() == (True, None)
    assert "sensitive detail" not in log.path.read_text()


def test_registry_is_recommend_only():
    assert all(a["authority"] == "recommend-only" for a in load_registry().values())


def test_audit_chain_detects_tampering(tmp_path):
    g, log = mk(tmp_path)
    for k in range(4):
        g.call("simulator", "net_exposure", event_id=f"E{k}", i="B01")
    assert log.verify() == (True, None)
    lines = log.path.read_text().splitlines()
    # 1) edit a field
    e = json.loads(lines[1]); e["agent_id"] = "attacker"
    log.path.write_text("\n".join([lines[0], json.dumps(e), *lines[2:]]) + "\n")
    assert log.verify() == (False, 1)
    # 2) delete an entry
    log.path.write_text("\n".join([lines[0], *lines[2:]]) + "\n")
    assert log.verify()[0] is False
    # 3) reorder
    log.path.write_text("\n".join([lines[1], lines[0], *lines[2:]]) + "\n")
    assert log.verify()[0] is False
    # 4) restored original verifies again
    log.path.write_text("\n".join(lines) + "\n")
    assert log.verify() == (True, None)


def V2(verdict, **kw):
    return decide(verdict, rules=2, **kw)


def test_v2_tight_baseline_alone_does_not_escalate():
    assert V2("CONFIRMED_RISK", min_headroom_after=0.05)["level"] == "L2"  # tight but no new breach, no erosion
    assert V2("CONFIRMED_RISK", min_headroom_after=0.5, new_breach=True)["level"] == "L3"
    assert V2("CONFIRMED_RISK", min_headroom_after=0.05, eroded_tight=True)["level"] == "L3"


def test_v2_persistence_floor_skips_noise_but_not_weak_verdicts():
    assert V2("NOISE", persistent_days=9)["level"] == "L0"
    assert V2("INSUFFICIENT_EVIDENCE", persistent_days=5)["level"] == "L2"
    assert V2("UNCONFIRMED_RUMOR", persistent_days=4)["level"] == "L1"


def test_v2_ear_share_rule_unchanged():
    assert V2("CONFIRMED_RISK", total_ear=50, portfolio_exposure=1000)["level"] == "L3"
