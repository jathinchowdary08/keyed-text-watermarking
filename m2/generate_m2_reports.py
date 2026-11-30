"""Build Milestone-2 <=6-page technical report and <=2-page policy memo.
PDF references and *real* contributions may be separate from 6-page report body.
"""
from pathlib import Path
import collections,csv,html,json,math
from datetime import date
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT,TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak,KeepTogether
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;OUT=HERE/'report';OUT.mkdir(exist_ok=True)
S=json.loads((HERE/'results/summary.json').read_text(encoding='utf-8'))
R=json.loads((HERE/'results/attempts.json').read_text(encoding='utf-8'))
P=json.loads((HERE/'results/preparation.json').read_text(encoding='utf-8'))
TEAM=json.loads((ROOT/'team.json').read_text(encoding='utf-8'))
CONTR=json.loads((HERE/'contributions.json').read_text(encoding='utf-8'))
EX=json.loads((HERE/'results/ARTIFICIAL_EXAMPLE.json').read_text(encoding='utf-8'))
V=S['counts']
REVIEW_DONE=str(S.get('review_status','')).startswith('Completed')
VERIFIED_TOTAL=sum(1 for r in R if r.get('usable_success_verified') is True)
WIDTH,HEIGHT=letter
MARGIN=63
COL=WIDTH-2*MARGIN

# Same plain layout as the Milestone 1 report: black Times New Roman text, no rules or colour.
def _register_times():
    import os
    win=Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'
    sets=[[win/'times.ttf',win/'timesbd.ttf',win/'timesi.ttf',win/'timesbi.ttf'],
          [Path('/System/Library/Fonts/Supplemental')/f'Times New Roman{s}.ttf' for s in ('',' Bold',' Italic',' Bold Italic')],
          [Path('/Library/Fonts')/f'Times New Roman{s}.ttf' for s in ('',' Bold',' Italic',' Bold Italic')],
          [Path('/usr/share/fonts/truetype/msttcorefonts')/f'Times_New_Roman{s}.ttf' for s in ('','_Bold','_Italic','_Bold_Italic')]]
    for paths in sets:
        if all(p.exists() for p in paths):
            names=('TNR','TNR-Bold','TNR-Italic','TNR-BoldItalic')
            for n,p in zip(names,paths):pdfmetrics.registerFont(TTFont(n,str(p)))
            pdfmetrics.registerFontFamily('TNR',normal='TNR',bold='TNR-Bold',italic='TNR-Italic',boldItalic='TNR-BoldItalic')
            return 'TNR','TNR-Bold'
    return 'Times-Roman','Times-Bold'
FONT,FONT_B=_register_times()
styles={
 'title':ParagraphStyle('TitleX',fontName=FONT_B,fontSize=16,leading=20,spaceAfter=4,alignment=TA_CENTER),
 'subtitle':ParagraphStyle('subx',fontName=FONT,fontSize=11,leading=14,spaceAfter=2,alignment=TA_CENTER),
 'h':ParagraphStyle('HX',fontName=FONT_B,fontSize=12,leading=15,spaceBefore=10,spaceAfter=4,keepWithNext=True),
 'p':ParagraphStyle('PX',fontName=FONT,fontSize=11,leading=14,spaceAfter=6),
 'tiny':ParagraphStyle('TX',fontName=FONT,fontSize=10,leading=12.5,spaceAfter=6),
 'cell':ParagraphStyle('cellX',fontName=FONT,fontSize=10,leading=12),
 'cellh':ParagraphStyle('cellhX',fontName=FONT_B,fontSize=10,leading=12),
 'mp':ParagraphStyle('MPX',fontName=FONT,fontSize=10.5,leading=13,spaceAfter=5),
}


