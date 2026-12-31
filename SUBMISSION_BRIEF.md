# CreditPulse Sentinel: submission and demo brief

## One sentence

CreditPulse Sentinel is an explainable post-lending monitoring prototype that combines market and borrower signals, public-event review, supply-chain exposure simulation, and a human approval step.

## What the demo shows

The offline Control Room follows three fictional cases from the included synthetic dataset:

- **E07, silent distress:** an upbeat company message is checked against planted quantitative stress signals.
- **E12, false alarm:** an unverified forum claim is treated as weak evidence.
- **E17, supplier contagion:** a fictional supplier filing is propagated through the synthetic dependency graph into borrower exposure.

These are demonstrations of workflow and safeguards. The event labels were authored by the project designer, the entities and portfolio are fictional, and mock-mode agent reasoning uses keyword heuristics. The benchmark does not establish accuracy on real companies or live language-model performance.

## System flow

```mermaid
flowchart LR
    A[External event text] --> B[Sanitise and delimit]
    B --> C[Quantitative and materiality gate]
    C -->|relevant| D[Map entity to book and graph]
    D --> E[Cross-check claims and hard signals]
    E --> F[Deterministic exposure and covenant simulation]
    F --> G[Policy assigns L0 to L3]
    G --> H[Propose actions]
    H --> I[Human review for pushed alerts]
    C -->|not woken| J[Log gate decision]
```

The LLM-facing components can map entities and assess event text. They cannot choose severity or call tools outside their allow-list. The deterministic policy owns alert level; proposed actions require human review.

## Suggested 3-minute screen demo

1. Start with the Control Room and read the visible synthetic/mock disclosure.
2. In **Guided demo**, show E07 and explain that the system compares the upbeat text with the planted hard-signal packet before proposing an alert.
3. Switch to E12 and show how an unverified forum item remains weak evidence.
4. Switch to E17 and explain how the supplier-to-borrower graph feeds an illustrative exposure simulation.
5. Open **Security shield** and paste a prompt-injection example. Show that the text is quarantined and wrapped as untrusted data.
6. Open **Triage** to show that an alert is a recommendation and how a demo reviewer records a decision. The UI keeps that action in browser session state; the graph API has a separate `resume(event_id, decision)` method for a paused pipeline run. Close with **What-if** and state that all portfolio assumptions are synthetic.

Do not narrate mock benchmark scores as production performance. Do not show an API key, real customer data, or a claim that the simulator is a regulatory capital calculation.

## Run and verify

From the repository directory:

```powershell
python -m pip install -r requirements.txt
python -m pytest -q
ruff check .
streamlit run app/streamlit_app.py
```

The Control Room runs offline from `demo_data/`. No API key is needed. Live and record modes require a separately verified provider endpoint, model, pricing, and user-supplied `LLM_API_KEY`.

## Evidence and limits

- **Included:** synthetic events, hypothetical book and graph, seeded market/borrower series, deterministic simulator, policy, guard, hash-chained audit, demo app, tests, editable proposal deck, and narrated screen recording.
- **Demo boundary:** Triage decisions are session-only and downloadable. They do not resume a stored benchmark run or add a human decision to its audit file.
- **Not included:** a real public-company distress corpus, real portfolio data, validated production labels, an independently authored holdout set, or a measured live-model benchmark.
- **Data collection path:** official issuer disclosures can be researched through [HKEXnews Title Search](https://www.hkexnews.hk/search/titlesearch.xhtml). Public price collection through `yfinance` is an optional research path and requires a ticker list plus terms-of-use review. The project intentionally does not map fictional borrowers to real issuers.
- **Deployment:** the recorded video shows the local offline demo. A public deployment needs separate review of secrets, data rights, availability and whether the host can access all dependencies.

## Submission checklist

- [ ] Confirm current format and exact deadline on the organiser's official page.
- [ ] Add the entrant's actual application ID to the outgoing subject line.
- [ ] Watch `submission/CreditPulse_ControlRoom_Demo.mp4` from beginning to end. Confirm the captions, narration, synthetic/mock disclosure and transitions are suitable for the entry.
- [ ] Run tests and lint in the environment used for the final demo.
- [ ] Attach the proposal and video in the format requested by the organiser.
- [ ] Save the submitted message and receipt outside this repository.

The project files are a technical prototype and supporting material. They do not submit an entry or provide the entrant's application ID.
