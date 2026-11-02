# Keyed Text Watermarking — Milestone 1

Runnable, reproducible research package for Sections 1–4 of the supplied assignment. **This project does not build the Milestone 2 service or attacks.** The included key is an *experiment-only demonstration key*, never a production secret. The baseline evaluation results in `results/` are actual measured outputs; reviewer answers are **not fabricated**.

## Submission contents

- `detector.py`: Unicode normalization/tokenization, HMAC colors, per-occurrence scoring, strict `>` threshold, and empty-input errors.
- `watermarker.py`: deterministic, HMAC-guided, hand-curated one-word synonym substitutions. Edit log, changed-word counts, stopping rule.
- `data/passages.jsonl`: **315 distinct source passages**, unmarked originals kept. `data/forgery_preselection.json`: five fixed evaluation IDs, selected before scoring.
- `results/`: candidate thresholds; locked settings; 300 unmarked scores (150/150); 15 watermarked edits, word-level change logs and originals; 10 evaluation outcomes; grouped length results; repetition example; blind review kit and forms.
- `results_initial_v1/`: original evaluation, retained after a post-evaluation stop-rule bug fix. This prevents treating corrected results as a fresh holdout.
- `report/Milestone_1_Report.pdf`: report within the 6-page body limit, with references/contributions separate.
- `finalize_reviews.py`: requires independent reviewer YES/NO and recalculates usable output rate.
- `tests.py`: self-contained unit tests.
- `NOTICE_DATA_SOURCES.md`: source references and permissions.

## Quick start (Python 3.10+)

```bash
python tests.py
python validate_submission.py
python run_experiment.py
python detector.py --key-file secrets/key.hex --threshold 0.65 --text "An example document with readable prose."
```

Standard library implements the detector, watermarking, runner, and tests; **no pip packages** required to run these experiments. The *optional* `build_corpus.py` extraction script uses BeautifulSoup (`pip install beautifulsoup4`) and a local Go toolchain with the same Go specification file and Newton excerpt. **The 315 extracted passages are already saved**; you do not need to rebuild the corpus. `generate_report.py` needs `reportlab` (`pip install reportlab`); it finds Times New Roman on Windows, macOS, or Linux (falling back to built-in Times) and reads team names, course, repository link, and contributions from `team.json`.

`.gitattributes` keeps LF line endings on every operating system. This matters: `results/fixed_settings.json` locks the SHA-256 of `data/passages.jsonl`, and a CRLF checkout on Windows would otherwise make `validate_submission.py` and `run_experiment.py` report a changed corpus.

The key is read from `secrets/key.hex`. Reruns use the same 32-byte key and locked settings; delete neither. `results/fixed_settings.json` also stores the dataset and key fingerprints. **Do not substitute a new key or change the threshold after evaluation.** Never use this experiment key in a live product. To reproduce exactly, use the included local/private copy of the key; do not publish it in a public repository. The course repository should be private, or the key should be distributed separately to the instructor.

## Word processing

NFKC normalizes Unicode compatibility variants; `.casefold()` handles case; a Unicode character sequence containing letters/digits (excluding `_`) is a word; internal straight/curly apostrophes stay in the word; spaces, punctuation, hyphens and underscores separate words. `don't` is one word; `foo_bar` is two; fullwidth `Ｂｏｏｋ` becomes `book`; all word occurrences count. Text with no words raises `ValueError`. Threshold comparisons use `>` (equal means unflagged).

## Data provenance and split

**Calibration only**: *The Go Programming Language Specification*, Go Project, BSD-3-Clause; extracted from locally installed `/usr/local/go/doc/go_spec.html`, source link https://go.dev/ref/spec . **Evaluation only**: Isaac Newton, *Opticks* (1730), public-domain text as included with the Go toolchain (`/usr/local/go/src/testdata/Isaac.Newton-Opticks.txt`), traceable to the public-domain transcription https://www.gutenberg.org/ebooks/33504 . Source-document grouping is strictly respected: all excerpts from each source are kept within a single split. These are only **two documents** and one side is technical documentation while the other is historical prose; this is a strong distribution-shift and correlation limitation, prominently discussed in the report.

Allocation in **each** split: 60 short 30–99, 55 medium 100–199, 35 long 200–400 unmarked passages; calibration also has five 100–200 word watermark passages, evaluation has ten. All original texts remain in `data/passages.jsonl`. Passage IDs never repeat; text excerpts consume non-overlapping source segments. The ten evaluation watermark originals are also retained, and the five future query-forgery cases were randomly selected (seed 4315) before scores.

`build_corpus.py` was used once to extract passages by prose paragraph/sentence aggregation. **Do not re-extract** using a different source version and claim identical results. Source passages are not representative of essays, online writing, or modern AI-generated text.