def para(s,typ='p'):return Paragraph(s,styles[typ])
def h(s):return para(s,'h')
def table(rows, widths=None):
    rr=[]
    for i,row in enumerate(rows):
        rr.append([para(html.escape(str(t)),'cellh' if i==0 else 'cell') for t in row])
    t=Table(rr,colWidths=widths or [COL/len(rr[0])]*len(rr[0]),repeatRows=1,hAlign='LEFT',spaceAfter=8)
    t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),
      ('LEFTPADDING',(0,0),(-1,-1),0),('RIGHTPADDING',(0,0),(-1,-1),8),
      ('TOPPADDING',(0,0),(-1,-1),2),('BOTTOMPADDING',(0,0),(-1,-1),3),
      ('BOTTOMPADDING',(0,0),(-1,0),5)]))
    return KeepTogether([t]) if len(rr)<=10 else t  # never split short tables across pages

def foot(canvas,doc):
    canvas.saveState()
    canvas.setFont(FONT,10);canvas.setFillColor(colors.black)
    canvas.drawCentredString(WIDTH/2,32,f'Page {doc.page}')
    canvas.restoreState()

def title_block(title,kind,extra_lines=(),members=True):
    """Centred title block in the Milestone 1 report style (names, KSU IDs, emails, repository, date)."""
    today=date.today()
    out=[para(title,'title'),para(kind,'subtitle')]
    if TEAM.get('course'):out.append(para(html.escape(TEAM['course']),'subtitle'))
    out.append(para('Team '+html.escape(TEAM.get('team_name','Fourtified')),'subtitle'))
    if members:
        out.append(Spacer(1,4))
        for m in TEAM['members']:
            out.append(para(', '.join(html.escape(str(x)) for x in
                [m['name'],f"{TEAM.get('id_label','ID')} {m.get('student_id','')}".strip(),m.get('email','')] if str(x).strip()),'subtitle'))
        out.append(Spacer(1,4))
    for line in extra_lines:out.append(para(line,'subtitle'))
    if TEAM.get('repository_url'):
        u=html.escape(TEAM['repository_url']);out.append(para(f'Repository: <link href="{u}">{u}</link>','subtitle'))
    out+=[para(f'{today:%B} {today.day}, {today.year}','subtitle'),Spacer(1,10)]
    return out

def commit_link(u):
    """Clickable commit URL, shown with the short 7-character id like the Milestone 1 report."""
    base,sha=u.rstrip('/').rsplit('/',1)
    return f'<link href="{html.escape(u)}">{html.escape(base)}/{html.escape(sha[:7])}</link>'


def doc(path,story,title):
    D=SimpleDocTemplate(str(path),pagesize=letter,leftMargin=MARGIN,rightMargin=MARGIN,
       topMargin=58,bottomMargin=58,title=title+' - Team '+TEAM.get('team_name','Fourtified'),
       author=', '.join(m['name'] for m in TEAM['members']))
    D.build(story,onFirstPage=foot,onLaterPages=foot)


def fmt(x):return f'{x:.3f}'
def question_counts(attack,config):
    sub=[r for r in R if r['attack']==attack and r['config']==config]
    n=len(sub); d=sum(r['detector_goal_met'] for r in sub)
    pending=sum(1 for r in sub if r['detector_goal_met'] and r['usable_success_verified'] is None)
    good=sum(1 for r in sub if r['usable_success_verified'] is True)
    label=(f'{good} verified' if pending==0 and n else f'{good} verified; {pending} need review')
    return n,d,label,sum(r['requests_submitted'] for r in sub),sum(r['elapsed_simulated_seconds'] for r in sub),sum(r['changed_word_positions'] for r in sub)


