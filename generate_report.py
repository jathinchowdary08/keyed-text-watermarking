"""Generate the Milestone 1 report PDF (report/<team name>_Milestone_1_Report.pdf, e.g. report/Fourtified_Milestone_1_Report.pdf).

Plain layout: white page, black Times New Roman text, no rules, borders, shading or colour.
Body sections flow continuously (assignment limit: 6 pages). References and the contribution
statement start on a new page, outside the limit. Team details are read from team.json.

Requires: pip install reportlab
Run after finalize_reviews.py so verified quality results are included.
"""
from pathlib import Path
import collections, csv, datetime, html, json, math, os, re, statistics
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import CondPageBreak, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from detector import tokens, word_color
from watermarker import SYNONYMS

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'report'; OUT.mkdir(exist_ok=True)
R = ROOT / 'results'

# ---------------------------------------------------------------- inputs
S = json.loads((R / 'summary.json').read_text(encoding='utf8'))
with (R / 'watermark_attempts.csv').open(newline='', encoding='utf8') as f:
    ATT = list(csv.DictReader(f))
EV = [a for a in ATT if a['split'] == 'evaluation']
CAL = [a for a in ATT if a['split'] == 'calibration']
CALIB = S['calibration_candidates']
TH = S['threshold']
can_use = S.get('usable_watermark_success_rate') is not None
Q = {}
if can_use and (R / 'VERIFIED_quality_results.csv').exists():
    with (R / 'VERIFIED_quality_results.csv').open(newline='', encoding='utf8') as f:
        Q = {r['id']: r for r in csv.DictReader(f)}

TEAM = {}
if (ROOT / 'team.json').exists():
    TEAM = json.loads((ROOT / 'team.json').read_text(encoding='utf-8-sig'))
MEMBERS = [m for m in TEAM.get('members', []) if str(m.get('name', '')).strip()]

D = [json.loads(l) for l in (ROOT / 'data' / 'passages.jsonl').read_text(encoding='utf8').splitlines() if l.strip()]
KEY_FILE = ROOT / 'secrets' / 'key.hex'
if not KEY_FILE.exists():
    raise SystemExit('secrets/key.hex is missing: the report needs the locked experiment key to compute word-colour statistics.')
K = bytes.fromhex(KEY_FILE.read_text().strip())

# ---------------------------------------------------------------- derived statistics
def freq_stats(split):
    un = [p for p in D if p['split'] == split and p['collection'] == 'unmarked']
    per = [tokens(p['text']) for p in un]
    allt = [t for ts in per for t in ts]
    top = collections.Counter(allt).most_common(12)
    distinct = set(allt)
    return {
        'mean_score': statistics.mean(sum(word_color(t, K) for t in ts) / len(ts) for ts in per),
        'top': [(w, n, word_color(w, K)) for w, n in top],
        'top_share': sum(n for _, n in top) / len(allt),
        'top_green': sum(1 for w, _, c in [(w, n, word_color(w, K)) for w, n in top] if c),
        'distinct_green': sum(word_color(w, K) for w in distinct) / len(distinct),
        'the_share': collections.Counter(allt)['the'] / len(allt),
    }

def coverage(split):
    ps = [p for p in D if p['split'] == split and p['collection'] == 'watermark']
    allt = [t for p in ps for t in tokens(p['text'])]
    editable = sum(1 for t in allt if t in SYNONYMS and word_color(t, K) == 0
                   and any(word_color(a, K) == 1 for a in SYNONYMS[t]))
    return editable, len(allt)

def wilson(k, n, z=1.96):
    p = k / n; den = 1 + z * z / n
    c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return c - h, c + h

