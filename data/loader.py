"""Point-in-time access: anything returned is known at `ts` (date <= ts), never later."""
import json
import pathlib

import pandas as pd

D = pathlib.Path(__file__).parent


def events():
    return json.loads((D / "events.json").read_text())


def portfolio():
    return json.loads((D / "portfolio.json").read_text())


def graph():
    return json.loads((D / "graph.json").read_text())


def series(name):  # "market" or "borrower_series"
    return pd.read_csv(D / "processed" / f"{name}_synthetic.csv", parse_dates=["date"])


def asof(df, ts):
    return df[df["date"] <= pd.Timestamp(ts)]
