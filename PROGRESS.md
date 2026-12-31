# PROGRESS (20 Dec 2026 — 14 days to Round 1)
## Done
- P0 (partial): repo scaffold, config/settings.yaml, llm/{client,cassette,meter}.py (modes live/record/replay/mock, budget cap), 5 tests green, ruff clean, Makefile, snapshot/restore scripts.
## NEXT
1. P0 finish: config loader for policy/agents yaml + pipeline smoke test (needs tier2 stub) — fold into P1/P3 slice.
2. P1 thin slice: toy events.json (3 storylines, synthetic-tagged), portfolio.json, graph.json, point-in-time test. scripts/fetch_data.py for the user.
3. P2 Tier 1: sanitizer first (pure Python, no data needed), then detectors.
## Known issues
- No network to yfinance/HKEX/SCNet from sandbox (only PyPI). Real data must come from the user's machine.
- Measured numbers so far: none.

## Update — P2 sanitizer (20 Dec)
- Done: tier1/sanitizer.py (NFKC, invisible chars, HTML comment/hidden CSS, homoglyphs, base64 incl. decoded scan, 7 injection families EN+zh, quarantine + diff + risk + delimiters), tests/corpus.py (26 attacks, 15 benign), eval/sanitizer_eval.py -> reports/results/sanitizer.json, 48 tests green.
- Measured (pilot, self-authored corpora, NOT independent): see reports/results/sanitizer.json. Initial run had 2 FPs (URL path read as base64; "model must"); fixed in code and logged below. Corpora were not altered.
- Weakness: patterns and attacks written by the same author -> block rate is optimistic; P6 red-team must add unseen variants.
## NEXT
1. P1 thin data: toy events.json (3 storylines, SYNTHETIC tags), portfolio.json, graph.json + point-in-time test; scripts/fetch_data.py for the user.
2. Tier 1 detectors (robust Z, EWMA, IsolationForest) on synthetic series + gate.

## Update — P1 thin data (20 Dec)
- Done: 25 SYNTHETIC labelled events (quotas 6/5/5/3/3/2/1, split 10 dev / 15 test, hash frozen), 10 hypothetical borrowers, graph 26 nodes / 25 edges incl. cycle B07-B08-B09 and chains S01-B03-B05-B09, S02-B02-B01-B06, seeded OHLCV + liquidity/delinquency series with planted anomalies, data/loader.py (point-in-time `asof`), scripts/fetch_data.py + config/tickers.yaml (for the user), DATA_DISCLOSURE.md. 55 tests green, ruff clean.
- Real market layer: NOT done (sandbox cannot reach Yahoo/HKEX). Needs candidate issuers + verified sources.
## NEXT
1. Tier 1 detectors (robust Z, EWMA, Isolation Forest, anomaly_score) on market_synthetic.csv + gate (material filing list) + tests on planted anomalies; tune on dev only.
2. Web-search proposal of real HK distress candidates with primary-source URLs (tag HUMAN-VERIFY); user fills config/tickers.yaml.
3. Deterministic simulator (net_exposure, contagion_ear, covenant distance, what-if) + hand-computed tests.

## Update — P2 Tier 1 detectors + gate (20 Dec)
- Done: tier1/detectors.py (robust Z, EWMA chart, 2-fold out-of-sample Isolation Forest, noisy-OR anomaly_score + reason string), tier1/gate.py (material-filing list + score, counts skipped/avoided LLM calls), eval/tier1_eval.py (threshold calibrated on calm background only), tests/test_tier1.py incl. no-look-ahead test. 65 tests green, ruff clean.
- Measured (pilot, synthetic; see reports/results/tier1.json): gate threshold 0.941 -> 5.6% pass-through on calm background (90 samples). Events: dev positives woken 4/6 (missed E10, E18), dev negatives woken 2/4; test positives woken 6/9 (missed E09, E11, E19), test negatives woken 2/6. 11 of 25 events skipped = 11 avoided agent runs.
- Weaknesses: (1) gate misses soft-only cases (PR vs. reality, supplier events with no price series) — by design these rely on Mapper/Skeptic only if woken; consider a graph-aware wake rule (decide on DEV evidence only). (2) Planted persistent anomalies (B06, B09) wake every later event about those names, counted as gate false wakes. (3) first run peeked at test results before 3 method fixes (see DECISIONS D11; run0 kept). (4) Detector scalings were never tuned on real data.
## NEXT
1. tier2 deterministic simulator (net_exposure, contagion_ear w/ cycles, covenant_breach_distance, run_whatif) + hand-computed fixtures + monotonicity tests.
2. Policy engine (L1/L2/L3), guard, hash-chained audit log, citation verifier.
3. Then LangGraph pipeline in mock mode (P0 smoke test), then 3 storyline replay packs.

