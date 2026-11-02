"""Validate independently completed blind review; report usable success. Never fill review outcomes automatically."""
from pathlib import Path
import csv,json
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'results'

def load_csv(file):
 # utf-8-sig accepts files saved by Excel as "CSV UTF-8" (which adds a byte-order mark).
 with (OUT/file).open(newline='',encoding='utf-8-sig') as f:
  rows=[{(k or '').strip():(v or '') for k,v in r.items()} for r in csv.DictReader(f)]
 return [r for r in rows if any(v.strip() for v in r.values())]  # ignore blank rows added by spreadsheets

def finalize():
 reviews=load_csv('BLIND_REVIEW_FORM.csv'); attempts=load_csv('watermark_attempts.csv')
 for r in reviews:r['id']=r.get('id','').strip()
 by_id={r['id']:r for r in reviews}
 assert len(reviews)==15 and len(attempts)==15 and len(by_id)==15
 unknown=[]; completed=0; usable_success=0; usable_count=0; evaluation_total=0
 clean=[]
 # watermark_attempts.csv stores calibration-row flags at the 0.54 practice threshold;
 # recompute every flag at the locked threshold so the verified file is consistent.
 threshold=json.loads((OUT/'fixed_settings.json').read_text(encoding='utf8'))['threshold']
 for w in attempts:
  w['after_flag']=str(float(w['after_score'])>threshold)
  r=by_id[w['id']];meaning=r['meaning_preserved_yes_no'].strip().lower()
  readable=r['readable_yes_no'].strip().lower()
  reviewer=r['reviewer_initials'].strip()
  if meaning not in ('yes','no') or readable not in ('yes','no') or not reviewer:
   unknown.append(w['id']);continue
  completed+=1;usable=(meaning=='yes' and readable=='yes')
  if w['split']=='evaluation':
   evaluation_total+=1
   usable_count+=int(usable)
   usable_success+=int(usable and w['after_flag']=='True')
  clean.append({'id':w['id'],'split':w['split'],'reviewer_initials':reviewer,
                'meaning_preserved':meaning,'readable':readable,'usable':usable,
                'flagged':w['after_flag'],'changed_words':w['changed_words']})
 if unknown:
  print(f'PENDING {len(unknown)} reviews. Unreviewed IDs:', ', '.join(unknown))
  print('No usable watermark success rate will be claimed yet.')
  return 1
 assert completed==15 and evaluation_total==10
 with (OUT/'VERIFIED_quality_results.csv').open('w',newline='',encoding='utf8') as f:
  wr=csv.DictWriter(f,fieldnames=list(clean[0]));wr.writeheader();wr.writerows(clean)
 f=OUT/'summary.json';summary=json.loads(f.read_text())
 summary['quality_review_completed']=completed
 summary['usable_watermark_success_rate']=usable_success/10
 summary['usable_watermark_eval_successes']=usable_success
 summary['usable_watermark_eval_tested']=10
 summary['quality_eval_usable_count']=usable_count
 summary['usable_watermark_note']='Based on completed independent blinded review; see VERIFIED_quality_results.csv'
 f.write_text(json.dumps(summary,indent=2)+'\n')
 print(f'Complete: {completed} quality reviews. Usable flagged evaluation outputs: {usable_success}/10. Usable outputs: {usable_count}/10')
 print('Regenerate report: python generate_report.py')
 return 0
if __name__=='__main__':raise SystemExit(finalize())