FE = freq_stats('evaluation'); FC = freq_stats('calibration')
COV_E = coverage('evaluation'); COV_C = coverage('calibration')
FP_K, FP_N = S['unmarked_evaluation_flagged'], S['unmarked_evaluation_tested']
LO, HI = wilson(FP_K, FP_N)
VOL = S['annual_volume_assumed']
ANN_LO, ANN_HI = round(VOL * LO, -1), round(VOL * HI, -1)
ALREADY = [a for a in EV if a['after_flag'] == 'True' and a['before_flag'] == 'True']
BY_EDIT = [a for a in EV if a['after_flag'] == 'True' and a['before_flag'] == 'False']
V1 = R.parent / 'results_initial_v1' / 'summary.json'
if V1.exists():
    _v1 = json.loads(V1.read_text(encoding='utf8'))
    _keys = ('unmarked_evaluation_flagged', 'watermark_evaluation_flagged', 'watermark_evaluation_target_reached')
    _same = all(_v1.get(k) == S.get(k) for k in _keys)
    V1_NOTE = (f"Initial run: {_v1['unmarked_evaluation_flagged']}/150 false positives, {_v1['watermark_evaluation_flagged']}/10 flagged outputs, "
               f"{_v1['watermark_evaluation_target_reached']}/10 reached target; corrected run: {S['unmarked_evaluation_flagged']}/150, "
               f"{S['watermark_evaluation_flagged']}/10, {S['watermark_evaluation_target_reached']}/10"
               + ('. The counts are unchanged; only E032’s edited text differs.' if _same else '.'))
else:
    V1_NOTE = ''
REVIEWERS = sorted({r['reviewer_initials'] for r in Q.values() if r.get('reviewer_initials')})

def pct(x): return f'{100 * x:.1f}%'
def f3(x): return f'{float(x):.3f}'
def qcell(pid, field): return Q[pid][field].capitalize() if pid in Q else 'Pending'
def join_ids(rows): return ', '.join(r['id'] for r in rows)
def num(n): return f'{int(n):,}'

if can_use:
    QUALITY = (f"{S['usable_watermark_eval_successes']}/10 = {pct(S['usable_watermark_success_rate'])} "
               f"(usable and flagged); {S['quality_eval_usable_count']}/10 usable regardless of flag")
else:
    QUALITY = 'Pending: the blind quality review is not complete'

# ---------------------------------------------------------------- fonts and styles
def register_times():
    win = Path(os.environ.get('WINDIR', r'C:\Windows')) / 'Fonts'
    sets = [
        [win / 'times.ttf', win / 'timesbd.ttf', win / 'timesi.ttf', win / 'timesbi.ttf'],
        [Path('/System/Library/Fonts/Supplemental') / f'Times New Roman{s}.ttf' for s in ('', ' Bold', ' Italic', ' Bold Italic')],
        [Path('/Library/Fonts') / f'Times New Roman{s}.ttf' for s in ('', ' Bold', ' Italic', ' Bold Italic')],
        [Path('/usr/share/fonts/truetype/msttcorefonts') / f'Times_New_Roman{s}.ttf' for s in ('', '_Bold', '_Italic', '_Bold_Italic')],
    ]
    for paths in sets:
        if all(p.exists() for p in paths):
            names = ('TNR', 'TNR-Bold', 'TNR-Italic', 'TNR-BoldItalic')
            for n, p in zip(names, paths):
                pdfmetrics.registerFont(TTFont(n, str(p)))
            pdfmetrics.registerFontFamily('TNR', normal='TNR', bold='TNR-Bold', italic='TNR-Italic', boldItalic='TNR-BoldItalic')
            return 'TNR', 'TNR-Bold', 'Times New Roman'
    return 'Times-Roman', 'Times-Bold', 'built-in Times (Times New Roman font files not found)'

REG, BOLD, FONT_NOTE = register_times()
BLACK = colors.black

def style(name, size, leading, font=None, before=0, after=6, keep=0, align=0):
    return ParagraphStyle(name, fontName=font or REG, fontSize=size, leading=leading, textColor=BLACK,
                          spaceBefore=before, spaceAfter=after, keepWithNext=keep, alignment=align)

ST_TITLE = style('title', 16, 20, BOLD, after=4, align=TA_CENTER)
ST_SUB = style('sub', 11, 14, after=2, align=TA_CENTER)
ST_H = style('h', 12, 15, BOLD, before=10, after=4)
ST_B = style('b', 11, 14, after=6)
ST_SMALL = style('s', 10, 12.5, after=6)
ST_CELL = style('c', 10, 12, after=0)
ST_CELLB = style('cb', 10, 12, BOLD, after=0)