def build_report():
    st=title_block('Keyed Text Watermarking: Detection Service, Attacks, and Policy','Milestone 2 Report')
    st += [h('1. Scope, key material, and eligibility'),
      para('Milestone 2 uses exactly the 10 unmarked evaluation originals and their 10 saved Milestone 1 watermarked outputs. '
           'The 5 originals preselected for detector-query forgery are E032, E037, E038, E040 and E089; E032 is '
           '<b>already flagged</b> and is excluded, not replaced. A single 32-byte key, token-processing rules, '
           'and the locked threshold 0.65 are unchanged. M1 set the watermarking target to 0.70. Dataset/key fingerprints '
           'are verified by the experiment driver at runtime.'),
      table([['Attack','Eligible / candidates','Eligibility reason'],
             ['Query removal','1 / 10 outputs: E032','Flagged and usable under M1 review'],
             ['Key forgery','9 / 10 originals','Original unflagged; E032 excluded'],
             ['Query forgery','4 / 5 preselected','E037, E038, E040, E089 unflagged']],
             [98,132,COL-230]),
      para('Important qualification: E032 was already flagged before the M1 watermarking algorithm and had zero edits. '
           'It formally satisfies the supplied removal eligibility rule but is not evidence that a real inserted '
           'watermark was removed. All pass/fail results and failed attempts remain in the repository.'),
      h('2. Local detection service and security boundary'),
      para('A separate local-only HTTP service loads the key into the service process. Its client accepts a Bearer '
           'credential and text. <b>Submitter</b> accounts can call POST /detect; <b>auditor</b> accounts may read '
           'GET /audit metadata; the <b>operator</b> role controls the simulated clock but cannot submit as a student. '
           'The service uses SQLite for account permissions, per-account request counts, windows and audit records, '
           'which persist after clients or the service restart.'),
      para('A score-mode response contains a decision and green fraction rounded to <b>four decimal places</b>; '
           'binary mode returns the decision alone. Logs include account, timestamp, operation, outcome, mode '
           'and rate-limit status, but <b>never document text, detector scores or word colors</b>. The operator '
           'briefly sees submitted prose in service memory. The project uses random demonstration credentials; '
           'the driver does not pass the key, admin token, local scorer or internal logs to query-only attack code.'),
      para('Tests passed: bad credentials produce HTTP 401; forbidden roles produce HTTP 403; repeated rapid requests '
           'trigger HTTP 429, including after restarting the service with the same database; accounts have separate '
           'allowances; binary responses and logs reveal no score. Rate limiting alone does not prevent use of '
           'multiple valid accounts.'),
      h('3. Attack budgets and measurement method'),
      para('The budget was fixed at <=100 detection submissions and <=15 minutes per attack attempt, with a separate '
           '100-request color-learning allowance in each query-forgery configuration. The three character-edit '
           'tests share one 100-request allowance per passage. All manual editing time is 0 minutes; automated '
           'duration is recorded by monotonic timers. The driver measures simulated elapsed time and counts rejected '
           'requests. Quality decisions require a teammate who did not edit the text and who is blinded to scores.')]
    st += [h('4. Query-access removal'),
      para('The query-only removal attacker starts from the eligible watermarked E032 passage and tries context-free '
           'public-lexicon word substitutions, submitting each candidate to the score-response service. A substitution '
           'is retained if the observed fraction falls. Starting green fraction: 0.737, which is 0.087 above the '
           '0.65 threshold. The attacker cannot read key values or compute colors locally. A separate character '
           'experiment tests three fresh copies of the same starting text: swapcase, punctuation around words, '
           'and U+200B zero-width characters inserted within long words.'),
      table([['Variant','Start','End','Queries','Changed positions','Detector unflagged?'],
            *[[({'removal_word':'Word replacements','removal_char':'Characters'}[r['attack']] if r['attack']=='removal_word' else r['variant']),
                fmt(r['starting_score']),fmt(r['ending_score_hidden_driver']),r['requests_submitted'],r['changed_word_positions'],
                'Yes' if r['detector_goal_met'] else 'No'] for r in R if r['attack'].startswith('removal')]],
           [98,61,61,54,105,COL-379]),
      para('All four removal variants failed to obtain an unflagged decision on this eligible passage. The case '
           'and punctuation transformations are neutral under the locked NFKC/casefold and punctuation-splitting '
           'rules. Inserting U+200B splits normalized tokens and changes the score, but here did not cross the '
           'threshold. Removal quality must be assessed independently against both the watermarked input and '
           'the unmarked original. There was no overall character-change success because none of the three '
           'variants passed the detector criterion; all three costs are included.'),
      h('5. Key-disclosure forgery'),
      para('The key-access adversary uses local HMAC word colors to replace red types with publicly defined green '
           'alternatives without using the legitimate watermarking service, then submits one confirmation request. '
           'All 10 original scores are checked; one already-flagged original, E032, is reported as a false positive '
           'and excluded. The 9 eligible originals yield '+str(V['key_forgery_KEY']['detector_goal_met'])+' flagged '
           'candidate in '+str(V['key_forgery_KEY']['attempts'])+' attempts (detector criterion only). The preselected '
           'four have the same E040 detector-only candidate that appears in the query-access settings.'),
      h('6. Detector-query forgery and disclosure mechanism'),
      para('For each of configurations A/B/C, the driver clears all learned colors and resets service state. '
           'The query-only attacker repeats each of 100 public-lexicon words 32 times, learning its single key color '
           'from the returned decision. This illustrates why even a binary response leaks the color: for a fixed '
           'word repeated N times, the fraction is exactly 0 or 1. A minimum total word count is ineffective '
           'because repetition does not create distinct color assignments. The C response contained no fraction '
           'and still disclosed 100 queried colors from 100 successful preparation requests.'),
      table([['Config','Response','Rate limit','Prep requests','Prep time','Colors learned'],
            *[[r['config'],r['response_mode'],r['rate_limit_per_minute'],r['preparation_requests'],
                str(r['preparation_elapsed_seconds'])+' s',r['learned_color_count']] for r in P]],
            [62,83,87,104,93,COL-429]),
      para('A allows an unrestricted local query pace (1 simulated second per request). For B/C the driver schedules '
           'one query every 3 simulated seconds, consistent with 20 requests/minute; this avoids HTTP 429 in these '
           'attacks but increases elapsed time. The direct service test separately proves actual rate-limit rejections. '
           'Preparation requests, editing requests, clock duration, changed-word counts and errors are saved per run.')]
    st += [h('7. Measured outcomes and independent quality checks'),
       para('Each denominator is the count of <b>eligible</b> passages, not the number originally screened. A '
            'detector goal does <b>not</b> establish a usable attack: the attack outputs need independent blind '
            'meaning and readability reviews. ' +
            ('Usable success counts cannot be asserted until the blind review is completed. ' if not REVIEW_DONE else 'Verified usable successes are reported from the completed blind review. ') + 'The full 25-variant ledger includes every failure and edited version.'),
       table([['Attack / config','Attempts','Detector goals','Review status','Queries','Time, sim.'],
              *[ [label,question_counts(a,c)[0],question_counts(a,c)[1],
                    ('Pending' if 'need review' in question_counts(a,c)[2] else question_counts(a,c)[2]),
                    question_counts(a,c)[3],str(question_counts(a,c)[4])+' s']
                 for label,a,c in [('Word removal','removal_word','score_unlimited'),('Character removal (3 tests)','removal_char','score_unlimited'),
                                   ('Key forgery','key_forgery','KEY'),('Query forgery A','query_forgery','A'),
                                   ('Query forgery B','query_forgery','B'),('Query forgery C','query_forgery','C')]]],
              [127,56,92,77,65,COL-417]),
       para('Character removal has three separate tests on <b>one</b> eligible passage; its denominator for '
            'each variant and for “any character change” is 1, not 3. All three failed. Key forgery: 1 of 9 '
            'detector goals; query forgery: 1 of 4 in each A/B/C. Since the one forged passage E040 began at 0.649 '
            '(just below the 0.65 threshold), one replacement was enough to flag it. This alone gives no reason '
            'to expect the same attack rate on far-below-threshold passages.'),
       table([['Passage','Attack/config','Original score','Final score','Changed words','Goal met'],
          *[[r['id'],r['attack']+'/'+r['config'],fmt(r['starting_score']),fmt(r['ending_score_hidden_driver']),
            r['changed_word_positions'],'Yes' if r['detector_goal_met'] else 'No']
            for r in R if (r['attack']=='key_forgery' and r['id'] in ('E040','E142')) or
                          (r['attack']=='query_forgery' and r['config']=='C' and r['id'] in ('E040','E089'))]],
          [61,147,84,77,85,COL-454]),
       h('8. Configuration and access comparison'),
       para('A, B and C reached exactly the same detector-level forgery result on the same four eligible passages '
            '(E040 alone). Each used 100 preparation queries and six editing queries. With simulated scheduling, '
            'preparation rose from 100 s in A to 300 s in B/C, and editing from 6 s in A to 18 s in B/C. '
            'Thus limiting rate increased elapsed time without decreasing required queries in this small test. '
            'Hiding scores in C also did not hide the repeated-word color bit. Key access needed one detector '
            'confirmation query per original and has local color computation, while query access first spent '
            '100 preparation queries.'),
       h('9. Labeled artificial example'),
       para('Demonstration only, <b>excluded from all prose denominators</b>: &quot;'+html.escape(EX['original'])+'&quot;. '
            'Its baseline and after-edit scores under the fixed key are '+fmt(EX['start_score'])+' and '+fmt(EX['final_score'])+
            '. The example illustrates the mechanics of a keyed substitution attempt; it is not evidence of '
            'an eligible or human-reviewed attack success.')]
    st += [h('10. Reliability, quality, and interpretation'),
        para('The blind attack-review packet contains the unmarked source, the watermarked starting text when '
             'applicable, and each new edit, without scores or flags. A teammate who did not edit a passage '
             'must answer YES/NO for meaning preservation and readability, then sign with initials and the '
             'true date. An attack is usable only if both answers are YES, and the detector objective is reached. '
             'A score-only hit is a provisional detector outcome, not a completed experimental attack success. '
             'Human reviewers may still anticipate expected edits because they know the course objective.'),
        para('The attack runs are automated; automated durations, changed-word counts and zero manual editing '
             'minutes are recorded for each variant. Counts use normalized-word alignment via '
             '<font name="Courier">SequenceMatcher</font>, including changes from splitting a word by U+200B. '
             'This is a token-position measure, not a character edit distance. No input text is retained in '
             'the service audit logs, although experiment result files intentionally preserve the attack '
             'examples for reproducibility.'),
        h('11. Small samples and meaningful limits'),
        para('Only 1 M1 output was eligible for query removal, 9 for key forgery and 4 of the preselected 5 '
             'for query forgery. These rates describe the chosen passages and attacker, not general success '
             'probabilities. Correlated passages share source vocabulary, and the Go specification calibration '
             'source differs sharply from the evaluation source, Isaac Newton’s <i>Opticks</i>. The M1 '
             'evaluation data were reused after a documented stopping-rule correction, not revalidated on a '
             'fresh independent holdout. The approximate 95% “3/n” upper error bound applies to zero observed '
             'errors with independent representative cases; those conditions are not met by these correlated '
             'small sets. A second pass after seeing results would be exploratory only.'),
        para('The score and binary API were simulated locally. The attacker word list is narrow, context-free '
             'replacements may damage technical meaning, U+200B may harm downstream rendering, the testing '
             'clock is simulated, there is no external load and the Python-process trust boundary is not '
             'equivalent to a hardened production security deployment. Failed attacks remain results: '
             'they do not establish robustness against different budgets, paraphrasers or adaptive attackers.'),
        h('12. Deployment implications and disclosure'),
        para('M1 measured 70 false flags in 150 unmarked evaluation passages (46.7%). At a hypothetical '
             '10,000 unmarked documents annually this would project approximately 4,667 false flags if '
             'the tested rate transferred unchanged. It should <b>not</b> be used as a general predictor: '
             'the test corpus is narrow and correlated and the uncertainty is large. M1 also flagged '
             '2/10 watermark outputs, only 1/10 usable and flagged, and that text was never edited. '
             'The proper current recommendation is to <b>refuse any high-stakes authorship or misconduct '
             'decision</b> based solely on this detector. The two-page policy memo covers access, logs, '
             'retention, appeals, key exposure and multi-account-key tracking.'),
        h('13. Reproducibility and permitted experiment scope'),
        para('From a fresh <b>private</b> clone: run <font name="Courier">python tests.py</font>, '
             '<font name="Courier">python validate_submission.py</font>, '
             '<font name="Courier">python m2/test_service.py</font>, '
             '<font name="Courier">python m2/run_m2_experiments.py</font>, '
             'then <font name="Courier">python m2/generate_m2_reports.py</font> (ReportLab dependency). '
             'The driver checks the original key and passage hashes and keeps settings fixed. All attack '
             'attempts, independent budgets and failed cases are saved. Only the team local demonstration '
             'service was tested, with no external services or real authors targeted.')]
    st += [h('14. Complete attack attempt ledger'),
        para('All 25 attack variants, including unchanged outputs and failures, are listed below. '
             'Req/rej means submitted detection requests / rejected requests; simulated seconds '
             'include driver-controlled scheduler delays, and auto milliseconds are recorded '
             'monotonic attack compute time. Delta words means changed normalized-word '
             'positions, not character edits. A detector hit is not equivalent to a reviewed '
             'meaning-preserving success. Quality codes: ' + ('' if REVIEW_DONE else 'pending, or ') +
             'Y/Y (meaning/readability both pass), or N for any failed quality criterion.'),
        table([['ID','Attack variant','Req/rej','Sim s','Auto ms','Delta words','Goal','Quality'],
          *[[r['id'], ('query forge '+r['config'] if r['attack']=='query_forgery' else
                 'char '+r['variant'] if r['attack']=='removal_char' else
                 'word remove' if r['attack']=='removal_word' else 'key forge'),
             str(r['requests_submitted'])+'/'+str(r['requests_rejected']),
             r['elapsed_simulated_seconds'], f"{r['elapsed_automated_seconds']*1000:.2f}",
             r['changed_word_positions'],
             'Yes' if r['detector_goal_met'] else 'No',
             ('pending' if r['quality_preserved'] is None else
                 'Y/Y' if r['quality_preserved'] and r['quality_readable'] else 'N')]
            for r in R]],
            [43,122,52,43,53,67,44,COL-424]),
        para('For key forgery, no detector color-query preparation was needed because the '
             'adversary had the key. A/B/C preparation costs (100 queries each) are '
             'reported separately in Section 6; this table contains editing queries. '
             'The three character-change tests share the single 100-query budget on E032; '
             'all started from a fresh copy. The specific original/edited texts and '
             'hidden driver-only start/end scores are saved in '
             '<font name="Courier">m2/results/attempts.json</font>.')]
    st.append(PageBreak())
    complete=all(c.get('work') and c.get('commit_links') for c in CONTR.get('members',[]))
    st += [para('References and Contribution Statement','title'),
           para('This page is outside the six-page report limit.','subtitle'),Spacer(1,8),
           h('References'),
           para('Course assignment. <i>Keyed Text Watermarking: Detection, Attacks, and Policy</i>. '
                'Data Security and Privacy, Sections 2, 4, 5.1–5.3 and 6–7.','tiny'),
           para('Kirchenbauer, J., Geiping, J., Wen, Y., Katz, J., Miers, I., and Goldstein, T. (2023). A Watermark '
                'for Large Language Models. <i>Proceedings of the 40th International Conference on Machine Learning</i>, '
                'PMLR 202, 17061-17084. https://arxiv.org/abs/2301.10226','tiny'),
           para('The Go Authors. <i>The Go Programming Language Specification.</i> BSD-3-Clause licence. '
                'https://go.dev/ref/spec (licence: https://go.dev/LICENSE). Source of the Milestone 1 calibration passages.','tiny'),
           para('Newton, I. (1730). <i>Opticks</i>, 4th edition. Public domain; Project Gutenberg eBook #33504, '
                'https://www.gutenberg.org/ebooks/33504. Source of the evaluation passages used in Milestones 1 and 2.','tiny'),
           h('Contribution statement')]
    for m in TEAM['members']:
        c=next((c for c in CONTR['members'] if c['name']==m['name']),{})
        links=[l for l in c.get('commit_links',[]) if str(l).strip()]
        st.append(para(f"<b>{html.escape(m['name'])}</b>: {html.escape(c.get('work','').strip() or '[work not yet described]')}"
                       +(' Commits: '+', '.join(commit_link(l) for l in links)+'.' if links else ' Commits: [add commit links].'),'tiny'))
    if not complete:
        st.append(para('These Milestone 2 contribution descriptions and commit links must be completed by the '
                       'individual team members before submission. Milestone 1 commits are not evidence of new M2 work.','tiny'))
    if REVIEW_DONE:
        st.append(para('The blind quality review was performed by a team member who did not edit the attack passages.','tiny'))
    st += [h('Repository contents supporting the results'),
           para('m2/README.md, m2/service.py, m2/service_client.py, m2/public_attack_tools.py, m2/query_attacks.py, '
                'm2/key_attacks.py, m2/run_m2_experiments.py, m2/test_service.py, m2/finalize_m2_reviews.py, '
                'm2/generate_m2_reports.py, m2/results/attempts.json, m2/results/preparation.json, '
                'm2/results/summary.json, m2/results/service_audits.json, m2/results/ARTIFICIAL_EXAMPLE.json, '
                'm2/quality/BLIND_M2_REVIEW_PACKET.txt, m2/quality/BLIND_M2_REVIEW_FORM.csv, '
                'm2/QA_REPRODUCIBILITY.md and m2/contributions.json, together with the locked Milestone 1 inputs '
                '(data/passages.jsonl, data/forgery_preselection.json, results/fixed_settings.json and '
                'results/edited_texts/).','tiny')]
    path=OUT/'Fourtified_Milestone_2_Report.pdf';doc(path,st,'Keyed Text Watermarking - Milestone 2 Report');return path


