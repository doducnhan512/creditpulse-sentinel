"""Build SYNTHETIC portfolio.json, graph.json and seeded series. Amounts in HKD million. All entities fictional."""
import json
import pathlib

import numpy as np
import pandas as pd

SEED, T0 = 20261216, "2026-11-16"
B = [  # id, name, sector, drawn, undrawn, collateral(type,value,haircut), cr_floor, ic_floor, ltv_cap, pledged, cr, ic, ltv
 ("B01", "Pearl Delta Logistics", "Logistics", 320, 80, ("property", 400, 0.30), 1.2, 2.0, 0.70, True, 1.50, 3.2, 0.55),
 ("B02", "Harbourline Steel", "Manufacturing", 450, 150, ("machinery", 500, 0.40), 1.2, 2.5, 0.65, False, 1.35, 3.0, 0.60),
 ("B03", "Kwun Tong Components", "Manufacturing", 260, 60, ("receivables", 200, 0.25), 1.3, 2.5, 0.65, False, 1.60, 3.8, 0.50),
 ("B04", "Jade Peak Properties", "Property", 800, 100, ("property", 1000, 0.35), 1.1, 1.8, 0.70, True, 1.25, 2.1, 0.64),
 ("B05", "Lantau Appliances", "Consumer", 210, 40, ("inventory", 180, 0.35), 1.2, 2.5, 0.60, False, 1.55, 4.0, 0.45),
 ("B06", "Bauhinia Foods", "Consumer", 180, 70, ("inventory", 150, 0.30), 1.3, 3.0, 0.60, False, 1.18, 3.4, 0.52),
 ("B07", "Tsing Yi Chemicals", "Chemicals", 380, 120, ("plant", 450, 0.40), 1.2, 2.5, 0.65, False, 1.30, 2.9, 0.58),
 ("B08", "Greater Bay Textiles", "Textiles", 240, 30, ("inventory", 160, 0.40), 1.2, 2.0, 0.65, False, 1.15, 1.9, 0.66),
 ("B09", "Silvercord Electronics", "Electronics", 290, 90, ("receivables", 260, 0.30), 1.3, 3.0, 0.60, False, 1.40, 2.7, 0.54),
 ("B10", "Victoria Retail Group", "Retail", 340, 60, ("property", 420, 0.30), 1.1, 2.5, 0.65, True, 1.45, 3.1, 0.56),
]
SUP = {"S01": "Sinoforge Metals", "S02": "Anchor Port Supplies", "S03": "Rosewood Chemicals Trading",
       "S04": "Pacific Resin Co", "S05": "Orchard Grain Traders", "S06": "Nova Packaging", "S07": "Delta Freight Agents",
       "S08": "Redwood Plastics", "S09": "Summit Alloys", "S10": "Crescent Chips", "S11": "Harbor Fuel Co",
       "S12": "Ironbridge Coke", "S13": "Golden Mile Wholesale", "S14": "Cotton Source Ltd", "S15": "Skyline Cement", "S16": "Maple Moulds"}
# supplier -> customer, dependency_share, tenor_months, substitutability (0 hard .. 1 easy)
EDGES = [("S01", "B03", .45, 24, .3), ("B03", "B05", .30, 12, .5), ("B05", "B09", .20, 12, .6),
         ("S02", "B02", .35, 18, .4), ("S02", "B01", .25, 18, .4), ("B02", "B01", .15, 12, .5), ("B01", "B06", .20, 12, .6),
         ("S03", "B07", .50, 24, .3), ("S03", "B08", .30, 12, .4), ("B07", "B08", .25, 12, .5),
         ("B08", "B09", .20, 12, .5), ("B09", "B07", .10, 6, .7),  # cycle B07->B08->B09->B07
         ("S04", "B04", .20, 12, .6), ("S05", "B06", .30, 12, .5), ("S06", "B10", .25, 6, .8), ("S07", "B10", .15, 6, .8),
         ("S08", "B05", .20, 12, .6), ("S09", "B03", .15, 12, .6), ("S10", "B09", .30, 18, .3), ("S11", "B01", .10, 6, .9),
         ("S12", "B02", .10, 6, .8), ("B06", "S13", .20, 12, .7), ("S14", "B08", .15, 12, .7), ("S15", "B04", .10, 12, .7),
         ("S16", "B05", .10, 6, .8)]


