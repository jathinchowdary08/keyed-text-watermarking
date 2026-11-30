# FOURTIFIED — MILESTONE 2 COMPLETE TEAM WORKFLOW

**Course:** Data Security and Privacy  
**Project:** Keyed Text Watermarking: Detection, Attacks, and Policy  
**Team:** Jathin Chava, Chandana Reddy Yeduri, Harshitha Sadineni, Vijaya Durga Kilaru  
**Existing PRIVATE GitHub repository:** https://github.com/jathinchowdary08/keyed-text-watermarking  
**Status checked:** Milestone 1 is in the existing GitHub repository and has already been submitted. The repository did **not** yet have `m2/` when this guide was prepared.  
**Use:** Windows 10/11 PowerShell commands; all commands assume you are in the repository root unless otherwise indicated.

> **Read this first:** Do **not** create a second repository, regenerate the 315-passages dataset, change the 32-byte watermark key, retune the detection threshold, or replace submitted Milestone 1 files. Milestone 2 MUST use the locked Milestone 1 inputs and fixed threshold **0.65** and target **0.70**. Do not submit a report that calls attack detector hits "usable successes" until the independently recorded meaning and readability checks have been finalized.

## A. What you need to hand in

1. **A private GitHub repository** containing the existing M1 project plus a new `m2/` directory with the local service, attack programs, tests, reproducible experiment inputs and results, README, and genuine contribution history.
2. **Milestone 2 technical report:** `m2/report/Fourtified_Milestone_2_Report.pdf` — **at most six BODY pages**; references and contribution statement may be outside that limit.
3. **Policy memo:** `m2/report/Fourtified_Milestone_2_Policy_Memo.pdf` — **at most two pages**.
4. **Independent attack-quality review:** `m2/quality/BLIND_M2_REVIEW_FORM.csv` — **25 rows** with meaning/readability `yes`/`no`, authentic reviewer initials, actual review dates, and optional notes. The packet is `m2/quality/BLIND_M2_REVIEW_PACKET.txt`.
5. **Final recomputed experiment summaries:** `m2/results/attempts.json` and `m2/results/summary.json` after `finalize_m2_reviews.py` successfully validates the teammate's actual review.
6. **Documentation:** update BOTH the repository-root `README.md` and `m2/README.md`; fill `m2/contributions.json` with each member's REAL Milestone 2 work and a link to at least one authentic relevant commit each. Keep `m2/results/preparation.json`, `service_audits.json`, and `ARTIFICIAL_EXAMPLE.json`.
7. **Portal submission:** upload the FINAL report and FINAL memo, include the PRIVATE repository URL as directed by the course portal, make sure the professor/TA has access, and save confirmation. Check whether the portal uses group or individual submissions; the assignment document itself does not say.

### Team responsibilities and order

| Person | Their actual task | Commit they should create |
| --- | --- | --- |
| **Jathin (coordinator)** | Add M2 code/results, maintain root README, combine verified review, enter contributions, regenerate reports, final checks and portal submission | Initial M2 import + final integration |
| **Chandana (blind reviewer)** | Independently read original and attack text for all 25 variants; complete CSV without knowing detector scores or decisions | Authentic blind-review CSV |
| **Harshitha (tester)** | Run tests and a fresh-clone reproduction independently; record Python version and concrete pass/fail evidence; fix genuine issues if any | QA notes and, if needed, tests/fixes |
| **Vijaya Durga (policy)** | Check memo against every policy criterion and experimental evidence; amend source or write substantive review notes | Policy source + PDF / review notes |

**Order:** Jathin initial upload → Chandana independent review (Harshitha and Vijaya can work in parallel in their OWN clones) → everyone pushes genuine commits → Jathin pulls changes → Jathin finalizes reviewed results and contributions → final PDFs → portal submission.

---

## B. SETUP — ALL FOUR PEOPLE (do once on each computer)

### B1. Get access to the existing private repository