story = []
def P(text, st=ST_B): return Paragraph(text, st)
def h(text):  # start a new page only if fewer than ~5 lines remain, so long paragraphs can flow across pages
    story.append(CondPageBreak(75)); story.append(P(text, ST_H))
def b(text): story.append(P(text, ST_B))
def small(text): story.append(P(text, ST_SMALL))
def esc(x): return html.escape(str(x), quote=False)

def table(rows, widths, bold_first_col=False):
    data = []
    for i, row in enumerate(rows):
        data.append([P(esc(c), ST_CELLB if i == 0 or (bold_first_col and j == 0) else ST_CELL) for j, c in enumerate(row)])
    t = Table(data, colWidths=widths, repeatRows=1, hAlign='LEFT')
    t.setStyle(TableStyle([('VALIGN', (0, 0), (-1, -1), 'TOP'),
                           ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 10),
                           ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                           ('BOTTOMPADDING', (0, 0), (-1, 0), 5)]))
    story.append(t); story.append(Spacer(1, 8))

# ---------------------------------------------------------------- title block
today = datetime.date.today()
story.append(P('Keyed Text Watermarking: Detection, Evaluation, and Threat Model', ST_TITLE))
story.append(P('Milestone 1 Report', ST_SUB))
if TEAM.get('course'): story.append(P(esc(TEAM['course']), ST_SUB))
TEAM_NAME = str(TEAM.get('team_name', '')).strip()
if TEAM_NAME: story.append(P(esc(TEAM_NAME if TEAM_NAME.lower().startswith('team') else 'Team ' + TEAM_NAME), ST_SUB))
ID_LABEL = str(TEAM.get('id_label', 'ID')).strip() or 'ID'
if MEMBERS and any(str(m.get('student_id', '')).strip() or str(m.get('email', '')).strip() for m in MEMBERS):
    story.append(Spacer(1, 4))
    for m in MEMBERS:  # one line per member: name, student ID, email
        parts = [esc(m['name'])]
        if str(m.get('student_id', '')).strip(): parts.append(f"{esc(ID_LABEL)} {esc(str(m['student_id']).strip())}")
        if str(m.get('email', '')).strip(): parts.append(esc(str(m['email']).strip()))
        story.append(P(', '.join(parts), ST_SUB))
    story.append(Spacer(1, 4))
else:
    team_line = ', '.join(esc(m['name']) for m in MEMBERS) if MEMBERS else '[Team member names: fill in team.json]'
    story.append(P('Team: ' + team_line, ST_SUB))
if TEAM.get('repository_url'): story.append(P('Repository: ' + esc(TEAM['repository_url']), ST_SUB))
story.append(P(f'{today:%B} {today.day}, {today.year}', ST_SUB))
story.append(Spacer(1, 10))

# ---------------------------------------------------------------- 1-4 method
h('1. Objective and comparison with the required reading')
b('This study implements the assigned static word-colour watermark, evaluates its false flags and its ability to mark prose, and predicts removal and forgery strategies. The watermark is a keyed statistical signal; a positive result is <b>not</b> proof of authorship or academic misconduct. Kirchenbauer et al. (2023) favour green tokens <i>while a language model generates each token</i>, choosing the green list from the preceding token and testing the result statistically; our method edits <i>existing prose</i> by substituting synonyms and checks a global fraction. Our static per-word colouring makes repeated-word colour disclosure particularly direct.')

h('2. Implemented detection rule')
b('One key <b>K</b> of 32 bytes was generated once with <b>secrets.token_bytes(32)</b>. For each normalized word w, <b>colour(w) = HMAC-SHA256(K, UTF-8(w))[-1] &amp; 1</b> (1 = green, 0 = red). The colour is the same for every occurrence of w under the same key. Green fraction = <b>green word occurrences / total word occurrences</b>; a document is flagged only if the fraction is <b>greater than</b> the threshold, not equal to it. Every occurrence counts, and the number of distinct normalized words is recorded separately. Input with no words raises a named error (NO_WORDS). For example, 65/100 = 0.65 is <i>not</i> flagged at threshold 0.65.')

