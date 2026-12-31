# CreditPulse Sentinel (Team DTA, AC-BF-1060, Hong Kong AI Agent Challenge 2026-27)

Post-lending credit monitoring: quantitative gate -> multi-agent cross-verification -> deterministic exposure
simulation -> human approval. **Every entity, loan and event in this repository is SYNTHETIC.**
In mock mode the "LLM" components are keyword heuristics, not a language model.

## Quick start (no API key, no network)
    pip install -r requirements.txt
    python -m pytest -q                      # 137 tests
    streamlit run app/streamlit_app.py       # Control Room, reads demo_data/

The Control Room includes an English / 简体中文 selector. Original synthetic event text and evidence quotations remain in their authored language; interface labels and controls switch language.
    python eval/benchmark.py                 # regenerates reports/results/*, mock mode
    python scripts/export_demo_runs.py       # refresh demo_data/ after a benchmark run

## Layout
- `tier1/` sanitiser (prompt-injection shield), detectors (robust Z, EWMA, Isolation Forest), event gate
- `tier2/` simulator (pure functions), policy (deterministic L0-L3), guard + hash-chained audit, agents, LangGraph pipeline, silent-distress scan
- `llm/` OpenAI-compatible client with live / record / replay / mock modes, cassette store, budget meter. Key only via env `LLM_API_KEY`.
- `eval/` metrics, baselines, benchmark, calibration scripts. Every number in `reports/results/` is produced by code.
- `data/` synthetic events (hash-frozen), portfolio, supply-chain graph, seeded series. See `DATA_DISCLOSURE.md`.

## Honest status
See `PROGRESS.md` and `DECISIONS.md`. Benchmark numbers are mock-mode plumbing checks on 25 designer-labelled synthetic events;
they are not evidence of language-model performance. Real runs need cassettes recorded with a SCNet.AI key (`llm.mode: record`).

## Data and operating boundaries
- The offline demo uses only synthetic companies, loans, events and market series. It makes no real borrower recommendation.
- `data/raw/` is optional and currently empty. To collect public price history, fill `config/tickers.yaml` with tickers you have verified, then run `python scripts/fetch_data.py`. Yahoo Finance access through `yfinance` is unofficial and subject to Yahoo's terms; do not redistribute data without checking rights.
- Public price history cannot validate loan exposure, collateral or covenant calculations. Those require authorised portfolio data. Keep the current synthetic book for demos unless an approved anonymised source is available.
- For a self-contained demo, run from this directory so relative config/data paths resolve correctly. Use `SUBMISSION_BRIEF.md` for the demo narrative and submission checklist.
- `submission/` contains the proposal, demo recording and their build scripts. PPTX, MP4 and WebM deliverables stay in the local workspace and are intentionally excluded from the GitHub repository.
- The 10-slide proposal uses simplified-Chinese subtitles and click-advanced fade transitions. The full Control Room tour has English narration with bilingual English / simplified-Chinese captions; the SRT sidecar has Chinese subtitles.
- Competition entry details supplied for the deck: participant reference `AC-BF-1060`, team `DTA`, assigned challenge track `Business & Finance`.