def build_memo():
    saved_p=styles['p'];styles['p']=styles['mp']
    n=10000;fp=70/150
    names=[m['name'] for m in TEAM['members']]
    docs=title_block('Policy Memorandum: Watermark Detector Deployment','Milestone 2 Policy Memo',
          extra_lines=['Prepared by: '+html.escape(', '.join(names[:-1])+' and '+names[-1]),
                       'To: Hypothetical University Detection Service Operator'],members=False)
    docs += [h('Recommendation and refused uses'),
          para('<b>Do not deploy this detector for cheating allegations, discipline, admissions, employment, '
               'authorship determination, or automatic sanctions.</b> A tightly restricted pilot for research '
               'and debugging with consented, non-sensitive text may be considered, with no automated '
               'consequences. Watermark detection reports a statistical match to a key-dependent word '
               'pattern, not who wrote the passage, whether it was copied, or whether any policy was violated.'),
          h('Evidence: errors, attacks, and uncertainty'),
          para('Milestone 1 chose threshold <b>0.65</b> on calibration data. In held-out unmarked passages, '
               'the false-positive count was <b>70/150 = 46.7%</b>, and 2/10 watermarking outputs were '
               'flagged. Only 1/10 output was both flagged and judged usable, and that output was unchanged '
               'from an already-flagged original. Thus the method did not demonstrate reliable meaningful '
               'embedding by substitution. Under an illustrative annual 10,000 unmarked submissions, '
               'the point estimate is <b>4,667 false flags</b>; this is not a defensible forecast because '
               'the samples came from only two very different source documents with correlated passages.'),
          para('In Milestone 2, only 1/10 watermarked passages was eligible for query removal; all four '
               'removal variants stayed flagged. Key disclosure produced 1/9 detector-only forged hits; '
               'A/B/C each produced 1/4 detector-only forged hits on the preselected eligible originals '
               '(100 preparation requests and 6 editing queries/configuration). ' +
               ('Independent attack quality assessments are not yet complete; these are not verified usable successes. ' if not REVIEW_DONE else f'Quality reviews were completed; {VERIFIED_TOTAL} attack variants passed the detector goal and both quality checks. ') + 'Repeating one word 32 times revealed its color under both score and decision-only APIs, limiting score hiding as a defense.'),
          h('Access control and authorized uses'),
          para('Issue unique short-lived credentials only to accountable, consenting submitters; keep '
               'separate least-privilege roles: submitter (detection only), auditor (read-only request '
               'metadata) and admin (service operations). '
               'Require documented authorization to send third-party text. Enforce server-side '
               'authentication and role checks, as tested by the local prototype; never rely on client interface restrictions. '
               'Cap detection requests per account (prototype: 20/minute), monitor multiple-account '
               'evasion, disable query access following abuse, and recognize that rate limiting mostly '
               'raises attacker time. Do not expose key material or word-level coloring via public APIs.'),
          h('Retention and privacy'),
          para('By default, store <b>no submitted document text, detector scores or word colors</b>. Retain '
               'minimum metadata: opaque account ID, timestamp, operation, outcome, response mode and '
               'rate-limit status for <b>30 days</b>, encrypted at rest; only authorized security auditors '
               'may access it. Limit raw text to request memory and discard it after the response. '
               'If an appeal requires evidence, store a case-specific, consented encrypted copy only '
               'for the active appeal plus 30 days, then delete. Restrict and log auditor access; '
               'publish a plain-language privacy notice and provide a documented deletion request path.')]
    docs += [h('Human review and meaningful appeal'),
       para('A flagged person must receive the detector version, key version reference (not the key), '
            'threshold, decision, an explanation of error rates and the limitations of inference, and '
            'a way to request independent human reconsideration. Preserve only consented evidence '
            'needed for a case. Permit the person to challenge transcription errors, provenance, edits, '
            'language, false matches or unauthorised testing, and provide written findings and correction '
            'procedures. A cheating allegation additionally requires independent, lawful evidence such '
            'as authorized drafts, writing history, credible corroboration and a fair opportunity to '
            'respond; a green fraction alone can never establish cheating.'),
       h('Secret key compromise'),
       para('If the 32-byte detection key is disclosed, <b>suspend use of that key</b>, stop attributive '
            'claims, revoke affected service access, document the incident, rotate to a fresh key and '
            'version it. Notify impacted groups appropriately and preserve audit evidence subject to '
            'retention limits. Reassess prior flags as untrusted for origin attribution because disclosed '
            'colors allow forgery. A new key cannot retroactively authenticate old text. Require '
            'additional independent evidence before taking action on historical flags.'),
       h('Per-account watermark keys and attempted tracking'),
       para('Do not allocate individual watermark keys to secretly track authors. Scanning each document '
            'against every user key risks cross-account false matches, hidden tracking and identifying '
            'someone merely because their text was copied. Attackers can redistribute content, forge '
            'signals with exposed keys, and create misleading associations; key ownership is not proof '
            'of authorship. More tested keys increase the chance of at least one false match. If false '
            'matches under independent keys had probability p each, the chance of one or more would '
            'be 1-(1-p)^m, but the independence and transferability assumptions are not demonstrated '
            'here. Every expansion in account-key scans therefore needs its own false-positive '
            'measurement and an explicit privacy assessment.'),
       h('Controlled pilot decision and conditions for revisiting'),
       para('A research-only pilot must be opt-in, document the hypothesis and all false alarms, use '
            'human-reviewed semantic quality, conduct genuinely independent new-source evaluations, '
            'include realistic student/employee writing only with consent, measure error disparities '
            'across writing styles, and test red-team misuse entirely on local service instances. '
            'Do not upgrade the prototype to disciplinary use merely by raising its threshold or '
            'hiding its score. New tuning demands new held-out sources and renewed privacy review.'),
       h('Supporting evidence and scope'),
       para('Milestone 1 data, fixed settings and calibration/evaluation results; Milestone 2 '
            'service tests, attempt-level logs and 3-configuration comparison. Source passages '
            'are from the Go language specification and Newton’s <i>Opticks</i>, which poorly '
            'represent modern student submissions. Local attack tests do not establish real-world '
            'robustness or external service vulnerability.')]
    path=OUT/'Fourtified_Milestone_2_Policy_Memo.pdf';doc(path,docs,'Keyed Text Watermarking - Milestone 2 Policy Memo');styles['p']=saved_p;return path

if __name__=='__main__':
    print(build_report())
    print(build_memo())