h('3. Tokenization and normalization')
b('The text is first normalized with Unicode <b>NFKC</b>. Words are maximal runs of Unicode letters and digits; spaces, punctuation, hyphens and underscores separate words, and internal straight or curly apostrophes stay inside a word. Each word is <b>casefolded</b> before hashing, so Book, book and the fullwidth form of Book (U+FF22 U+FF4F U+FF4F U+FF4B) are the same word; re-enter becomes two words; O’Neil and don’t remain one word; numbers count as words. The same extractor is used for passage lengths, watermark substitutions and detection. Because unusual characters can change tokenization, input normalization is part of the security boundary.')

h('4. Watermark editing procedure')
ce, ct = COV_E; cc, cct = COV_C
b(f'A hand-built list of {len(SYNONYMS)} single-word near-synonyms is used. The editor finds red words that have a green alternative in the list, replaces the word type covering the most occurrences first, and preserves simple capitalization. After each substitution it recomputes the score and keeps the best text; when no eligible substitution remains it stops and records the attempt as unsuccessful. The <b>fixed target is 0.70</b>, with a budget of <b>150 edited word types or 15 minutes</b>, and editing stops as soon as the target is reached. The list contains common modern English words, so coverage is low: only {ce} of {ct} word occurrences ({pct(ce / ct)}) in the ten evaluation passages, and {cc} of {cct} ({pct(cc / cct)}) in the five calibration passages, were red words with a green listed synonym. Substitutions are context-free, so meaning and grammar are not guaranteed; changed-word counts, edit logs and blind human review are required. Changed words are counted by aligning normalized tokens of the original and edited text with difflib.SequenceMatcher; each replaced, deleted or inserted span counts as the larger of its two lengths.')

# ---------------------------------------------------------------- 5-7 design
h('5. Source passages and pre-specified split')
b('We extracted <b>315 distinct, non-overlapping passages</b> from <b>two reusable source documents</b>. The Go Programming Language Specification (BSD-3-Clause, Go Project) supplies the calibration set; Isaac Newton’s public-domain <i>Opticks</i> (1730, Project Gutenberg #33504) supplies the evaluation set. All passages from each source document are in one set only, which prevents same-document leakage. The design has a large genre and period shift between sets and strong correlation within each set, so it is not a representative sample of student writing. <b>Deviation:</b> the assignment asks for the 15 watermarking passages to be public domain. The 10 evaluation watermarking passages (<i>Opticks</i>) are public domain, but the 5 calibration watermarking passages come from the Go specification, which is reusable under its licence but not public domain.')
table([['Collection and word length', 'Calibration', 'Evaluation'],
       ['Unmarked, short (30-99 words)', '60', '60'],
       ['Unmarked, medium (100-199 words)', '55', '55'],
       ['Unmarked, long (200-400 words)', '35', '35'],
       ['Watermarking passages (100-200 words)', '5', '10'],
       ['Total passages', '155', '160']], [250, 90, 90])
b('Every passage record has a unique ID, source document, set, length group, original text, and a word count computed with the implemented tokenizer. Before any scoring, a seeded uniform random draw of five of the ten evaluation watermarking passages (seed 4315) fixed the subset for query-access forgery in Milestone 2: <b>' + ', '.join(S['forgery_preselected_ids']) + '</b>. The selection was not revisited after scores were seen.')

h('6. Calibration without evaluation-text feedback')
b('We first scored the 150 unmarked calibration passages, then practised watermarking the five calibration watermarking passages, saving before and after scores, edit counts, automated time and failed attempts. Each candidate threshold was checked against both calibration collections. The pre-specified rule minimizes flagged unmarked passages first, breaks ties by missed watermarking outputs, and then prefers the higher threshold. The key was generated once and was not chosen for its scores.')
table([['Threshold', 'Flagged unmarked (of 150)', 'Unflagged watermark outputs (of 5)']] +
      [[f"{r['candidate_threshold']:.2f}", str(r['unmarked_flagged']), str(r['watermark_unflagged'])] for r in CALIB],
      [80, 170, 200])
