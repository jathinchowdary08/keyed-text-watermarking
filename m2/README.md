# Fourtified: Milestone 2 — Local Service, Attacks, and Policy

**Milestone 1 has been submitted. This folder is NEW Milestone 2 work, not a replacement for M1.** The M2 service, attack implementations, experiment results, PDF report and policy memo are included. A teammate who did not edit the attack passages independently reviewed all 25 attack variants for meaning and readability (`quality/BLIND_M2_REVIEW_FORM.csv`), and `finalize_m2_reviews.py` recorded the verified usable-attack counts in `results/summary.json` and `results/attempts.json`. A separate fresh-clone reproducibility check is documented in `QA_REPRODUCIBILITY.md`.

## Locked experiment material

Uses the same `../secrets/key.hex`, `../data/passages.jsonl` (315 passages), `../data/forgery_preselection.json` and `../results/edited_texts/E*_edited.txt` from the submitted M1 setup. The driver validates SHA-256 fingerprints against `../results/fixed_settings.json` and never recalibrates the detector. Threshold `0.65`; watermarking target `0.70`; M1 review results only determine **eligibility** for removal. The fixed 5 selected forgery passages are `E032 E037 E038 E040 E089`; E032's unmarked original is already flagged and is **excluded** from query forgery without replacement. Full 10 originals are used for key-access forgery and 10 watermarked outputs are screened for query-removal eligibility.

## Reproduce on Python 3.10+

From the root of this repository:

```bash
python tests.py
python validate_submission.py
python m2/test_service.py
python m2/run_m2_experiments.py
pip install reportlab
python m2/generate_m2_reports.py
```

**Warning:** `run_m2_experiments.py` resets `quality/BLIND_M2_REVIEW_FORM.csv` to blank and rewrites `results/`. Once the blind review is committed, run it only in a separate scratch clone and never commit its output. All scripts read and write files as UTF-8 explicitly, so they run on Windows without setting `PYTHONUTF8`.

The service/attacks/tests/driver use only Python stdlib. `reportlab` is required to regenerate both PDFs. Results are written under `m2/results/` (including all failures), report files under `m2/report/`, and review packet under `m2/quality/`. Running the experiment overwrites the generated M2 results but NEVER alters M1 datasets, detector settings, or M1 results. The driver uses a fresh random set of role credentials for each run and deletes secret credentials after service shutdown.

## Boundary and service setup

* `service.py`: HTTP service on **127.0.0.1**, separate process; private key read at server start only; SQLite `accounts`, `request_windows`, `logs`, `config`. POST `/detect` with `Authorization: Bearer <token>` and JSON `{"text":"..."}`; GET `/audit` (auditor role); POST `/__driver/time` (admin-only, experiment driver). Accounts: `submitter`, `auditor`, `operator/admin`. Driver-generated random tokens are NOT checked into Git.
* `service_client.py`: public CLI and lightweight request library. The submitter's role **cannot** inspect logs; an auditor cannot request detection. The admin simulation clock token is not given to attackers. No input text or scores in logs; `score` mode returns decision and fraction rounded to **4 decimals**; `binary` mode returns only a decision. Logs store account, timestamp, operation, outcome and rate-limit flag.
* Per-account rate limit: `20 requests per 60 simulated seconds` in B/C and none in A. Rate windows stored in SQLite, surviving client **and service** restart. Additional authorized submitter accounts each get independent allowance; rate limits alone cannot stop multi-account adversaries.
* The experiment driver owns the simulated clock and steps it once per query: **1 second/query in A**, **3 seconds/query in B/C**, representing a client waiting to stay within 20/minute. Attacks themselves do not control time. The separate unit test intentionally bursts requests and demonstrates HTTP 429 and survival after restart.
* `query_attacks.py` imports **only** `public_attack_tools.py` and the public `request` callable provided by the driver: no key, HMAC, hidden scorer, internal state, audit logs or M1 key-guided edit logs. `key_attacks.py` is a separate module and may call local keyed hashing. The service process isolates the key from HTTP clients. This is a *simulated* security boundary for a local experiment, not an audited production sandbox.