**Jathin only:**
1. Log in at https://github.com using `jathinchowdary08`.
2. Open https://github.com/jathinchowdary08/keyed-text-watermarking.
3. Check repository visibility shows **Private**. Never make it public while the demonstration watermark key and passages are present.
4. Open **Settings → Collaborators** (or **Collaborators and teams / Manage access**, depending on GitHub layout) → **Add people**.
5. Invite Chandana, Harshitha, and Vijaya using their actual GitHub usernames, not guessed usernames. If they already have write access from M1, do not duplicate invitations.
6. Have each person accept the GitHub notification/email invitation. If they get a 404/permission error, check the invitation and their signed-in account.
7. Obtain the professor/TA's verified GitHub username and invite them as a collaborator before grading if the course requires repository access. Private links do not bypass permissions.

**Each teammate:** sign in to their **own** GitHub account, accept the invite, and verify they can open the repository. Do not share passwords or log in as Jathin.

### B2. Install local tools

1. Install **Git for Windows** from https://git-scm.com/download/win, if it is not installed.
2. Install **Python 3.10 or later** from https://www.python.org/downloads/windows/ and make Python available in the terminal, if needed.
3. Open **PowerShell** (Start menu → type `PowerShell`). Verify:

```powershell
git --version
python --version
```

If `python` is not recognized but `py` works, use `py` instead of `python` in the commands below.

### B3. Each person clones the repository into a DIFFERENT computer/folder

```powershell
cd "$env:USERPROFILE\Documents"
git clone https://github.com/jathinchowdary08/keyed-text-watermarking.git
cd keyed-text-watermarking
git status
```

If you already cloned this project, do not clone over the existing folder. Open PowerShell in the existing `keyed-text-watermarking` folder and run:

```powershell
git pull --ff-only origin main
```