b(f'The rule selects <b>threshold {TH:.2f}</b>, even though {CALIB[-1]["unmarked_flagged"]} calibration unmarked passages were still flagged and {CALIB[-1]["watermark_unflagged"]} of 5 watermarking outputs were missed. The target 0.70 is strictly above the threshold. The key, word-processing rules, threshold, target and stopping rule were then fixed, and SHA-256 fingerprints of the key and corpus were stored in results/fixed_settings.json before evaluation. The five calibration attempts were:')
table([['ID', 'Original score', 'Edited score', 'Changed words', f'Flagged at {TH:.2f}', 'Meaning kept', 'Readable']] +
      [[a['id'], f3(a['before_score']), f3(a['after_score']), a['changed_words'],
        'Yes' if float(a['after_score']) > TH else 'No', qcell(a['id'], 'meaning_preserved'), qcell(a['id'], 'readable')] for a in CAL],
      [42, 62, 58, 62, 64, 64, 56])

h('7. Reproducibility')
b('From the repository root: <b>python tests.py</b>, <b>python validate_submission.py</b>, <b>python run_experiment.py</b>, then, after the blind review, <b>python finalize_reviews.py</b> and <b>python generate_report.py</b> (the last needs the reportlab package; everything else uses the Python standard library). The extracted passages, the 32-byte demonstration key, the fixed settings, every per-passage score, and every original and edited text are saved. Re-running reproduces the same scores and edits; only the measured editing times differ.')

# ---------------------------------------------------------------- 8-10 results
h(f'8. Held-out evaluation at threshold {TH:.2f}')
table([['Measure', 'Result'],
       ['Unmarked false-positive rate', f'{FP_K}/{FP_N} = {pct(S["false_positive_rate"])}'],
       ['Detection rate on watermarking outputs', f'{S["watermark_evaluation_flagged"]}/10 = {pct(S["watermark_detection_rate"])}'],
       ['Usable watermarking success rate', QUALITY],
       ['Attempts that reached the 0.70 target', f'{S["watermark_evaluation_target_reached"]}/10'],
       ['Originals already flagged before editing', f'{sum(a["before_flag"] == "True" for a in EV)}/10']], [210, 250])
txt = 'A usable output needs a YES for “main meaning preserved” and a YES for “readable” from the blind reviewer; the usable success rate also requires a detector flag. '
if ALREADY:
    txt += (f'{join_ids(ALREADY)} already scored above the threshold before any edit ('
            + ', '.join(f3(a['before_score']) for a in ALREADY) + '), so that flag reflects the unmarked text, not the watermark. ')
if BY_EDIT:
    txt += ('Only ' + ', '.join(f"{a['id']} ({f3(a['before_score'])} to {f3(a['after_score'])})" for a in BY_EDIT)
            + ' crossed the threshold because of edits. ')
txt += ('Blind quality decisions are complete and are shown per passage in Sections 6 and 10.' if can_use
        else 'The blind quality review is not complete, so the usable success rate is not yet reported.')
b(txt)

h('9. Length, repetition, and why unmarked text scores high')
table([['Length group', 'Flagged / tested', 'Mean total words', 'Mean distinct words']] +
      [[r['group'], f"{r['flagged']}/{r['tested']}", f"{r['average_total_words']:.1f}", f"{r['average_distinct_words']:.1f}"] for r in S['by_length']],
      [90, 100, 110, 120])
rep = S['repetition_demo']
b(f'Total and distinct normalized word counts are stored for every passage. Repetition matters because each distinct word receives one colour: repeating “{rep["repeated_word"]}” {num(rep["occurrences"])} times gives {num(rep["occurrences"])} words but 1 distinct word, a score of {rep["green_fraction"]:.1f}, and a flag. The same effect drives the false-positive rate. Across distinct words the key is balanced ({pct(FE["distinct_green"])} of distinct evaluation words are green), but {FE["top_green"]} of the 12 most frequent evaluation words are green, including “the”, which alone is {pct(FE["the_share"])} of all evaluation words. These 12 words make up {pct(FE["top_share"])} of all word occurrences, so the mean unmarked score is {FE["mean_score"]:.3f} in evaluation and {FC["mean_score"]:.3f} in calibration rather than 0.50. With so many passages starting near the threshold, small differences in vocabulary decide the flag.')

