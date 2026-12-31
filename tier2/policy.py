"""Deterministic severity policy: the LLM may suggest a level but can never set it."""
import pathlib

import yaml

CFG = yaml.safe_load(pathlib.Path("config/policy.yaml").read_text())
TEXT_RISK = {"CONFIRMED_RISK", "CONTRADICTION_ALERT"}
WEAK = {"UNCONFIRMED_RUMOR", "INSUFFICIENT_EVIDENCE"}


def decide(verdict, min_headroom_after=None, total_ear=0.0, portfolio_exposure=1.0, persistent_days=0,
           llm_level=None, cfg=CFG, rules=2, new_breach=False, eroded_tight=False):
    """rules=1: original (absolute headroom<10% -> L3; persistence floor for any verdict).
    rules=2: L3 on a NEW breach or on eroded-and-tight headroom (a borrower already tight is a standing watch flag, not an
    event severity); persistence floor applies only to non-NOISE verdicts (signal-only distress is a separate alert stream)."""
    reasons = []
    if verdict in TEXT_RISK:
        level = "L2"
        reasons.append(f"{verdict} -> L2")
        if rules == 1 and min_headroom_after is not None and min_headroom_after < cfg["headroom_l3"]:
            level = "L3"
            reasons.append(f"post-shock covenant headroom {min_headroom_after:.1%} < {cfg['headroom_l3']:.0%}")
        if rules == 2 and (new_breach or eroded_tight):
            level = "L3"
            reasons.append("new covenant breach under shock" if new_breach else
                           f"covenant headroom eroded by >= {cfg['erosion_l3']:.0%} points and below {cfg['headroom_l3']:.0%}")
        share = total_ear / portfolio_exposure if portfolio_exposure else 0.0
        if share >= cfg["ear_share_l3"]:
            level = "L3"
            reasons.append(f"total EaR {share:.1%} of portfolio >= {cfg['ear_share_l3']:.0%}")
    elif verdict in WEAK:
        level = "L1"
        reasons.append(f"{verdict} -> L1 (Unverified)")
    else:
        level = "L0"
        reasons.append(f"{verdict} -> logged, no alert")
    if persistent_days >= cfg["persistent_days"] and level in ("L0", "L1") and (rules == 1 or verdict != "NOISE"):
        level = "L2"
        reasons.append(f"persistent hard-signal breach {persistent_days} days -> at least L2")
    spec = cfg["levels"][level]
    return {"level": level, "label": spec["label"], "push": spec["push"], "recipient": spec["recipient"],
            "sla": spec["sla"], "unverified": verdict in WEAK, "reasons": reasons,
            "llm_disagreement": llm_level is not None and llm_level != level, "llm_level": llm_level}