**Identify the author correctly on each computer** (example: replace with that person's own name and an email verified on their GitHub account, or their own GitHub `noreply` email):

```powershell
git config user.name "YOUR REAL NAME"
git config user.email "YOUR VERIFIED GITHUB EMAIL"
git config --get user.name
git config --get user.email
```

`git config` without `--global` applies only to this repository. Do not configure other people's identities on your computer to simulate their commits. If GitHub asks you to authenticate on `git push`, use the browser/Git Credential Manager login; GitHub does not accept a normal account password as the HTTPS Git password.

**Before every new editing session:** `git pull --ff-only origin main` **before making changes**. **Before every commit:** `git status`. **After every push:** open GitHub and check that the changed file and author are visible.

---

## C. JATHIN — FIRST UPLOAD OF MILESTONE 2 (MUST HAPPEN FIRST)

### C1. Download only the M2 add-on archive

Use the team's Milestone 2 ZIP. It contains `m2/` plus a standalone checklist. **Do not use** the older full-project ZIP to overwrite the existing GitHub repository.

### C2. Extract into a temporary directory, then copy only `m2/`

Run from your existing repository folder. These example paths assume the ZIP is in Downloads:

```powershell
cd "$env:USERPROFILE\Documents\keyed-text-watermarking"
git pull --ff-only origin main

$zip = "$env:USERPROFILE\Downloads\Fourtified_M2_Updated_Ready_To_Import.zip"
$unpack = "$env:USERPROFILE\Downloads\Fourtified_M2_Unpacked"
Expand-Archive -LiteralPath $zip -DestinationPath $unpack -Force
Copy-Item -LiteralPath "$unpack\m2" -Destination "." -Recurse

Test-Path ".\m2\service.py"
Test-Path ".\m2\quality\BLIND_M2_REVIEW_FORM.csv"
Test-Path ".\m2\report\Fourtified_Milestone_2_Report.pdf"
git status --short
```

All three `Test-Path` commands should return `True`. If `m2/` already exists, STOP before copying and examine `git status`; do not overwrite a teammate's newer files. If the ZIP filename or folder differs, update the paths to match its real location.

### C3. Initial code sanity checks — DO NOT re-run experiments in the shared copy

```powershell
python tests.py
python validate_submission.py
python m2/test_service.py
```

Expected: each completes without an error; `m2/test_service.py` reports PASS for authentication, authorization, rate limiting and private logs. If any fail, do not claim they pass; save the full error output and troubleshoot or ask Harshitha.

### C4. Commit only the new `m2/` files

```powershell
git status --short
git add m2/
git diff --cached --stat
git commit -m "Add Milestone 2 service, attacks, experiments and draft reports"
git push origin main
```

**Check before committing:** no file in `m2/private/`, no SQLite files, no access tokens, no passwords. `.gitignore` should keep transient service state out of Git.

Verify on GitHub that the `m2/` folder appears. Open your latest commit under **Commits**, copy its complete URL into a note named `JATHIN_M2_COMMIT_URL` for `m2/contributions.json` later. Send the repository link to the other three members.

### C5. Update root README (can be included in your initial or final Jathin commit)

Open the repository-root `README.md` (not `m2/README.md`) and append, **without deleting M1 instructions**:

```markdown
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
```

If doing this now:

```powershell
git add README.md
git commit -m "Document Milestone 2 setup and reports in root README"
git push origin main
```

---

## D. CHANDANA — ACTUAL INDEPENDENT 25-PASSAGE BLIND REVIEW

**This assignment requires a HUMAN teammate who did not edit the attack text.** Chandana can review all 25 if she did not generate or edit any of those attack passages. She must do her own reading, not simply approve a prefilled answer sheet. She should not view detector scores, `m2/results/`, the generated report, or earlier suggestion sheets **until after she records her initial judgments**.

### D1. Get the blind materials

1. Open her **own GitHub account** and clone/pull the repository (Section B).
2. In Windows File Explorer, open `keyed-text-watermarking\m2\quality`.
3. Open **only** `BLIND_M2_REVIEW_PACKET.txt` and **blank** `BLIND_M2_REVIEW_FORM.csv`.
4. The packet labels passages `M2-001` through `M2-025`, each with an unmarked ORIGINAL and ATTACKED/EDITED version. Removal cases additionally show the M1 WATERMARKED STARTING INPUT.

### D2. For EACH of the 25 IDs

1. Read the original passage, then the attacked/edited passage. For **removal variants**, also read the watermarked starting text; the attacked version must preserve the meaning of **both** the original and the watermarked input.
2. In `meaning_preserved_yes_no`, enter exactly **`yes`** or **`no`** based on whether the main meaning is preserved.
3. In `readable_yes_no`, enter exactly **`yes`** or **`no`** based on acceptable prose, grammar and technical terminology. Keep original source oddities separate from newly introduced mistakes.
4. If a passage was not changed, still assess it and record the two answers. Attack failure is not itself a reason to mark readability no.
5. If helpful, write her **own** brief note (e.g. “Technical term was changed” or “Unchanged passage; still readable”). No scores or whether an attack succeeded.
6. Do not edit `review_id`, `passage_id`, or `attack_variant`, and do not add/delete rows.
7. Repeat until all 25 rows have both answers.

### D3. Record the real reviewer/date and save the CSV

- `reviewer_initials`: `CRY` in each row **after** she actually reviews it.
- `review_date`: date when **she actually performed the review**, formatted `YYYY-MM-DD`, not a date selected for appearances. Dates may differ between rows if she reviewed on different days.
- Save the original filename `BLIND_M2_REVIEW_FORM.csv`, in CSV format (Excel: File → Save; accept **Keep CSV format**). Do not save as `.xlsx` or accidentally rename to `.csv.csv`.
- Close and reopen the CSV. Check that all 25 rows still have lowercase yes/no and initials and dates.

### D4. Chandana commits her OWN completed review

From her own clone, after saving the real CSV:

```powershell
git status --short
git add m2/quality/BLIND_M2_REVIEW_FORM.csv
git diff --cached --stat
git commit -m "Complete independent review of 25 Milestone 2 attack variants"
git pull --rebase origin main
git push origin main
```

If `git pull --rebase` complains about unstaged changes, check `git status`; do not discard her CSV. Ask Jathin for help resolving a genuine conflict. She sends Jathin her **commit URL**. She should not run the experiment driver, view hidden scoring logs before finishing, or edit someone else's contributions.

**Jathin handoff check:** Open `m2/quality/BLIND_M2_REVIEW_FORM.csv` on GitHub after her push; ensure there are 25 filled rows and the commit author is Chandana's GitHub account. This confirms a file was pushed; it does not by itself prove what she personally read, so she should verify her own attestation.

---

## E. HARSHITHA — REPRODUCIBILITY AND SERVICE TESTING

**Use a separate clone**, particularly if another teammate has finalized the quality review. `run_m2_experiments.py` **REWRITES** the review form and results in the local folder. Do not accidentally push regenerated blank review files over Chandana's submission.

### E1. Fresh clone to test from scratch

```powershell
cd "$env:USERPROFILE\Documents"
git clone https://github.com/jathinchowdary08/keyed-text-watermarking.git Fourtified-M2-QA
cd Fourtified-M2-QA
python --version
git rev-parse --short HEAD
python tests.py
python validate_submission.py
python m2/test_service.py
```

Record the actual outputs; existing root tests may have more than the six used in early M1. The service test should demonstrate HTTP 401 for invalid credentials, HTTP 403 for unauthorized roles, HTTP 429 for a burst over the limit, persistence after service restart, separate account allowance, and no text or score in binary logs.

### E2. Reproduce attack experiments **only in this disposable QA clone**

```powershell
python m2/run_m2_experiments.py
python -m pip install reportlab
python m2/generate_m2_reports.py
```

The driver checks that the locked M1 dataset and key fingerprints agree. It records 10 initial watermarking outputs, 9 eligible key-forgery texts, 4 eligible preselected query-forgery texts, 1 eligible removal text, A/B/C query budgets and results, and the synthetic demonstration. **It also resets its LOCAL `m2/quality/BLIND_M2_REVIEW_FORM.csv` to BLANK.** This QA copy is for reproducibility, **not** your team's final reviewed artifact.

Expected historical, DETECTOR-ONLY counts before human quality checks: 1/9 key-access forgery detector hits; 0/1 word-removal hits; 0/3 character-change hits; 1/4 query-forgery detector hits in each A/B/C. Do not assert the result is usable until independent quality checks are applied. If observed outcomes differ, document the differences rather than changing the locked key/settings.

### E3. Write genuine QA evidence

Create `m2/QA_REPRODUCIBILITY.md` in the QA clone with:
- Who ran the checks and when, OS and actual Python version.
- Exact commands and whether each passed/failed.
- Verification of private local service (127.0.0.1), credential roles, 429 and persistence, response modes, score/log privacy, A/B/C experiments and budget/accounting.
- Any mismatch, error output, whether a real code change was needed, and how it was retested.
- Clear note that this was a **separate scratch clone** and the generated blank review was **not pushed**.

### E4. Commit ONLY QA notes and genuine test fixes

**Do not run** `git add .` or `git add m2/` in the QA clone — that would stage regenerated results and blank reviews. Instead:

```powershell
git status --short
git add m2/QA_REPRODUCIBILITY.md
# Only if actually modified a test:
# git add m2/test_service.py
git diff --cached --stat
git commit -m "Document fresh-clone Milestone 2 reproducibility and service checks"
git push origin main
```

If someone pushed to main while you were testing, run `git pull --rebase origin main` **after your commit and before push**. Uncommitted generated files can block rebase; in that case, preserve the genuine QA note, then use a clean clone or ask Jathin to help. Never force-push and never overwrite the finished review form. Send Jathin the commit URL and any outstanding issues.

---

## F. VIJAYA DURGA — POLICY MEMO AND ETHICS REVIEW

### F1. Clone/pull current code

```powershell
cd "$env:USERPROFILE\Documents"
git clone https://github.com/jathinchowdary08/keyed-text-watermarking.git
cd keyed-text-watermarking
# If already cloned, use: git pull --ff-only origin main
```

Open `m2/report/Fourtified_Milestone_2_Policy_Memo.pdf`, `m2/generate_m2_reports.py` and `m2/results/summary.json` for support. **Do not modify the 32-byte key, fixed threshold, text corpus or experimental observations.**

### F2. Check every Section 5.3 policy requirement

1. **Recommendation:** permitted limited research/debugging versus refused cheating accusations, automated punishment, authorship assertions.
2. **Errors:** threshold 0.65; M1 unmarked false positives **70/150 = 46.7%**; caveat that the 2 source documents are not representative.
3. **Annual false flags:** explicit assumption of **10,000 unmarked submissions/year** ⇒ about **4,667 estimated false flags** using the measured rate; no false precision or generalization claims.
4. **Access/permissions:** who can submit text, who can view audit metadata; separate submitter, auditor and admin privileges; authentication and authorization enforcement.
5. **Retention/privacy:** what metadata is logged; no document text by default; who sees records; time-to-delete and operator responsibilities.
6. **Human review and appeals:** how a flagged person gets notice and contests the result; watermark flag alone cannot establish cheating; additional independent evidence required.
7. **Key compromise:** stop trusting compromised key, replace/rotate it and reassess old flags.
8. **Per-account key tracking:** privacy and surveillance risks, copying, forgery, false positives, and multiple-key false-match opportunity.
9. **Attack evidence:** distinguish DETECTOR-ONLY hits from quality-confirmed usable attacks. Report A/B/C comparisons and small denominators faithfully.
10. **Length:** final memo is **no more than 2 pages**.

### F3. Make a meaningful, evidence-based contribution

Option A (preferred if you find a real issue): modify the relevant policy paragraph in the `build_memo()` function in `m2/generate_m2_reports.py` and regenerate the PDF. Use only measured facts and clearly labelled assumptions. Do not modify the PDF alone, since the next regeneration would erase it.

```powershell
python -m pip install reportlab
python m2/generate_m2_reports.py
```

Option B (if the memo really needs no changes): create `m2/POLICY_REVIEW_NOTES.md` describing exactly which requirements you checked, how the evidence supports them, and remaining caveats. A real documented review is legitimate work; do not invent revisions.

### F4. Commit genuinely changed files

```powershell
git status --short
# If edited source and regenerated memo:
git add m2/generate_m2_reports.py m2/report/Fourtified_Milestone_2_Policy_Memo.pdf
# If instead created review notes, use:
# git add m2/POLICY_REVIEW_NOTES.md
git diff --cached --stat
git commit -m "Review Milestone 2 privacy policy and document findings"
git pull --rebase origin main
git push origin main
```

Only stage files that actually changed. Send the full commit URL and a short summary of her changes to Jathin.

---

## G. JATHIN — FINAL INTEGRATION (AFTER ALL MEMBERS PUSH)

### G1. Pull every teammate's completed work

```powershell
cd "$env:USERPROFILE\Documents\keyed-text-watermarking"
git status
git pull --ff-only origin main
```

Open GitHub **Commits** and verify one or more relevant authentic M2 commits from each member. Confirm files are present:
- `m2/quality/BLIND_M2_REVIEW_FORM.csv` with all 25 rows completed and Chandana's real initials/date.
- `m2/QA_REPRODUCIBILITY.md` (Harshitha).
- Policy changes/notes from Vijaya.
- `m2/contributions.json` (still to fill), `m2/results/attempts.json`, `m2/results/summary.json`, `m2/report/` PDFs.

### G2. Run SAFE tests — do NOT rerun attack experiments in final clone

```powershell
python tests.py
python validate_submission.py
python m2/test_service.py
python m2/finalize_m2_reviews.py
```

The finalizer should print **`Valid M2 reviews: 25`**. It checks that each review ID, passage ID, and variant match the saved attack attempts; both judgments are `yes` or `no`; initials/date are filled; then it writes reviewed quality success totals to `m2/results/attempts.json` and `m2/results/summary.json`.

If it fails: read the exact error, go back to the genuine reviewer form or reconcile if the attack records changed; do not fabricate or silently adjust a review. If any attack experiments are ever regenerated, all quality records must be revalidated against the new exact edited outputs and the report rerun.

### G3. Fill `m2/contributions.json` with actual M2 work and commit links

Open `m2/contributions.json` in VS Code or Notepad. It currently has four real names and blank `work` / `commit_links`. For each member, set `work` to the task THEY ACTUALLY DID and `commit_links` to their real GitHub M2 commit URL(s). **M1 commits do not count as M2 contributions.** Example structure (replace example URLs with REAL commit links):

```json
{
  "members": [
    {"name":"Jathin Chava","work":"Integrated M2 code, coordinated work, updated README and finalized results/reports","commit_links":["https://github.com/jathinchowdary08/keyed-text-watermarking/commit/REAL_SHA_1"]},
    {"name":"Chandana Reddy Yeduri","work":"Independently evaluated all 25 attack variants and committed reviewed CSV","commit_links":["https://github.com/jathinchowdary08/keyed-text-watermarking/commit/REAL_SHA_2"]},
    {"name":"Harshitha Sadineni","work":"Ran fresh-clone and service tests, documented observed results and any fixes","commit_links":["https://github.com/jathinchowdary08/keyed-text-watermarking/commit/REAL_SHA_3"]},
    {"name":"Vijaya Durga Kilaru","work":"Reviewed the deployment memo and documented or implemented evidence-based privacy changes","commit_links":["https://github.com/jathinchowdary08/keyed-text-watermarking/commit/REAL_SHA_4"]}
  ]
}
```

It is okay to preserve the existing `note` key. Validate that the file is proper JSON (quotes, commas and brackets). Use:

```powershell
python -m json.tool m2/contributions.json > $null
```

### G4. Fix stale status text and regenerate BOTH PDFs

1. Update the **first paragraph** of `m2/README.md` to reflect the actual completed independent review **only after** Chandana has done and attested to it. Otherwise leave the status honestly pending.
2. Check the references/contribution page generated by `m2/generate_m2_reports.py`. An earlier version of this source always said contributions “must be completed” even after they were entered; the updated M2 add-on delivered with this guide fixes that sentence conditionally. If you are using the older ZIP, change that sentence in `m2/generate_m2_reports.py` to a completion statement when all four work/commit entries are present; don't leave a contradictory placeholder in the FINAL PDF.
3. Regenerate after results AND contributions are up to date:

```powershell
python -m pip install reportlab
python m2/generate_m2_reports.py
```

4. Open the FINAL `m2/report/Fourtified_Milestone_2_Report.pdf`: confirm quality results are explicitly verified, actual contributions and real commit links show on the final page, **body ≤6 pages**, no TODO/pending claims that are no longer true. References/contributions may be an extra page.
5. Open `m2/report/Fourtified_Milestone_2_Policy_Memo.pdf`: confirm **≤2 pages**, recommendation and rates match latest verified results, and Vijaya's substantive revisions survived regeneration.
6. Check detector-only success counts have NOT been accidentally reported as quality-verified rates. The locked M1 false-positive value (70/150) must remain unchanged.

### G5. Stage exactly the final changed files

```powershell
git status --short
git add README.md m2/README.md m2/contributions.json m2/results/attempts.json m2/results/summary.json m2/report/Fourtified_Milestone_2_Report.pdf m2/report/Fourtified_Milestone_2_Policy_Memo.pdf
# Include m2/generate_m2_reports.py if you made a real source fix.
git diff --cached --stat
git commit -m "Finalize verified Milestone 2 review, contributions and reports"
git pull --rebase origin main
git push origin main
```

Check that your final commit appears in GitHub and that the latest PDFs can be opened there. If teammates pushed additional changes, compare them before continuing. Do not use `git push --force` or `git reset --hard` to solve a conflict.

### G6. FINAL FRESH CLONE CHECK, WITHOUT OVERWRITING REVIEW

To test the actual committed snapshot safely:

```powershell
cd "$env:USERPROFILE\Documents"
git clone https://github.com/jathinchowdary08/keyed-text-watermarking.git Fourtified-Final-Check
cd Fourtified-Final-Check
python tests.py
python validate_submission.py
python m2/test_service.py
python -m pip install reportlab
python m2/generate_m2_reports.py
```

The first three checks should pass. Verify the regenerated PDFs match expectations; do **not** run `m2/run_m2_experiments.py` here, because it resets the 25-row review form and review-dependent results. Verify `m2/results/summary.json` has a completed `review_status` and reviewed usable success counts; inspect `m2/results/attempts.json` for per-attack quality flags. Avoid claiming a fresh run verified the HUMAN review's authorship—only the reviewer can attest to that.

---

## H. COMPLETE REQUIREMENTS CHECK BEFORE SUBMISSION

**Service code:** authentication with random demo credentials; at least two roles; unauthorized requests rejected; metadata-only logs; per-account SQLite rate limit across restart; score mode with 4 displayed decimals; decision-only binary mode with no score in attacker-visible responses/logs; attack/service isolation; admin-only experiment time control; local-only use.  
**Attacks:** query removal word substitutions and independent case/punctuation/zero-width changes; disclosed-key forgery; query-only forgery across A (score, no limit), B (score, 20/min), C (binary, 20/min); repetition-based color disclosure; preparation/edit requests and elapsed time separated; 100-request and 15-minute budgets; rejected requests, failures and costs retained.  
**Samples:** 10 M1 outputs screened for removal; 10 originals for key forgery; 5 M1-preselected originals for query forgery without replacing already-flagged cases; recorded denominators are 1 removal eligible, 9 key eligible and 4 query eligible. No invented eligible passages.  
**Review:** all 25 attack variants assessed for meaning and readability by someone who did not edit them; removal tested against original **and** M1-watermarked input; per-attack usability finalized before report claims.  
**Report:** ≤6 body pages, references and contributions separately; attack matrices, access assumptions, score-leak demonstration, A/B/C table, request/time/change counts, quality outcomes and failures, small-sample limitations.  
**Memo:** ≤2 pages; recommended/refused uses, measured errors and annual estimate, authentication/authorization, retention, appeals, key compromise, per-account key risks, multiple-key false matches.  
**Reproducibility:** exact locked M1 dataset/key, fixed 0.65 threshold, test scripts, readable README, preserved M2 logs/attack results and synthetic example, genuine work/commit links.  
**Ethics:** test ONLY the team's own local service; no attacks on real deployed detectors or real people's work; private repo and protected demonstration secrets.

## I. COURSE PORTAL — JATHIN'S LAST STEP

1. Open the actual **Milestone 2** assignment page in the course LMS (not the M1 page).
2. Check its submission method: group or individual, required number/format of files, due date, and whether it accepts a URL field. The provided project specification does **not** settle one-vs-four submissions.
3. If there is one group upload, upload the latest `m2/report/Fourtified_Milestone_2_Report.pdf` and `m2/report/Fourtified_Milestone_2_Policy_Memo.pdf`, and supply the private repository URL `https://github.com/jathinchowdary08/keyed-text-watermarking` in the correct URL/text field or comments as directed. If separate submissions are required, every member must submit in their own portal account.
4. Do NOT upload the `.zip` unless the course asks for a code archive; the assignment requires runnable code accessible from the repository and the reports. If it also requests a ZIP, use a final snapshot with secrets protected.
5. Verify instructor/TA GitHub access; opening a private repository link while logged into your own account does not prove the grader can view it.
6. Press **Submit**, wait for the portal's on-screen confirmation, reopen the submission details and check the PDF filenames and repository link, and retain a screenshot/receipt.

---

## J. COMMON PROBLEMS AND THE CORRECT FIX

| Problem | Fix |
| --- | --- |
| `python` not recognized | Install Python 3.10+, reopen PowerShell, or try `py` where supported. |
| `git` not recognized | Install Git for Windows and reopen the terminal. |
| Clone gives 404 / permission denied | Sign into the right GitHub account and accept Jathin's collaborator invitation. |
| `git push` rejected (`non-fast-forward`) | Commit your genuine work, then `git pull --rebase origin main`, resolve conflicts carefully, and push. Never force push. |
| `git commit` says “nothing to commit” | `git status`; edit/save the file first, or the changes are already committed. Do not make fake empty commits. |
| Rebase blocked by local generated files | Work in a clean clone or save/stash the genuinely intended changes; never discard the review CSV. Avoid staging regenerated experiment artifacts. |
| Finalizer says missing/incorrect review | All 25 IDs, passage IDs, variants, lowercase `yes`/`no`, real initials and valid ISO dates must match `attempts.json`. Ask Chandana to correct genuine entries. |
| Report still says “Pending” | Run finalizer successfully, then report generator; update stale README text and verify the report uses reviewed files. |
| Report still says contribution links “must be completed” | Use the updated `generate_m2_reports.py` with conditional status text, enter real M2 commits, regenerate. |
| Ran `run_m2_experiments.py` after review | Stop, recover Chandana's authentic committed review form from GitHub, verify attack texts/IDs are unchanged, finalize again, then regenerate both PDFs. |
| Report is too long | Edit the report generator carefully, not only the PDF; keep all mandated material. Regenerate and inspect page count. |
| Teammate's commit missing from report | Put their verified actual URL in `m2/contributions.json`; regenerate report and push the PDF. |

**FINAL DECISION RULE:** Jathin submits only after there is a truthful completed quality review, actual contributions and commits for all four people, passing tests, the two compliant final PDFs, private grader-accessible code, and an explicit portal confirmation.
