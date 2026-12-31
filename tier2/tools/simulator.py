"""Deterministic exposure simulator. Pure functions, no LLM, no randomness, no mutation of the Book.

Assumptions (all labelled illustrative):
- contagion path stress = severity * prod(dependency_share along path) * decay^(hops-1); paths combine by noisy-OR.
- covenant shocks: current ratio and interest cover scale with (1 - revenue_drop); LTV = baseline_ltv / (1 - collateral_drop).
- a share-price drop passes 1:1 into collateral value of borrowers flagged pledged_share_flag (assumption).
shortcut: substitutability and tenor are stored in the graph but do not enter the formulas yet.
"""
import json
import pathlib
from dataclasses import dataclass

import yaml


@dataclass(frozen=True)
class Book:
    borrowers: dict
    nodes: dict
    out_edges: dict
    cfg: dict

    @classmethod
    def load(cls, data="data", cfg="config/sim.yaml"):
        d = pathlib.Path(data)
        pf, g = json.loads((d / "portfolio.json").read_text()), json.loads((d / "graph.json").read_text())
        out = {n["id"]: [] for n in g["nodes"]}
        for e in g["edges"]:
            out[e["source"]].append((e["target"], e["dependency_share"]))
        return cls({b["borrower_id"]: b for b in pf}, {n["id"]: n for n in g["nodes"]}, out,
                   yaml.safe_load(pathlib.Path(cfg).read_text()))


def _clip(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def net_exposure(book, i):
    b = book.borrowers[i]
    secured = sum(c["value"] * (1 - c["haircut"]) for c in b["collateral"])
    return max(0.0, b["drawn"] + book.cfg["ccf"] * b["undrawn"] - secured)


def portfolio_exposure(book):
    return sum(net_exposure(book, i) for i in book.borrowers)


def source_severity(book, verdict, evidence_score, anomaly_score):
    s = book.cfg["severity"]
    return _clip(s["base"][verdict] * (0.5 + 0.5 * _clip(evidence_score)) + s["anomaly_weight"] * _clip(anomaly_score))


def direct_ear(book, borrower_id, severity):
    return _clip(severity) * net_exposure(book, borrower_id)


def contagion_ear(book, source_node, severity, max_hops=None):
    """Propagate along supplier->customer edges over simple paths (cycle-safe)."""
    max_hops = max_hops or book.cfg["max_hops"]
    decay, sev = book.cfg["decay"], _clip(severity)
    paths = {}  # node -> [(path, stress)]

    def walk(node, path, prod):
        if len(path) - 1 >= max_hops:  # edges walked so far
            return
        for nxt, share in book.out_edges[node]:
            if nxt in path:  # visited set: never revisit a node on this path (cycles, source)
                continue
            p, pr = path + [nxt], prod * share
            paths.setdefault(nxt, []).append((p, sev * pr * decay ** (len(p) - 2)))
            walk(nxt, p, pr)

    walk(source_node, [source_node], 1.0)
    per_node, total = {}, 0.0
    for n, ps in paths.items():
        miss = 1.0
        for _, s in ps:
            miss *= 1 - _clip(s)
        stress = 1 - miss
        ear = stress * net_exposure(book, n) if n in book.borrowers else 0.0
        per_node[n] = {"stress": stress, "ear": ear, "paths": [{"path": p, "stress": s} for p, s in ps]}
        total += ear
    return {"source": source_node, "severity": sev, "per_node": per_node, "total_ear": total}


def total_ear(book, source_node, severity):
    """Direct (if the source is a borrower) plus contagion EaR."""
    d = direct_ear(book, source_node, severity) if source_node in book.borrowers else 0.0
    return d + contagion_ear(book, source_node, severity)["total_ear"]


def covenant_breach_distance(book, borrower_id, revenue_drop=0.0, collateral_drop=0.0):
    b, h = book.borrowers[borrower_id], book.cfg["horizon_days"]
    rd, cd = _clip(revenue_drop), _clip(collateral_drop, 0.0, 0.99)
    base, cov = b["baseline"], b["covenants"]
    shocked = {"current_ratio": base["current_ratio"] * (1 - rd),
               "interest_cover": base["interest_cover"] * (1 - rd),
               "ltv": base["ltv"] / (1 - cd)}
    spec = {"current_ratio": (cov["current_ratio_floor"], "floor"), "interest_cover": (cov["interest_cover_floor"], "floor"),
            "ltv": (cov["ltv_cap"], "cap")}
    out = {}
    for k, (limit, kind) in spec.items():
        sign = 1 if kind == "floor" else -1
        before, after = sign * (base[k] - limit) / limit, sign * (shocked[k] - limit) / limit
        days = None  # linear path from baseline to shocked value over the horizon
        if before < 0:
            days = 0.0
        elif after < 0:
            days = h * (base[k] - limit) / (base[k] - shocked[k])
        out[k] = {"baseline": base[k], "shocked": shocked[k], "limit": limit, "headroom_before": before,
                  "headroom_after": after, "breach": after < 0, "days_to_breach": days}
    return {"borrower": borrower_id, "covenants": out, "breach": any(v["breach"] for v in out.values()),
            "min_headroom_before": min(v["headroom_before"] for v in out.values()),
            "min_headroom_after": min(v["headroom_after"] for v in out.values())}


def run_whatif(book, supplier_id, outage_days, price_drop_pct=0.0):
    """Outage cuts each direct customer's revenue by share*min(days/30,1); a price drop hits pledged-share borrowers' collateral."""
    sev = min(max(outage_days, 0) / 30, 1.0)
    drop = _clip(price_drop_pct)
    rev = {n: share * sev for n, share in book.out_edges[supplier_id] if n in book.borrowers}
    covs = {i: covenant_breach_distance(book, i, rev.get(i, 0.0), drop if book.borrowers[i]["pledged_share_flag"] else 0.0)
            for i in set(rev) | {i for i, b in book.borrowers.items() if b["pledged_share_flag"] and drop > 0}}
    return {"supplier": supplier_id, "outage_days": outage_days, "price_drop_pct": drop, "revenue_drop": rev,
            "covenants": covs, "contagion": contagion_ear(book, supplier_id, sev),
            "total_ear": total_ear(book, supplier_id, sev), "breached": sorted(i for i, c in covs.items() if c["breach"])}
