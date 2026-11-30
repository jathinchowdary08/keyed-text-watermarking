# Keyed Text Watermarking — Milestone 1 (Team Fourtified)

Milestone 1 of the Keyed Text Watermarking project: the detector, the calibration and evaluation experiments, the blind quality review, and the threat model. The Milestone 2 service and attacks are not part of this milestone. The key in `secrets/key.hex` is an experiment-only demonstration key, never a production secret. All results in `results/` are measured outputs.

## Team

Team name: **Fourtified**  
Course: Data Security and Privacy

| Name | KSU ID | KSU email |
|---|---|---|
| Jathin Chava | 811355550 | jchava1@kent.edu |
| Chandana Reddy Yeduri | 811350129 | cyeduri@kent.edu |
| Harshitha Sadineni | 811317183 | hsadinen@kent.edu |
| Vijaya Durga Kilaru | 811373345 | vkilaru@kent.edu |

## Repository contents

- `detector.py`: Unicode normalization and tokenization, HMAC colours, per-occurrence scoring, strict `>` threshold, and an explicit error for input with no words.
- `watermarker.py`: deterministic, HMAC-guided, hand-built one-word synonym substitutions, with edit log, changed-word counts, and stopping rule.
- `run_experiment.py`: calibration, threshold selection, and evaluation with one locked key and fixed settings.
- `finalize_reviews.py`: reads the blind review form and computes usable outputs and the usable watermarking success rate.
- `generate_report.py`: builds `report/Fourtified_Milestone_1_Report.pdf` from the results and `team.json`.
- `tests.py`: unit tests. `validate_submission.py`: dataset and results integrity checks.
- `data/passages.jsonl`: **315 distinct source passages** (unmarked originals kept). `data/forgery_preselection.json`: the five evaluation passages selected for query-access forgery before scoring.
- `results/`: candidate thresholds, locked settings, 300 unmarked scores (150/150), all 15 watermarking attempts with original and edited texts and change logs, length-group results, the repetition example, the blind review packet and completed form, and verified quality results.
- `results_initial_v1/`: the original evaluation run, kept after a post-evaluation stopping-rule fix (see below).
- `report/Fourtified_Milestone_1_Report.pdf`: the report (6-page body; references and contributions on page 7).
- `NOTICE_DATA_SOURCES.md`: source references and licences.

## Quick start (Python 3.10+)

```bash
python tests.py
python validate_submission.py
python run_experiment.py
python detector.py --key-file secrets/key.hex --threshold 0.65 --text "An example document with readable prose."
```

The detector, watermarking, experiment runner, and tests use only the Python standard library. `generate_report.py` needs `reportlab` (`pip install reportlab`); it uses Times New Roman on Windows, macOS, or Linux (falling back to built-in Times) and reads team names, course, repository link, and contributions from `team.json`. The optional `build_corpus.py` extraction script uses BeautifulSoup (`pip install beautifulsoup4`) and a local Go toolchain; **the 315 extracted passages are already saved**, so the corpus does not need to be rebuilt.

`.gitattributes` keeps LF line endings on every operating system. This matters: `results/fixed_settings.json` locks the SHA-256 of `data/passages.jsonl`, and a CRLF checkout on Windows would otherwise make `validate_submission.py` and `run_experiment.py` report a changed corpus.

The key is read from `secrets/key.hex`. Reruns use the same 32-byte key and locked settings; `results/fixed_settings.json` stores the dataset and key fingerprints. **Do not substitute a new key or change the threshold after evaluation.** The key is included because this repository is private; do not publish it.

## Word processing

NFKC normalizes Unicode compatibility variants; `.casefold()` handles case; a run of Unicode letters or digits (excluding `_`) is a word; internal straight or curly apostrophes stay in the word; spaces, punctuation, hyphens, and underscores separate words. `don't` is one word; `foo_bar` is two; fullwidth `Ｂｏｏｋ` becomes `book`; every word occurrence counts. Text with no words raises `ValueError`. Threshold comparisons use `>` (a score equal to the threshold is not flagged).

## Data provenance and split

**Calibration only**: *The Go Programming Language Specification*, Go Project, BSD-3-Clause; extracted from `go_spec.html` as distributed with Go, source https://go.dev/ref/spec . **Evaluation only**: Isaac Newton, *Opticks* (1730), public-domain text as distributed with the Go toolchain test data, traceable to https://www.gutenberg.org/ebooks/33504 . All excerpts from each source are kept within a single split. There are only **two source documents**, one technical documentation and one historical prose; this distribution shift and within-source correlation are discussed in the report.

Allocation in **each** split: 60 short (30–99 words), 55 medium (100–199), and 35 long (200–400) unmarked passages; calibration also has five 100–200 word watermarking passages and evaluation has ten. All original texts remain in `data/passages.jsonl`. Passage IDs never repeat, and excerpts come from non-overlapping source segments. The five query-forgery cases were randomly selected (seed 4315) before any scores were computed.

