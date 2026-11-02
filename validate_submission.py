"""Milestone-1 technical integrity verification (standard library only)."""
import json,csv,collections,hashlib
from pathlib import Path
from detector import tokens,score
ROOT=Path(__file__).resolve().parent
D=[json.loads(s) for s in (ROOT/'data/passages.jsonl').read_text(encoding='utf8').splitlines()]
R=json.loads((ROOT/'results/summary.json').read_text())
K=bytes.fromhex((ROOT/'secrets/key.hex').read_text().strip())
assert len(K)==32 and hashlib.sha256(K).hexdigest()==R['key_sha256']
assert len(D)==315 and len({r['id'] for r in D})==315 and len({r['text'] for r in D})==315
assert len({r['text'] for r in D if r['collection']=='unmarked'})==300
assert len({r['text'] for r in D if r['collection']=='watermark'})==15
assert all(len(tokens(r['text']))==r['word_count'] for r in D)
counts=collections.Counter((r['split'],r['collection']) for r in D)
assert counts=={('calibration','unmarked'):150,('calibration','watermark'):5,('evaluation','unmarked'):150,('evaluation','watermark'):10}
groups=collections.Counter((r['split'],r['length_group']) for r in D)
assert all(groups[(split,'short')]==60 and groups[(split,'medium')]==55 and groups[(split,'long')]==35 for split in ['calibration','evaluation'])
assert len({r['source_id'] for r in D})==2
assert all(len({r['split'] for r in D if r['source_id']==source})==1 for source in {r['source_id'] for r in D})
limits={'short':(30,99),'medium':(100,199),'long':(200,400),'watermark':(100,200)}
assert all(limits[r['length_group']][0]<=r['word_count']<=limits[r['length_group']][1] for r in D)
selection=json.loads((ROOT/'data/forgery_preselection.json').read_text())
subset={r['id'] for r in D if r['split']=='evaluation' and r['collection']=='watermark'}
assert len(selection['selected_ids'])==5 and set(selection['selected_ids']).issubset(subset)
settings=json.loads((ROOT/'results/fixed_settings.json').read_text())
assert settings['threshold']==R['threshold'] and settings['target']==R['target'] and R['target']>R['threshold']
assert settings['dataset_sha256']==hashlib.sha256((ROOT/'data/passages.jsonl').read_bytes()).hexdigest()
with (ROOT/'results/unmarked_all_scores.csv').open(newline='',encoding='utf8') as f:un=list(csv.DictReader(f))
with (ROOT/'results/watermark_attempts.csv').open(newline='',encoding='utf8') as f:wm=list(csv.DictReader(f))
assert len(un)==300 and len(wm)==15
assert sum(row['flagged']=='True' for row in un if row['split']=='evaluation')==R['unmarked_evaluation_flagged']
assert sum(row['after_flag']=='True' for row in wm if row['split']=='evaluation')==R['watermark_evaluation_flagged']
assert all((ROOT/'results/edited_texts'/f"{row['id']}_original.txt").is_file() for row in wm)
assert all((ROOT/'results/edited_texts'/f"{row['id']}_edited.txt").is_file() for row in wm)
assert all((ROOT/'results_initial_v1').exists() for row in wm)
print('PASS: 315 unique passages, group counts, word lengths, source split, 5 prespecified cases, key, settings, all scores, 15 watermark attempts and archived v1.')
if R['usable_watermark_success_rate'] is None:print('PENDING (must be completed by teammate): blind meaning/readability checks for all 15 edited passages, then update report.')
team=json.loads((ROOT/'team.json').read_text(encoding='utf-8-sig')) if (ROOT/'team.json').exists() else {}
members=[m for m in team.get('members',[]) if str(m.get('name','')).strip()]
readme=(ROOT/'README.md').read_text(encoding='utf-8')
complete=bool(members) and all(str(m.get('work','')).strip() and any(str(l).strip() for l in m.get('commit_links',[])) for m in members)
complete=complete and not any(p in readme for p in ('[Member','COMMIT-LINK','[Commit URL]'))
print(f'Contribution statement complete for {len(members)} members (team.json and README).' if complete
      else 'REMINDER: complete team.json and the README contribution table (work and commit links for every member).')