def book():
    pf = [{"borrower_id": r[0], "name": r[1], "sector": r[2], "drawn": r[3], "undrawn": r[4],
           "collateral": [{"type": r[5][0], "value": r[5][1], "haircut": r[5][2]}],
           "covenants": {"current_ratio_floor": r[6], "interest_cover_floor": r[7], "ltv_cap": r[8]},
           "pledged_share_flag": r[9], "baseline": {"current_ratio": r[10], "interest_cover": r[11], "ltv": r[12]},
           "is_synthetic": True, "note": "Hypothetical borrower; not a real company or loan."} for r in B]
    nodes = [{"id": r[0], "name": r[1], "type": "borrower"} for r in B] + \
            [{"id": k, "name": v, "type": "counterparty"} for k, v in SUP.items()]
    edges = [{"source": a, "target": b, "dependency_share": s, "tenor_months": t, "substitutability": sub}
             for a, b, s, t, sub in EDGES]
    return pf, {"nodes": nodes, "edges": edges, "is_synthetic": True}


def series():
    rng = np.random.default_rng(SEED)
    days = pd.bdate_range(end=T0, periods=90)
    n, mk, bs = len(days), [], []
    shock = {d: -0.05 for d in days if str(d.date()) == "2026-11-14"}
    for r in B:
        i, px = r[0], float(rng.uniform(4, 20))
        base_v = float(rng.uniform(2e6, 8e6))
        ret = rng.normal(0.0002, 0.015, n)
        vol = base_v * rng.lognormal(0, 0.25, n)
        for k, d in enumerate(days):
            ret[k] += shock.get(d, 0) + rng.normal(0, 0.01) * (d in shock)
        last = lambda a: slice(n - a, n)
        if i == "B04":
            vol[last(12)] *= 3.5; ret[last(12)] *= 0.3; ret[n - 4] -= 0.10; ret[n - 1] -= 0.08
        if i == "B07":
            vol[last(5)] *= 2.5
        if i == "B06":
            vol[n - 4] *= 3.2
        if i == "B01":
            ret[last(15)] -= 0.006
        close = px * np.exp(np.cumsum(ret))
        opn = np.r_[close[0], close[:-1]] * (1 + rng.normal(0, 0.003, n))
        hi = np.maximum(opn, close) * (1 + np.abs(rng.normal(0, 0.004, n)))
        lo = np.minimum(opn, close) * (1 - np.abs(rng.normal(0, 0.004, n)))
        mk.append(pd.DataFrame({"issuer": i, "date": days, "open": opn, "high": hi, "low": lo, "close": close,
                                "volume": vol.round(), "is_synthetic": True}))
        eps, cr = rng.normal(0, 0.004, n), np.full(n, float(r[10]))
        for k in range(1, n):  # AR(1) mean-reverting liquidity ratio around the baseline (phi=0.9)
            cr[k] = r[10] + 0.9 * (cr[k - 1] - r[10]) + eps[k]
        dq = np.clip(rng.poisson(0.3, n), 0, None).astype(float)
        if i == "B06":
            head = 1.45 + (cr[:n - 40] - r[10])  # same AR(1) noise, centred on 1.45
            cr = np.r_[head, np.linspace(head[-1], 1.18, 40)]  # matches event E25 text (1.45 -> 1.18)
        if i == "B08":
            dq[last(10)] += np.arange(1, 11)
        if i == "B09":
            cr[last(20)] -= np.linspace(0, 0.15, 20)
        bs.append(pd.DataFrame({"borrower_id": i, "date": days, "liquidity_ratio": cr.round(3),
                                "delinquency_days": dq, "is_synthetic": True}))
    return pd.concat(mk), pd.concat(bs)


if __name__ == "__main__":
    pf, g = book()
    pathlib.Path("data/portfolio.json").write_text(json.dumps(pf, indent=1))
    pathlib.Path("data/graph.json").write_text(json.dumps(g, indent=1))
    m, s = series()
    m.to_csv("data/processed/market_synthetic.csv", index=False)
    s.to_csv("data/processed/borrower_series_synthetic.csv", index=False)
    print(len(pf), "borrowers;", len(g["nodes"]), "nodes;", len(g["edges"]), "edges;", len(m), "price rows;", len(s), "series rows")