h('10. All ten evaluation watermarking attempts')
table([['ID', 'Original score', 'Edited score', 'Changed words', 'Flagged', 'Reached target', 'Meaning kept', 'Readable']] +
      [[a['id'], f3(a['before_score']), f3(a['after_score']), a['changed_words'],
        'Yes' if a['after_flag'] == 'True' else 'No', 'Yes' if a['target_reached'] == 'True' else 'No',
        qcell(a['id'], 'meaning_preserved'), qcell(a['id'], 'readable')] for a in EV],
      [40, 58, 54, 56, 46, 56, 58, 52])
# Team-written analysis of the blind quality review (shown only once the review is complete).
TEAM_QUALITY_ANALYSIS = ('The quality review revealed an important limitation of our word-based watermarking method. Although the algorithm selected replacement words based on their green labels, those replacements did not always fit the original context. For example, replacing “other” with “additional” sometimes made sentences grammatically incorrect, while replacing “Number” with “Quantity” altered a technical term. Our evaluation found that 6 out of 10 watermarking outputs remained usable, but only 2 out of 10 were flagged by the detector. The only output that was both usable and flagged, E032, had not been modified. Therefore, although the measured usable watermarking success rate was 10%, we cannot attribute that success to the watermarking substitutions. These results demonstrate that improving the green-word fraction alone is insufficient; watermarking must also preserve meaning and readability. A context-aware substitution method could improve quality, but it would require evaluation on new passages.')
if can_use:
    b(TEAM_QUALITY_ANALYSIS)
small('Every attempt is reported, including attempts with no eligible substitution (zero changed words). Full original and edited texts, substitution logs, stop reasons and timing for all 15 attempts are in results/.')

# ---------------------------------------------------------------- 11-13 threat model
h('11. Threat model: goals, access levels, and six predicted attacks')
b('<b>Removal:</b> make a flagged, usable watermarked passage unflagged while preserving meaning and readability. <b>Forgery:</b> make unmarked prose flagged without the legitimate watermarking service, again preserving meaning and readability. All six cells are <b>predictions</b>, not Milestone 1 measurements; Milestone 2 measures query-access removal, query-access forgery and key-access forgery. Each cell gives an attack, expected queries and editing effort, quality effect, and a defence or condition that could prevent success.')
table([['Goal', 'No access (algorithm known)', 'Query access (detector responses)', 'Key access (local colours)'],
       ['Removal',
        'Paraphrase or replace many common words blindly. 0 detector queries; estimated 15-40 word edits. High risk of awkward meaning or style. A large score margin above the threshold raises the cost; success cannot be checked.',
        'Try candidate paraphrases and keep those that lower the returned score or remove the flag. About 10-100 requests and 5-30 word edits. Feedback helps preserve meaning; query budgets and binary responses slow the search.',
        'Compute all colours offline and replace frequent green words with red synonyms. 0 service queries; estimated 5-25 edits plus local scoring. Quality may decline; keeping the key secret is the main defence.'],
       ['Forgery',
        'Substitute plausible synonyms blindly and hope the score rises. 0 queries; estimated 20-60 edits. Significant quality risk; random changes may not cross the threshold.',
        'Submit one word repeated to learn its colour (score 0 or 1), then choose green alternatives and check drafts. Roughly 20-100+ requests plus 5-40 edits. Forced synonyms may harm quality; authentication, rate limits and review constrain but do not prevent this.',
        'Use the key to choose green substitutions and score locally. 0 service queries; estimated 5-30 word edits. Strongest capability; limited only by finding natural green synonyms.']],
      [52, 136, 136, 136], bold_first_col=True)

h('12. Threat assumptions and limitations')
b('<b>None:</b> the attacker knows the algorithm and word-processing rules but has neither the key nor detector access. <b>Query:</b> the attacker can submit chosen text and see the service’s permitted response, but cannot read the key or internal state. <b>Key:</b> the attacker has query access plus the 32-byte key, so can compute colours locally, but has no administrator privileges. The query and edit numbers above are planning estimates, not observed costs. Costs will vary with passage length, colour distribution, quality requirements, score precision, rate limits and key exposure. A binary-only detector still discloses colours through repeated-word queries. These results must not be applied to an external service or used to accuse a real author.')