## Update — P3 deterministic core (20 Dec)
- Done: tier2/tools/simulator.py (net_exposure, direct_ear, cycle-safe contagion_ear with noisy-OR, covenant_breach_distance with days-to-breach, run_whatif, source_severity), config/sim.yaml, tier2/policy.py + config/policy.yaml (L0-L3, persistent-breach floor, LLM disagreement logged, LLM never sets level), tier2/audit.py (hash chain + verify), tier2/guard.py + config/agents.yaml (4 recommend-only agents, allow-list, blocked calls audited). 85 tests green, ruff clean.
- Hand-computed fixtures pass: portfolio net exposure 1426 (per borrower 80/225/140/200/113/110/170/159/153/76); S01 chain stress 0.45 / 0.0945 / 0.01323; cycle S03 noisy-OR for B07 and B08; B04 covenant days-to-breach 18.0 (current ratio).
- A bug was caught by the hand fixture, not by the code review: hop limit counted nodes instead of edges (B09 missing at 3 hops). Fixed.
- Limits: audit chain detects edits/deletes/reorders in the middle but NOT truncation of the last entries unless the head hash is anchored elsewhere (plan: print head hash in the audit export). Substitutability/tenor not used in formulas. Price-drop pass-through 1:1 to pledged-share borrowers is an assumption. B04 starts with LTV headroom 8.6% (<10%), so any CONFIRMED_RISK on B04 escalates to L3 by policy.
## NEXT
1. Tier 2 agents + LangGraph graph in mock mode: schemas.py (Pydantic), citation verifier, number-provenance check, entity_mapper, skeptic, simulator node, policy node, playbook, HITL interrupt; smoke test over all 25 events through Gate -> graph with the cassette/mock LLM.
2. 3 storyline replay packs; then P4 benchmark (static rules vs single LLM vs Sentinel) with the 7 official focuses.

