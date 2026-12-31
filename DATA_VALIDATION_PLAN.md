# Data and validation plan

## What the current prototype uses

The offline demo does not fine-tune or train a language model. Mock agents are keyword heuristics. The detector series, issuer events, loans and supply graph are synthetic. Their purpose is to test workflow wiring, safety boundaries and reproducibility, not real-world credit detection.

## Data needed for a real shadow pilot

| Data | Minimum fields | Source and controls |
|---|---|---|
| Public event evidence | Issuer ID, event category, original URL, publication timestamp, retrieved timestamp, source text or hash | Search official issuer announcements through [HKEXnews Title Search](https://www.hkexnews.hk/search/titlesearch.xhtml). Preserve timestamps and check source terms before storing or redistributing full documents. |
| Market context | Verified issuer ticker, dated OHLCV or other approved market feature, source and adjustment policy | Use a licensed feed. The optional `yfinance` collector is unofficial and is not bundled with downloaded data. Do not use it as a validated or redistribution-cleared source. |
| Credit exposure | Pseudonymous facility and borrower IDs, EAD/undrawn amount, collateral type and value, covenant terms/headroom, approved dependency links | Requires the lender's written approval, purpose limitation, anonymisation, access control and retention policy. No public dataset can replace these private portfolio facts. |
| Expert labels | Event materiality, evidence quality, severity, first detectable date, reviewer rationale and disagreement resolution | At least two qualified reviewers use a written rubric; keep disagreements and adjudications. Do not train and evaluate on the same issuer/time period. |

## Reproducible evaluation

1. Freeze the data snapshot and record source URLs, timestamps, hashes, rights and transformation code.
2. Define the alert target and the cost of missed critical events with the pilot owner before tuning thresholds.
3. Split by both issuer and time. Keep a sealed holdout set and block post-event information from entering pre-event features.
4. Compare the existing deterministic baseline with analyst triage and simple statistical baselines before testing any LLM. Report recall for critical events, false alerts per borrower-month, lead time, evidence traceability, median review time and cost.
5. Run in shadow mode first. Require reviewer disposition for every pushed case; do not write model recommendations into lending decisions.

## Compute

The current demo and deterministic baseline run on CPU and need no compute voucher. The attached SCNet.AI participant guide describes a US$1 campaign fee in exchange for a compute voucher, so that offer is discounted compute, not free compute. Do not upload identifiable customer or credit data to a public notebook or unapproved hosted model.

## Current limits

- 25 designer-authored events are too small and biased for production claims or language-model training.
- Public announcements and prices can support event context, but not exposure, covenant, collateral or repayment validation.
- The proposed pilot thresholds in the deck are targets to agree with a sponsor; they are not measured results.