h('13. Design questions')
b('<b>Key distribution.</b> The secret key K should really be held by only two parties: the editor that adds the watermark, and the service that detects it. Everyone else sends text through a login-protected interface with a rate limit. Auditors can see records of the queries, but they never get to see the key itself. This is relevant because whoever holds the detection key can pin down every word’s colour, so they can in theory both counterfeit a watermark and then also strip one out. The operator sees the whole submitted text while detection is running, even if later logs leave that content out. If a result is disputed, an independent reviewer can rerun the published tokenization and scoring on that exact text, either with supervised access to the key or by asking the operator to compute the colours for that text alone. The reviewer then checks the score aligns, and reviews the threshold plus its measured error rates. All of this happens without K being made public.')
b('<b>Context dependence.</b> In our scheme a word keeps the same colour regardless of which words show up around it. If a word’s colour depended on the word before it, then a passage made of one repeated word would not score cleanly at 0 or 1. Also, a colour learned in one setting could not just transfer into another setting. Dropping in or rewording a word would then mess with the colours of the words after it too. An attacker with query access would need to probe each context separately, meaning many more queries. An attacker with the key would not be slowed down much, because they can still compute every colour locally.')
b('<b>Digital signatures.</b> If a document is signed at the time it is created, then anyone with the public key can verify that this exact text was signed by whoever controls a specific private key. And that nothing has changed since signing. This reveals which key signed the text, not who actually typed it in the first place. Any edit, even repairing a typo, breaks the signature until the text is signed again. Meanwhile, a watermark can often survive light editing. If a signing key is stolen, the thief can sign basically anything they want. If the shared watermark key is stolen, the thief can add or remove watermarks, and old detection results become less trustworthy. A valid signature is stronger evidence about where a text came from than a watermark match, but neither one proves authorship by itself.')

# ---------------------------------------------------------------- 14-15 uncertainty, quality, limits
h('14. Statistical uncertainty and annual false flags')
b(f'There were <b>{FP_K} false flags among {FP_N}</b> unmarked evaluation passages, an observed false-positive rate of {pct(S["false_positive_rate"])}. If the passages were independent, a 95% Wilson interval would be {pct(LO)} to {pct(HI)}; even then, {FP_N} passages leave an uncertainty of about ±{100 * (HI - LO) / 2:.0f} percentage points. The passages are not independent: they come from one book and share vocabulary and style, so the real uncertainty is larger than this interval suggests. The 3/n rule (about 2% for n = 150) applies only when no errors are observed, so it does not apply here. For an operator receiving <b>{num(VOL)}</b> unmarked submissions per year, the measured rate gives about <b>{num(round(S["annual_false_flags_point_estimate"]))} expected false flags</b> (roughly {num(ANN_LO)} to {num(ANN_HI)} using the interval above). Our test passages are 1730 scientific prose, unlike modern student or employee writing, so the rate for real submissions could differ substantially in either direction.')

h('15. Blind quality review, post-evaluation correction, and limitations')
status = (f'All 15 reviews are complete (reviewer initials: {", ".join(REVIEWERS)}); per-passage results are in Sections 6 and 10 and in results/VERIFIED_quality_results.csv.'
          if can_use else 'At the time this report was generated, the 15 reviews were still pending.')
b('For all 15 edited passages, a teammate who did <b>not</b> edit the passages compares the original and edited versions without seeing scores, detector decisions, or whether the target was reached, and answers two questions: is the main meaning preserved, and is the prose readable? Both must be YES for the output to be usable. Awkwardness that appears identically in the original (old spelling, or stray spaces left by text extraction) is not counted against the edit. Knowledge of the project can bias the review: a reviewer who knows the edits are meant to raise a score may look specifically for changed words and judge them strictly, or may be lenient because they want the method to work, and seeing the two versions side by side makes small changes easy to spot. ' + status)
b('The first evaluation run had an early-stopping bug: passage E032 was edited even though it already exceeded the target. That complete run is preserved in <b>results_initial_v1/</b>. We corrected the code to stop without editing when the original already meets the target and re-ran the same fixed-key evaluation in <b>results/</b>. This correction was made after examining the evaluation run, so the corrected result is <b>not a new independent test</b>. ' + V1_NOTE)
b(f'Further limitations: only two source documents and a large genre gap between the calibration and evaluation sets; correlated passages within each source; a short, context-free synonym list that rarely matches the evaluation text; and a narrow threshold grid (no candidate above {CALIB[-1]["candidate_threshold"]:.2f}, although {CALIB[-1]["unmarked_flagged"]} of 150 calibration passages were already flagged at that value). We did not change the design after evaluation apart from the documented stopping-rule fix.')

