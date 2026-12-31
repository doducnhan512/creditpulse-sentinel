# ruff: noqa: C408
"""Pure helpers for the Control Room (no Streamlit import): loading, as-of filtering, tables, figures."""
import json
import pathlib
import time

import networkx as nx
import plotly.graph_objects as go

from tier2.tools import simulator as S

DEMO = pathlib.Path("demo_data")
LEVEL_NUM = {"L0": 0, "L1": 1, "L2": 2, "L3": 3}
COLORS = ["#e8eef3", "#f2d96b", "#f0953a", "#c0392b"]


class DemoMissing(RuntimeError):
    pass


def load_runs(demo=DEMO):
    files = sorted((pathlib.Path(demo) / "runs").glob("E*.json"))
    if not files:
        raise DemoMissing("Demo data not found. Run `python eval/benchmark.py` then `python scripts/export_demo_runs.py`.")
    out = {}
    for f in files:
        r = json.loads(f.read_text())
        out[r["event"]["event_id"]] = r
    return out


def asof(runs, ts):
    """Records for events at or before `ts` (ISO date string): nothing later is visible."""
    return [r for r in runs.values() if r["event"]["timestamp"] <= ts]


def alert_rows(records):
    rows = []
    for r in records:
        if not r["gate"]["wake"]:
            continue
        p = r["policy"]
        rows.append({"event_id": r["event"]["event_id"], "date": r["event"]["timestamp"], "entity": r["event"]["entity_hint"],
                     "level": p["level"], "verdict": r["verdict"]["label"], "pushed": bool(r.get("notification")),
                     "total_ear": round(r["sim"]["total_ear"], 1), "latency_s": r["latency_s"]})
    return sorted(rows, key=lambda x: (-LEVEL_NUM[x["level"]], x["date"]), reverse=False)


def heat_rows(book, records):
    rows = []
    for b in book.borrowers:
        mine = [r for r in records if r["gate"]["wake"] and b in r["mapping"]["borrower_ids"]]
        lvl = max((LEVEL_NUM[r["policy"]["level"]] for r in mine), default=0)
        ear = max((r["sim"]["total_ear"] for r in mine), default=0.0)
        rows.append({"borrower_id": b, "name": book.borrowers[b]["name"], "level": lvl, "alerts": len(mine),
                     "net_exposure": round(S.net_exposure(book, b), 1), "max_ear": round(ear, 1)})
    return rows


def heat_figure(rows, language="en"):
    n = len(rows)
    cols = 5
    grid = [[rows[r * cols + c]["level"] if r * cols + c < n else None for c in range(cols)] for r in range((n + cols - 1) // cols)]
    txt = [[(f"{rows[r * cols + c]['borrower_id']}<br>L{rows[r * cols + c]['level']}" if r * cols + c < n else "") for c in range(cols)]
           for r in range(len(grid))]
    net_label = "净敞口" if language == "zh" else "net exposure"
    ear_label = "最高风险敞口" if language == "zh" else "max EaR"
    hov = [[(f"{rows[r * cols + c]['name']}<br>{net_label} HK${rows[r * cols + c]['net_exposure']}m<br>{ear_label} HK${rows[r * cols + c]['max_ear']}m"
             if r * cols + c < n else "") for c in range(cols)] for r in range(len(grid))]
    fig = go.Figure(go.Heatmap(z=grid, text=txt, texttemplate="%{text}", hovertext=hov, hoverinfo="text", zmin=0, zmax=3, xgap=4,
                               ygap=4, colorscale=[[i / 3, c] for i, c in enumerate(COLORS)], showscale=False))
    fig.update_layout(height=260, margin=dict(l=0, r=0, t=10, b=0), yaxis=dict(autorange="reversed", visible=False),
                      xaxis=dict(visible=False))
    return fig


def graph_figure(book, stress=None, source=None, language="en"):
    stress = stress or {}
    G = nx.Graph([(a, b) for a, outs in book.out_edges.items() for b, _ in outs])
    G.add_nodes_from(book.nodes)
    pos = nx.spring_layout(G, seed=7, k=0.9)
    ex, ey = [], []
    for a, b in G.edges:
        ex += [pos[a][0], pos[b][0], None]
        ey += [pos[a][1], pos[b][1], None]
    ids = list(G.nodes)
    fig = go.Figure([go.Scatter(x=ex, y=ey, mode="lines", line=dict(width=1, color="#b0b8c0"), hoverinfo="none"),
                     go.Scatter(x=[pos[i][0] for i in ids], y=[pos[i][1] for i in ids], mode="markers+text", text=ids,
                                textposition="top center",
                                marker=dict(size=[26 if i == source else 18 for i in ids], color=[stress.get(i, 0) for i in ids],
                                            colorscale="Reds", cmin=0, cmax=1, line=dict(width=[3 if i == source else 1 for i in ids],
                                            color="#222"), symbol=["circle" if book.nodes[i]["type"] == "borrower" else "square"
                                                                   for i in ids]),
                                hovertext=[(f"{book.nodes[i]['name']}（压力 {stress.get(i, 0):.2f}）" if language == "zh"
                                            else f"{book.nodes[i]['name']} (stress {stress.get(i, 0):.2f})") for i in ids], hoverinfo="text")])
    fig.update_layout(height=430, showlegend=False, margin=dict(l=0, r=0, t=10, b=0), xaxis=dict(visible=False),
                      yaxis=dict(visible=False))
    return fig


def timed_whatif(book, supplier, days, drop):
    t0 = time.perf_counter()
    w = S.run_whatif(book, supplier, days, drop)
    return w, (time.perf_counter() - t0) * 1000


def suppliers(book):
    return [n for n in book.nodes if any(t in book.borrowers for t, _ in book.out_edges[n])]
