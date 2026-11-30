"""Validate *real independent* M2 blind review; never fill or infer review data."""
import csv,json
from datetime import date
from pathlib import Path
HERE=Path(__file__).resolve().parent
R=HERE/'results'; Q=HERE/'quality'

def main():
    attempts=json.loads((R/'attempts.json').read_text(encoding='utf-8'))
    # utf-8-sig also accepts the byte-order mark Excel adds when saving as "CSV UTF-8".
    rows=list(csv.DictReader((Q/'BLIND_M2_REVIEW_FORM.csv').open(newline='',encoding='utf-8-sig')))
    if len(rows)!=len(attempts):raise ValueError('Expected exactly one review per attack attempt')
    byid={r['review_id']:r for r in rows}
    if len(byid)!=len(rows):raise ValueError('Duplicate review_id')
    if set(byid)!={f'M2-{n:03d}' for n in range(1,len(attempts)+1)}:raise ValueError('Missing/extra review_id')
    for n,att in enumerate(attempts,1):
        r=byid[f'M2-{n:03d}']
        if r['passage_id']!=att['id'] or r['attack_variant']!=att['attack']+'_'+att['variant']:
            raise ValueError('Incorrect passage or variant at row '+str(n))
        if r['meaning_preserved_yes_no'] not in ('yes','no') or r['readable_yes_no'] not in ('yes','no'):
            raise ValueError('Incomplete YES/NO at row '+str(n))
        if not r['reviewer_initials'].strip():raise ValueError('Reviewer initials missing at row '+str(n))
        try:date.fromisoformat(r['review_date'].strip())
        except ValueError:raise ValueError('review_date must be YYYY-MM-DD (e.g. 2026-12-01) at row '+str(n)+
                                           f", found {r['review_date']!r}; Excel may have reformatted it") from None
        att['quality_preserved']=r['meaning_preserved_yes_no']=='yes'
        att['quality_readable']=r['readable_yes_no']=='yes'
        att['usable_success_verified']=att['detector_goal_met'] and att['quality_preserved'] and att['quality_readable']
    (R/'attempts.json').write_text(json.dumps(attempts,indent=2,ensure_ascii=False),encoding='utf-8',newline='\n')
    summary=json.loads((R/'summary.json').read_text(encoding='utf-8'))
    summary['review_status']='Completed by teammate; review date/identity attestations are supplied by team, not independently authenticated in code'
    for key,record in summary['counts'].items():
        a=[x for x in attempts if (x['attack']+'_'+x['config'])==key]
        record['verified_usable_successes']=sum(x['usable_success_verified'] for x in a)
        record['verified_usable_success_rate']=(record['verified_usable_successes']/len(a) if a else None)
    (R/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8',newline='\n')
    print('Valid M2 reviews:',len(rows),'Saved verified usable attack success counts; regenerate PDFs.')
if __name__=='__main__':main()