## Update — P3 agents + LangGraph pipeline (20 Dec, after /resume; video + PPTX work PAUSED by the user)
- Done: tier2/schemas.py (strict Pydantic), tier2/citation.py (quote/timestamp verification + downgrade, number-provenance check), tier2/agents.py (mapper, skeptic, simulate, playbook; tools via Guard), tier2/graph.py (LangGraph: sanitize -> gate -> mapper -> skeptic -> sim -> policy -> playbook -> push -> HITL interrupt; reasoning log per event in reports/runs/<mode>/), eval/calibrate_shock.py (dev only). 101 tests green, ruff clean.
- Smoke: all 25 events run end-to-end in MOCK mode with the network blocked; audit chain valid; 0 blocked calls; injection in a filing cannot lower the policy level; Reject needs a reason code.
- IMPORTANT: verdicts and mapping in mock mode are keyword heuristics written by the designer (self-fitting to my own synthetic events). They are plumbing tests, NOT LLM performance. No benchmark number from mock mode may be reported as Sentinel's quality.
- Finding: the spec's "headroom < 10% => L3" rule makes L3 inevitable for borrowers whose BASELINE headroom is already <10% (B07, B04). Consider a delta-based rule or a documented exception; decide on DEV evidence only (D12).
- Gate misses (E09, E10, E11, E18, E19) still never reach the agents.
## NEXT
1. User: SCNet key + model list -> record mode (needs network; the sandbox cannot reach SCNet, so recording must happen on the user's machine or via a proxy). Decide how to obtain real LLM cassettes.
2. P4 benchmark harness: static-rules baseline, single-LLM baseline, Sentinel, ablations; 7 official focuses; bootstrap CIs; honest labelling of mock vs LLM runs.
3. P5 Streamlit Control Room (+ time-travel replay) before P6 red-team. Video script and PPTX are PAUSED per user.

## Update — P4 benchmark harness (20 Dec)
- Done: eval/metrics.py (exact definitions, Wilson CIs, macro-F1, ordinal MAE, censored latency; tested), eval/baselines.py (A static rules, B single LLM), eval/impact.py, eval/benchmark.py (A, B, C, C-no-skeptic, C-no-gate; dev/test/all; 7 official focuses; tokens with measured vs projection; error_analysis.md; results.csv). Ablation switches in Sentinel. 110+ tests green.
- RESULTS ARE MOCK-MODE (designer-written heuristics). Not evidence of LLM performance. Charts (PNG) not produced yet.
- Mock numbers (binary F1 dev/test): A 0.83/0.95, B 0.83/0.95, C 0.67/0.75, C-no-skeptic 0.67/0.71, C-no-gate 0.86/0.95. 4-class macro-F1: C 0.25/0.32 (over-escalation to L3). Push to correct role within SLA: 5/15 (CI 15-58%). Tokens per 1,000 events measured: B 145k, C 343k (C is 2.4x B here), projection on calm stream 76% reduction (not a measurement). Focus 5 checklist 22/22 reuses unit-test fixtures (regression, not independent).
- Honest reading: with these heuristics the gate costs recall and the policy over-escalates; the claim "Sentinel beats baselines" is NOT supported yet. The skeptic's value (removing FPs) shows only weakly (test FP 1 vs 2 without it).
## NEXT (decide with user)
1. Policy v2 from DEV evidence: persistence floor only for non-NOISE verdicts (or a separate hard-signal alert), headroom rule on delta/new-breach, graph-aware wake rule for counterparties; re-run with disclosure D14.
2. Record real LLM cassettes (user machine, SCNet key) and rerun B and C in replay mode x3 for variance.
3. P5 Control Room; P6 red-team. Video/PPTX still paused.

## Update — v2 policy/gate + silent stream (21 Dec)
- Done: policy rules=2, entity-first gate, `Sentinel(gate_mode, policy_v)` (v1 reproduces earlier numbers: 14 woken), tier2/silent.py, eval/silent_eval.py, benchmark now reports C_v1 vs C_sentinel (v2). 114 tests green, ruff clean.
- Mock results (NOT LLM; test split contaminated for v2, see D15): binary F1 dev/test — A 0.83/0.95, B 0.83/0.95, C_v1 0.67/0.75, C_v2 1.00/1.00, C_no_skeptic 0.75/0.78 (FP 4 and 5), C_no_gate = C_v2. 4-class macro-F1 C_v2 0.29/0.35 (over-escalation to L3 remains). Push to correct role 5/15. Alert completeness 15/15.
- The ONLY informative ablation: removing the skeptic adds 4 dev and 5 test false positives (mock heuristic skeptic = DEBUNK keywords written by the designer, so even this is weak).
- Tokens per 1,000 events (measured, mock estimates): B 145k, C_v1 343k, C_v2 581k. The entity gate wakes 24/25 events, so on this event-rich set there is NO token saving (-300% vs B). Saving can only appear on a real stream dominated by unrelated entities: unmeasured hypothesis.
- Silent-distress stream (label-free, planted anomalies): detected 4/6 (lags 0, 9, 3, 4 days), missed B01 (slow price drift) and B07 (5-day volume burst), 0 false alert days on 208 calm borrower-days.
## NEXT
1. User: SCNet key -> record real LLM cassettes (the only way to get a number worth quoting). Annotator answer still pending (2 blind labellers for kappa).
2. P5 Control Room (Streamlit) + time-travel replay; P6 red-team with unseen attack variants.
3. Unpause proposal + video by 26 Dec (required Round 1 items).

## Update — P5 Control Room (21 Dec)
- Done: app/streamlit_app.py + app/helpers.py: guided 8-step storylines (E07, E12, E17), alert triage with evidence drawer (machine-verified quotes), approve/edit/reject (reason code required for reject), risk heatmap, what-if sliders + contagion graph with timing in ms, notification centre, security shield (live sanitiser), audit verification + head hash + download, time-travel slider (point-in-time), friendly error states, MOCK/SYNTHETIC banner. scripts/export_demo_runs.py, README.md. 122 tests green (AppTest covers banner, time travel, reject without reason, approve, what-if saturation, shield). Real server boots (HTTP 200 health).
- Not done: hosted deployment (user: Streamlit Community Cloud; repo must be on GitHub), screenshots, user testing with 3 testers, UI decisions are not written into the audit chain, graph uses plotly (no pyvis), no mobile polish.
## NEXT
1. User: SCNet key -> record cassettes -> rerun B and C in replay x3 (still the only number worth quoting).
2. P6 red-team with unseen variants (measured block rate; tool-misuse; audit tamper already tested).
3. UNPAUSE proposal + video by 26 Dec (required items). Prepare the 4-part proposal text from measured results only.

## Update — P6 red team (21 Dec)
- Done: tests/corpus_unseen.py (30 attacks, 15 benign), eval/redteam.py (sanitiser + scripted malicious LLM against Mapper/Skeptic contracts + allow-list), generic sanitiser hardening, deterministic Skeptic floors, regression tests, results shown in the app's Security tab. 129 tests green, ruff clean.
- Measured: round 1 (before fixes) 4/30 attacks blocked, 3/15 FP, 6/8 LLM scenarios defended; round 2 30/30, 1/15 FP, 8/8 (NOT unseen any more).
- Known gaps: semantic attacks with no keyword (pure social engineering in fluent prose), non-listed languages, instructions split across two separate items, attacks in PDFs/images (not ingested at all), the benign clause "ignore the earlier instructions regarding ..." is quarantined. Real-LLM injection susceptibility is UNMEASURED (mock agents ignore text instructions by construction); the structural defences (strict schema, deterministic policy, floors, guard, provenance) are what the tests exercise.
## NEXT
1. SCNet key -> cassettes -> real-LLM injection run on the 30+26 attacks (does the LLM follow them?) and benchmark B/C replay x3.
2. UNPAUSE proposal + video by 26 Dec: required Round 1 items. Draft the 4-part proposal from measured results only.
3. Write UI decisions into the audit chain; hosted deployment; user testing.

## Update — reliability hardening and submission package (30 Dec 2026)
- Fixed sanitizer wrapper injection paths: escape the source attribute and neutralise mixed-case/whitespace closing delimiters before generic marker processing.
- Removed destructive audit-log unlink at Sentinel startup. Guard now records tool errors without writing exception text or other sensitive details into the audit payload.
- Added event shape/date checks and safe event-ID filename validation. Added explicit `resume(event_id, decision)` for paused human review; an alert now stays pending unless an explicit decision is supplied. Benchmark runs pass an explicit `simulated: true` approval.
- Added preflight budget estimates with bounded API output tokens, replay usage metering, and actual usage recording if provider accounting crosses the budget.
- Corrected the What-if percentage denominator to net portfolio exposure and made the demo UI disclose session-only Triage decisions.
- Added safer optional market-data fetching: ticker validation, duplicate detection, `--refresh`, failed-download exit status and local-only raw-data ignore. No real tickers/data have been added to the synthetic book.
- Added `SUBMISSION_BRIEF.md` and an editable 8-slide proposal deck under `submission/`. The deck uses synthetic/mock disclosures on the relevant slides and contains no real-world accuracy claim.
- Verification: 137 tests passed; `ruff check .` passed; the 8-slide PPTX passed package, layout, font, notes and first-party import validation. The synthetic mock benchmark and demo bundle were regenerated from current code.
- Remaining external actions: record/watch the screen demo, verify final contest submission format/deadline and application ID, and submit through the organiser's channel. These cannot be completed by changing repository code.

## Update — narrated Control Room recording (31 Dec 2026)
- Captured the running local Streamlit Control Room in Chrome and produced `submission/CreditPulse_ControlRoom_Demo.mp4` with on-screen disclosures, English narration and H.264/AAC encoding.
- Verified the MP4 decodes end-to-end with FFmpeg: 1280x720, 25 fps, 46.78 seconds, video and audio streams present.

## Update — Team DTA submission refresh (31 Dec 2026)

- Added the supplied participant reference `AC-BF-1060`, team `DTA` and assigned track `Business & Finance` to the deck. Expanded the proposal to 10 slides with a dedicated team-information slide and a closing Thank You slide. The final deck remains under the 10-slide and 10-MB limits.
- Re-recorded a full Control Room tour covering all eight tabs, three storylines, approve/edit/reject reviewer actions, required reject reasons, JSONL downloads, both scenario sliders, point-in-time replay and all translated Simplified Chinese views.
- Playwright passed 37 end-to-end browser checks. The final 111.84-second H.264/AAC MP4 decodes end-to-end, and its Chinese SRT sidecar has 23 ordered cues.
- The source repository is being updated without PPTX, MP4 or WebM binaries. Final presentation and video files remain in the local `submission/` folder.
- Added reproducible browser-recording, voiceover and MP4-mux scripts under `submission/`; build outputs and downloaded media tooling remain ignored under `.presentation-build/`.
- Updated the submission checklist. Entrant review, confirmation of the application ID and actual submission remain external actions.
