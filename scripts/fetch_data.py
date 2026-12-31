"""Optional local price-history fetcher. Configure and verify tickers before use.

Downloads daily OHLCV into data/raw/<code>.csv. Existing files are cached by default;
pass --refresh to update them in place. Keep raw market data local unless its terms
explicitly permit redistribution. This data is not wired into the synthetic demo.
"""
import argparse
import pathlib
import re
import sys

import yaml

cfg = yaml.safe_load(pathlib.Path("config/tickers.yaml").read_text())
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--refresh", action="store_true", help="replace cached ticker CSVs with a fresh download")
args = parser.parse_args()
if not isinstance(cfg.get("tickers"), list) or not cfg["tickers"]:
    sys.exit("config/tickers.yaml has no tickers: add verified exchange symbols first.")
codes = [str(t.get("code", "")) for t in cfg["tickers"] if isinstance(t, dict)]
if len(codes) != len(cfg["tickers"]) or any(not re.fullmatch(r"[A-Za-z0-9.^=_-]{1,20}", c) for c in codes):
    sys.exit("Each ticker entry needs a safe `code` value (letters, digits, dot, dash, underscore or equals).")
if len(set(codes)) != len(codes):
    sys.exit("config/tickers.yaml contains duplicate ticker codes.")
try:
    import yfinance as yf
except ImportError:
    sys.exit("pip install yfinance")

out = pathlib.Path("data/raw")
out.mkdir(parents=True, exist_ok=True)
failed = []
for t in cfg["tickers"]:
    f = out / f"{t['code']}.csv"
    if f.exists() and not args.refresh:
        print("cached", f)
        continue
    try:  # network/rate-limit errors are per ticker; keep going
        df = yf.Ticker(t["code"]).history(period=f"{cfg['period_days']}d", auto_adjust=False)
        if df.empty:
            raise ValueError("empty result")
        df.reset_index().to_csv(f, index=False)
        print("saved", f, len(df), "rows")
    except Exception as e:  # noqa: BLE001
        failed.append((t["code"], str(e)))
if failed:
    for code, reason in failed:
        print(f"failed {code}: {reason}")
    sys.exit(f"{len(failed)} ticker download(s) failed; successful CSVs remain in {out}.")
print("failed: none")