`build_corpus.py` was used once to extract passages by paragraph and sentence aggregation. Re-extracting from a different source version would not reproduce the same passages. The passages are not representative of student essays or other modern writing.

## Calibration and evaluation

- Exactly one random 32-byte key was generated before scoring; it was not selected for performance.
- Calibration: 150 unmarked passages scored and five watermarking passages practised; candidate thresholds 0.55, 0.60, 0.65.
- Selection rule: fewest flagged calibration unmarked passages, then fewest missed calibration watermarking outputs, then the highest threshold; this chose **threshold 0.65**.
- Fixed target **0.70** (strictly above the threshold); stop at the target, after 150 edited word types, or after 15 minutes, keeping the best output. Attempts with no eligible green synonym are kept as failures.
- Evaluation: 150 unmarked passages and 10 watermarking attempts. Results are in `results/summary.json`, `results/watermark_attempts.csv`, and `results/unmarked_all_scores.csv`.
- The initial run edited E032 even though it had already reached the target. That complete run is preserved in `results_initial_v1/`. The corrected run stops immediately when the target is already met; it reused the same evaluation texts, so it is not a new independent test.

## Blind quality review

A team member who did not edit the passages (Chandana Reddy Yeduri, initials CRY) reviewed all 15 original and edited pairs in `results/BLIND_REVIEW_PACKET.txt` without seeing scores, detector decisions, change logs, or whether the target was reached, and recorded `yes` or `no` for meaning preserved and for readability in `results/BLIND_REVIEW_FORM.csv`. `finalize_reviews.py` then computed usable outputs (both answers yes) and the usable watermarking success rate (usable and flagged), writing `results/VERIFIED_quality_results.csv`; `generate_report.py` rebuilt the report. Result: 6 of 10 evaluation outputs were usable, and the usable watermarking success rate was 1/10 (E032, which was not edited). If `run_experiment.py` is rerun, `summary.json` is regenerated with pending usable rates; run `finalize_reviews.py` again afterwards.

Editing was fully automated (rewriting time measured with `time.monotonic()`, zero manual editing minutes). Changed words are counted by aligning normalized tokens with `difflib.SequenceMatcher`. Because the reviewer knew the purpose of the project, expectation bias is possible even without seeing scores; the report discusses this.

## Team and contribution statement

Each member's work and the commits that contain it. The same details are in `team.json`, from which `generate_report.py` prints the report's contribution page.

| Team member (full name) | Work completed | Commit link(s) |
|---|---|---|
| Jathin Chava | Set up the private repository and added the initial project code, data and results; coordinated the blind review; wrote the analysis of the quality-review results in Section 10 of the report; updated the README, the report title page and the contribution statement. | [1e4c80a](https://github.com/jathinchowdary08/keyed-text-watermarking/commit/1e4c80a), [10ee5fe](https://github.com/jathinchowdary08/keyed-text-watermarking/commit/10ee5fe) |
| Chandana Reddy Yeduri | Performed the blind quality review of all 15 edited passages (meaning and readability) and committed the review form. | [54f5ef1](https://github.com/jathinchowdary08/keyed-text-watermarking/commit/54f5ef1) |
| Harshitha Sadineni | Checked that the project runs from a fresh clone (tests, validator, report generation), finalized the blind-review results, and added tokenizer tests for apostrophes, zero-width characters and the exact threshold. | [4d355d5](https://github.com/jathinchowdary08/keyed-text-watermarking/commit/4d355d5), [87618c3](https://github.com/jathinchowdary08/keyed-text-watermarking/commit/87618c3) |
| Vijaya Durga Kilaru | Rewrote Section 13 of the report (design questions: key distribution, context dependence and digital signatures) and regenerated the report. | [954c1bf](https://github.com/jathinchowdary08/keyed-text-watermarking/commit/954c1bf) |

## Reproducing from a fresh clone

```bash
git clone https://github.com/jathinchowdary08/keyed-text-watermarking.git
cd keyed-text-watermarking
pip install reportlab
python tests.py
python validate_submission.py
python generate_report.py
```

## Milestone 2 — Local detector service, attacks and deployment policy

Milestone 1 was submitted separately. Milestone 2 code, documented
local experiments, review artifacts, and reports are in [m2/](m2/README.md).

From the repository root, with Python 3.10+:

    python tests.py
    python validate_submission.py
    python m2/test_service.py
    python -m pip install reportlab
    python m2/generate_m2_reports.py

The experiment driver is `python m2/run_m2_experiments.py`;
run it only in a separate scratch clone, because it replaces M2
experiment results and the BLIND review form.

Final PDFs: m2/report/Fourtified_Milestone_2_Report.pdf and
m2/report/Fourtified_Milestone_2_Policy_Memo.pdf.

See m2/contributions.json and the report contribution page for
Milestone 2 team contributions and GitHub commit links.