## Calibration and evaluation

- Exactly one random 32-byte key was generated before scoring; not selected for performance.
- Practice using five calibration passages; score 150 calibration unmarked passages; candidate cutoffs: 0.55, 0.60, 0.65.
- Fixed choice: lowest calibration unmarked flag count, then lowest calibration watermark miss count, then highest cutoff; chooses **threshold 0.65**.
- Fixed target **0.70** (strictly higher); stop at target, 150 edited word *types*, or 15 minutes, keeping the best output. Some passages have no eligible green synonym; those failed attempts are retained.
- Evaluation: 150 unmarked, 10 watermarking attempts. Results appear in `results/summary.json`, `results/watermark_attempts.csv`, and `results/unmarked_all_scores.csv`.
- Initial v1 erroneously edited a passage that had already crossed the watermarking target, E032. Original complete run is in `results_initial_v1/`. Corrected v2 stops immediately if already at target; **the same evaluation texts were re-used**. The corrected v2 numbers should not be advertised as a new independent test.

## The required independent blinded quality review **must be done by your team**

1. Ask a person who did **not** edit the passages to review `results/BLIND_REVIEW_PACKET.txt`. Do not give them the scores, decisions, change logs, target, or threshold before judgments are recorded.
2. Reviewer records `yes` or `no` for `meaning_preserved_yes_no` and `readable_yes_no` for **all 15** rows of `results/BLIND_REVIEW_FORM.csv`, plus initials, notes, and date. No blank cells.
3. Run `python finalize_reviews.py`, then `python generate_report.py`. It updates usable watermark success numbers only after complete review. If the reviewer cannot perform independent checks, report quality as **pending**; do **not** misrepresent a machine-generated rating as a teammate review.
4. When rerunning `run_experiment.py`, the completed review form is preserved, but the `summary.json` is regenerated with pending usable rates until `finalize_reviews.py` is rerun.

Automated rewriting time is captured with `time.monotonic()`, with **zero manual editing minutes**, and the edit script counts changed word positions with `difflib.SequenceMatcher` on normalized tokens. The reviewer may know the project's purpose and guess the target, producing expectation bias even without seeing actual detector scores; mention this in the write-up.

## Grading checklist / submission

- [x] Detector, normalization, HMAC, counts, strict threshold, explicit empty-input error.
- [x] Exactly 300+15 distinct extracted passages; 150/150 and 5/10; each source entirely within one set.
- [x] 5/10 preselected IDs before any score; 1 fixed key and settings.
- [x] Calibration candidate table, 10 evaluation edit attempts and all failures preserved.
- [x] FP, detection, length-group counts, repetition, 3/n guidance, annual false-flag calculation.
- [x] Six-cell attack matrix, access assumptions, independent review and signature/context discussion.
- [x] Dataset references and run instructions, reference list, report draft, editable source.
- [ ] **Team member blinded quality checks (15)** and verified usable success rate.
- [ ] **Team's real contribution statement** with names, actual tasks, and links to their genuine commits.
- [ ] Shared course repository and actual link; instructor submission (no classroom portal link supplied).

Before submitting, finish the three unchecked boxes. If single-person work is permitted, ask the instructor how to fulfill the explicit *teammate who did not edit* review condition; do not invent a reviewer. No claim is made that these files have been uploaded or submitted anywhere.

## Team and contribution statement

Fill this table with genuine information (it is required in the README by the assignment), and put the same details in `team.json` so `generate_report.py` prints them on the report's contribution page. Commit links have the form `https://github.com/<owner>/<repo>/commit/<sha>`.

| Team member (full name) | Work personally completed and checked | Commit link(s) |
|---|---|---|
| [Member 1] | [Tasks, files reviewed or changed] | [Commit URL] |
| [Member 2] | [Tasks, files reviewed or changed] | [Commit URL] |
| [Member 3] | [Tasks, files reviewed or changed] | [Commit URL] |
| [Member 4] | [Tasks, files reviewed or changed] | [Commit URL] |

The initial implementation package and report draft were prepared with AI assistance; each member is responsible for reviewing, testing, and accurately describing their own work.

## GitHub (private recommended)

```bash
git init
git add .
git add -f secrets/key.hex   # ONLY for a private repository; demonstration key needed to reproduce results
git commit -m "Milestone 1 implementation, datasets, results and report"
git branch -M main
git remote add origin <PRIVATE_REPOSITORY_URL>
git push -u origin main
```

If your course instructor requires reproduction of the exact scores from a fresh clone, share the *demonstration key* in the authorized private repository with `git add -f secrets/key.hex` **only after confirming that repository is private**, or deliver it privately as an attachment. A public repository containing the key would destroy the secret-key threat assumptions. Every person must make real commits for the contribution links to be valid; do not fabricate team contributions.
