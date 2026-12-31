"""Copy the benchmark's Sentinel (v2) per-event runs + audit log into demo_data/ so the app runs offline.
Run after: python eval/benchmark.py"""
import pathlib
import shutil

src, dst = pathlib.Path("reports/runs/bench_C_sentinel"), pathlib.Path("demo_data")
if not (src / "E01.json").exists():
    raise SystemExit("run `python eval/benchmark.py` first")
(dst / "runs").mkdir(parents=True, exist_ok=True)
for f in src.glob("E*.json"):
    shutil.copy(f, dst / "runs" / f.name)
shutil.copy(src / "audit.jsonl", dst / "audit.jsonl")
for name in ("sanitizer.json", "benchmark.json", "silent.json", "redteam_round1.json", "redteam_round2.json"):
    shutil.copy(pathlib.Path("reports/results") / name, dst / name)
print("exported", len(list((dst / "runs").glob("E*.json"))), "runs ->", dst)