# ---------------------------------------------------------------- references and contributions (outside page limit)
story.append(PageBreak())
story.append(P('References and Contribution Statement', ST_TITLE))
story.append(P('This page is outside the six-page report limit.', ST_SUB))
story.append(Spacer(1, 8))
h('References')
b('Kirchenbauer, J., Geiping, J., Wen, Y., Katz, J., Miers, I., and Goldstein, T. (2023). A Watermark for Large Language Models. <i>Proceedings of the 40th International Conference on Machine Learning</i>, PMLR 202, 17061-17084. https://arxiv.org/abs/2301.10226')
b('The Go Authors. <i>The Go Programming Language Specification.</i> BSD-3-Clause licence. https://go.dev/ref/spec (licence: https://go.dev/LICENSE). Source of the 155 calibration passages.')
b('Newton, I. (1730). <i>Opticks</i>, 4th edition. Public domain; Project Gutenberg eBook #33504, https://www.gutenberg.org/ebooks/33504. Source of the 160 evaluation passages.')
h('Contribution statement')
if MEMBERS:
    for m in MEMBERS:
        links = [l for l in m.get('commit_links', []) if str(l).strip()]
        b(f'<b>{esc(m["name"])}</b>: {esc(m.get("work", "").strip() or "[work not yet described]")}'
          + (' Commits: ' + ', '.join(esc(l) for l in links) + '.' if links else ' Commits: [add commit links].'))
else:
    for i in range(1, 5):
        b(f'Member {i}: [full name]; work personally completed and checked: [specific tasks]; commits: [commit links]. (Fill in team.json and re-run generate_report.py.)')
if can_use:
    b('The blind quality review was performed by a team member who did not edit the passages.')
h('Repository contents supporting the results')
b('README.md, NOTICE_DATA_SOURCES.md, detector.py, watermarker.py, run_experiment.py, finalize_reviews.py, tests.py, validate_submission.py, data/passages.jsonl, data/forgery_preselection.json, results/fixed_settings.json, results/summary.json, results/unmarked_all_scores.csv, results/watermark_attempts.csv, results/edited_texts/, results/BLIND_REVIEW_PACKET.txt, results/BLIND_REVIEW_FORM.csv, and results_initial_v1/.')

# ---------------------------------------------------------------- build
def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont(REG, 10); canvas.setFillColor(BLACK)
    canvas.drawCentredString(letter[0] / 2, 32, f'Page {doc.page}')
    canvas.restoreState()

_slug = re.sub(r'[^A-Za-z0-9]+', '_', TEAM_NAME).strip('_')
path = OUT / (f'{_slug}_Milestone_1_Report.pdf' if _slug else 'Milestone_1_Report.pdf')
author = ', '.join(m['name'] for m in MEMBERS) if MEMBERS else 'Milestone 1 team'
doc = SimpleDocTemplate(str(path), pagesize=letter, leftMargin=63, rightMargin=63, topMargin=58, bottomMargin=58,
                        title='Keyed Text Watermarking - Milestone 1 Report' + (f' - Team {TEAM_NAME}' if TEAM_NAME else ''), author=author)
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print('Saved', path, '| font:', FONT_NOTE)
if not MEMBERS:
    print('NOTE: team.json has no member names yet; the report contains placeholders.')
if not can_use:
    print('NOTE: blind quality review is pending; run finalize_reviews.py after the reviewer fills results/BLIND_REVIEW_FORM.csv.')