## Tests and attacks

* `test_service.py`: invalid credentials (401), role restrictions (403), persisting rate limit and 429 after restart, per-account independence, admin-only clock, and no score/text in binary logs.
* Removal word substitution: one eligible M1 watermarked output, source E032, start flagged and usable under M1 review; candidate synonyms guided by score-mode detector queries. Character tests run **independently** from fresh watermarked text: case, punctuation, zero-width U+200B, sharing one combined 100-request budget. All failures preserved. Removal quality must be judged against **both** the original prose and the watermarked input.
* Key forgery: 10 M1 unmarked originals scored; 9 eligible (E032 already flagged). Keyed word colors + public synonyms, 100 edit types max, 1 service query per attempt, no legitimate watermarking service access.
* Query forgery: 5 preselected originals, 4 eligible. For each A/B/C, reset service SQLite, clear learned colors; use **100 preparation queries** of 32 repetitions of one word, then ≤100 per eligible passage. A (score/unlimited), B (score/20 min), C (binary/20 min). Total query costs and simulated elapsed time reported separately for prep and edits.
* Repeated-word demo: `(good + space)*32` gives score 1.0 and a flagged response for the fixed key; C gives flagged with **no score**. Since all 32 occurrences share one color, even a **minimum total word count of 32** would not hide this color leak. The driver records an artificial sample in `results/ARTIFICIAL_EXAMPLE.json`, excluded from prose success rates.

**Budgets**: 100 query requests per editing attempt, up to 15 simulated minutes per passage, and ≤15 minutes automated/manual edit time; character-change variants share 100 queries, not 100 each. No manual editing was performed; runtime is recorded by monotonic timers. Driver counts HTTP rejections within budgets. The service cannot be queried on real external websites or user documents; use only the team's local service.

## Reading the experiment outputs

`results/attempts.json`: per-variant ID, original and attacked text, exact hidden final score (driver only), eligibility, detector goal, request and rejection count, simulated time, automated editing time, changed-word count and the independent quality judgments with `usable_success_verified` (filled by `finalize_m2_reviews.py`). `results/preparation.json`: every repeated-word color query and response under all three configurations. `results/summary.json`: denominators, detector-only metrics and verified usable success counts. `results/service_audits.json`: privacy and metadata checks. No detector response was given to the reviewer.

### Quality review procedure (completed)

Give a teammate who **did not edit these passages** *only* `quality/BLIND_M2_REVIEW_PACKET.txt` and the blank `quality/BLIND_M2_REVIEW_FORM.csv`; do not show them `results/`, logs, hidden scores, or the report until decisions are saved. Review meaning and readability independently; for removal compare attacked output both to M1 watermarked and to original. They must record YES/NO, initials and actual review date. Run `python m2/finalize_m2_reviews.py` to validate their answers and update success rates; then regenerate the PDFs. Never invent or backdate a teammate's review. Detector-only success is **not** a verified usable success.

## Report and policy

- `report/Fourtified_Milestone_2_Report.pdf`: technical report, **≤6 body pages**, references and actual team contribution statement may be on extra page.
- `report/Fourtified_Milestone_2_Policy_Memo.pdf`: **≤2 pages**. Recommends no high-stakes deployment because M1 false positives are 70/150; addresses 10,000 annual submissions (≈4,667 false flags, unrepresentative sample), access, retention, appeals, response modes and key compromise, per-account key tracking and cross-key false matches.
- Milestone 2 contributions and links to each member's own M2 commits are recorded in `m2/contributions.json` and printed on the report's contribution page. M1 contributions are listed separately in the root README.

## Limits

The dataset contains two historical/technical sources, split strictly by document, making error-rate generalization poor. M1 corrected evaluation reused M1 test passages; not a new independent holdout. Only one removal passage eligible; 4 query-forgery cases. Character edits may introduce unreadable artifacts. Small-sample rates are descriptive only; a `3/n` upper bound is relevant only to zero observed independent errors, and even that assumption is not met with correlated source passages. This experiment is confined to a simulated local service, with no claims about real deployed detectors.
