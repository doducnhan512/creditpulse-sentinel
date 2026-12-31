"""Focus 5 (depth of impact analysis): checklist of simulator outputs against hand-computed fixtures."""
from tier2.tools import simulator as S


def checklist(book):
    near = lambda a, b: abs(a - b) < 1e-6
    items = []
    for i, v in {"B01": 80, "B02": 225, "B03": 140, "B04": 200, "B05": 113, "B06": 110, "B07": 170, "B08": 159,
                 "B09": 153, "B10": 76}.items():
        items.append((f"net_exposure {i}", near(S.net_exposure(book, i), v)))
    items.append(("portfolio exposure 1426", near(S.portfolio_exposure(book), 1426)))
    c = S.contagion_ear(book, "S01", 1.0)["per_node"]
    items += [("S01->B03 stress .45", near(c["B03"]["stress"], .45)),
              ("S01->B05 stress .0945", near(c["B05"]["stress"], .0945)),
              ("S01->B09 stress .01323", near(c["B09"]["stress"], .01323))]
    c3 = S.contagion_ear(book, "S03", 1.0)["per_node"]
    items += [("cycle B07 noisy-OR", near(c3["B07"]["stress"], 1 - .5 * (1 - .3 * .2 * .1 * .49))),
              ("cycle B08 noisy-OR", near(c3["B08"]["stress"], 1 - .7 * (1 - .5 * .25 * .7))),
              ("cycle never revisits source", "S03" not in c3)]
    cov = S.covenant_breach_distance(book, "B04", revenue_drop=.2)["covenants"]
    items += [("B04 current-ratio days-to-breach 18", near(cov["current_ratio"]["days_to_breach"], 18)),
              ("B04 interest-cover headroom after", near(cov["interest_cover"]["headroom_after"], (1.68 - 1.8) / 1.8)),
              ("B04 ltv headroom before", near(cov["ltv"]["headroom_before"], (.7 - .64) / .7))]
    w = S.run_whatif(book, "S01", 30)
    items += [("what-if B03 revenue drop .45", near(w["revenue_drop"]["B03"], .45)), ("what-if flags B03", "B03" in w["breached"])]
    ok = sum(v for _, v in items)
    return {"passed": ok, "total": len(items), "score": round(ok / len(items), 4), "failed": [n for n, v in items if not v]}


def alert_completeness(records):
    """Share of pushed alerts that carry exposure, EaR/headroom numbers, a valid citation and actions."""
    pushed = [r for r in records if r.get("notification")]
    ok = [r for r in pushed if r["sim"].get("total_ear") is not None and r["sim"].get("min_headroom_after") is not None
          and any(c["valid"] for c in r["verdict"]["claims"]) and r["playbook"]["actions"]]
    return {"pushed": len(pushed), "complete": len(ok), "share": round(len(ok) / len(pushed), 4) if pushed else None}
