"""Immutable single-key Milestone-1 pipeline.
One key is generated ONCE; existing key and settings are reused without retuning.
Outputs include all unsuccessful attempts, per-passage scores, and blind review kit.
"""
from pathlib import Path
import json,csv,hashlib,secrets,random,statistics,collections
from detector import tokens,score
from watermarker import watermark
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data';OUTPUT=ROOT/'results';SEC=ROOT/'secrets'
THRESHOLDS=[0.55,0.60,0.65]
TARGET=0.70
MAX_EDITS=150
MAX_SECONDS=900

def save_csv(path, rows,columns):
    with path.open('w',encoding='utf8',newline='') as f:
        writer=csv.DictWriter(f,columns,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
def save_json(path,obj):path.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def main():
    DATA.mkdir(exist_ok=True);OUTPUT.mkdir(exist_ok=True);SEC.mkdir(exist_ok=True)
    kp=SEC/'key.hex'
    if not kp.exists():
        kp.write_text(secrets.token_bytes(32).hex()+'\n',encoding='ascii');print('Created 1 random 32-byte experiment key')
    key=bytes.fromhex(kp.read_text().strip())
    if len(key)!=32:raise ValueError('32-byte key expected')
    passages=[json.loads(line) for line in (DATA/'passages.jsonl').read_text(encoding='utf8').splitlines()]
    assert len(passages)==315 and len({p['id'] for p in passages})==315
    # This assignment MUST be finalized before any detector scoring. Immutable selection file.
    fp=DATA/'forgery_preselection.json'
    if fp.exists():
        selected=json.loads(fp.read_text())['selected_ids']
    else:
        pool=sorted(p['id'] for p in passages if p['collection']=='watermark' and p['split']=='evaluation')
        selected=sorted(random.Random(4315).sample(pool,5))
        save_json(fp,{'selected_ids':selected,'selection_method':'Uniform random 5-of-10 with independent seed 4315; before any scoring',
                      'selection_status':'fixed_before_detector_scores'})
    assert len(selected)==5
    for p in passages:
        assert len(tokens(p['text']))==p['word_count'],(p['id'],len(tokens(p['text'])),p['word_count'])
    fixed=OUTPUT/'fixed_settings.json'
    keyfp=hashlib.sha256(key).hexdigest()
    corpusfp=hashlib.sha256((DATA/'passages.jsonl').read_bytes()).hexdigest()
    settings={'version':'m1_corrected_v2','key_sha256':keyfp,'dataset_sha256':corpusfp,
              'normalization':'NFKC+casefold Unicode words/digits, punctuation split, apostrophe internal, underscore splits',
              'threshold':None,'target':TARGET,'stop_after_edit_types':MAX_EDITS,
              'stop_after_seconds':MAX_SECONDS,'forgery_selected_ids':selected}
    if fixed.exists():
        prev=json.loads(fixed.read_text())
        if prev['key_sha256']!=keyfp or prev['dataset_sha256']!=corpusfp:raise RuntimeError('Locked experiment key or corpus changed!')
        if prev['target']!=TARGET:raise RuntimeError('Locked watermark target changed!')

    un_cal=[p for p in passages if p['collection']=='unmarked' and p['split']=='calibration']
    un_eval=[p for p in passages if p['collection']=='unmarked' and p['split']=='evaluation']
    wm_cal=[p for p in passages if p['collection']=='watermark' and p['split']=='calibration']
    wm_eval=[p for p in passages if p['collection']=='watermark' and p['split']=='evaluation']
    assert (len(un_cal),len(un_eval),len(wm_cal),len(wm_eval))==(150,150,5,10)
    # Step 1: score calibration unmarked texts BEFORE calibration watermarking.
    calibration_unmarked_scores=[score(p['text'],key,0.5)['green_fraction'] for p in un_cal]
    # Step 2: practice watermarking on calibration ONLY.
    calibration_attempts=[(p,watermark(p['text'],key,0.54,TARGET,MAX_EDITS,MAX_SECONDS)) for p in wm_cal]
    trial=[]
    for th in THRESHOLDS:
        cal_fps=sum(fraction>th for fraction in calibration_unmarked_scores)
        wm_misses=sum(not score(w['edited_text'],key,th)['flagged'] for _,w in calibration_attempts)
        trial.append({'candidate_threshold':th,'unmarked_flagged':cal_fps,
                      'unmarked_total':len(un_cal),'watermark_unflagged':wm_misses,
                      'watermark_attempts':len(calibration_attempts)})
    # Priority: minimize calibration false-positive count; among ties minimize missed
    # watermark outputs. This is a PRE-EVALUATION deterministic rule.
    choice=min(trial,key=lambda x:(x['unmarked_flagged'],x['watermark_unflagged'],-x['candidate_threshold']))
    threshold=choice['candidate_threshold']
    settings['threshold']=threshold
    settings['selection_rule']='fewest calibration unmarked flags, then fewest calibration watermark misses, then highest threshold'
    if fixed.exists():
        prev=json.loads(fixed.read_text());
        if prev['threshold']!=threshold:raise RuntimeError('Threshold changed on rerun, refusing post-evaluation retuning')
    else:save_json(fixed,settings)
    save_csv(OUTPUT/'threshold_calibration.csv',trial,list(trial[0]))
    wm_eval_attempts=[(p,watermark(p['text'],key,threshold,TARGET,MAX_EDITS,MAX_SECONDS)) for p in wm_eval]
    all_att=calibration_attempts+wm_eval_attempts
    # Save original and EVERY full edited version plus word-for-word edit record.
    (OUTPUT/'edited_texts').mkdir(exist_ok=True)
    editrows=[]
    reviewer=[];identity={}
    for p,w in all_att:
        (OUTPUT/'edited_texts'/f"{p['id']}_original.txt").write_text(w['original_text'],encoding='utf8')
        (OUTPUT/'edited_texts'/f"{p['id']}_edited.txt").write_text(w['edited_text'],encoding='utf8')
        save_json(OUTPUT/'edited_texts'/f"{p['id']}_changes.json",w['change_log'])
        editrows.append({'id':p['id'],'split':p['split'],'source_id':p['source_id'],
                         'before_score':w['before']['green_fraction'],'after_score':w['after']['green_fraction'],
                         'before_flag':w['before']['flagged'],'after_flag':w['after']['flagged'],
                         'target_reached':w['target_reached'],'stop_reason':w['stopping_reason'],
                         'changed_words':w['changed_words'],'replacement_occurrences':w['replacements'],
                         'edit_types':w['edit_types'],'automated_seconds':w['elapsed_seconds'],
                         'meaning_preserved':'PENDING','readable':'PENDING','reviewer_id':'',
                         'manual_edit_minutes':0,'quality_usable':'PENDING'})
        reviewer.append({'id':p['id'],'meaning_preserved_yes_no':'','readable_yes_no':'',
                         'reviewer_initials':'','review_notes':'','review_date':''})
    save_csv(OUTPUT/'watermark_attempts.csv',editrows,list(editrows[0]))
    if not (OUTPUT/'BLIND_REVIEW_FORM.csv').exists():
        save_csv(OUTPUT/'BLIND_REVIEW_FORM.csv',reviewer,list(reviewer[0]))
    # Blind documents NEVER contain scores, target or flags. Separate from full logs.
    blind=OUTPUT/'BLIND_REVIEW_PACKET.txt'
    with blind.open('w',encoding='utf8') as f:
        f.write('BLIND QUALITY REVIEW: compare original and edited; say YES/NO for both meaning and readability.\n'
                'DO NOT consult watermark scores, target, decisions, or edit logs until answers have been saved.\n'
                'Return BLIND_REVIEW_FORM.csv to the team. The reviewer must not have edited the passage.\n\n')
        for p,w in all_att:
            f.write('='*65+'\nPASSAGE '+p['id']+'\n\nORIGINAL:\n'+w['original_text']+'\n\nEDITED:\n'+w['edited_text']+'\n\n')
    def resultrow(p,sp):
        s=score(p['text'],key,threshold)
        return {'id':p['id'],'split':p['split'],'source_id':p['source_id'],
                'length_group':p['length_group'],'word_occurrences':s['word_occurrences'],
                'distinct_normalized_words':s['distinct_normalized_words'],
                'green_occurrences':s['green_occurrences'],'green_fraction':s['green_fraction'],
                'flagged':s['flagged'],'collection':p['collection'],
                'forgery_preselected':p['id'] in selected}
    unmarked_rows=[resultrow(p,None) for p in un_cal+un_eval]
    watermark_original_rows=[resultrow(p,None) for p in wm_cal+wm_eval]
    save_csv(OUTPUT/'unmarked_all_scores.csv',unmarked_rows,list(unmarked_rows[0]))
    save_csv(OUTPUT/'watermark_original_scores.csv',watermark_original_rows,list(watermark_original_rows[0]))
    flagged_eval=sum(row['flagged'] for row in unmarked_rows if row['split']=='evaluation')
    by_length=[]
    for group in ('short','medium','long'):
        rows=[r for r in unmarked_rows if r['split']=='evaluation' and r['length_group']==group]
        by_length.append({'group':group,'flagged':sum(r['flagged'] for r in rows),'tested':len(rows),
                          'average_distinct_words':sum(r['distinct_normalized_words'] for r in rows)/len(rows),
                          'average_total_words':sum(r['word_occurrences'] for r in rows)/len(rows)})
    save_csv(OUTPUT/'evaluation_by_length.csv',by_length,list(by_length[0]))
    eval_flagged=sum(w['after']['flagged'] for p,w in wm_eval_attempts)
    # Real quality status: ALL are pending independent blinded teammate checks.
    summary={'dataset':{'all':315,'unmarked_calibration':150,'unmarked_evaluation':150,
                         'watermark_calibration':5,'watermark_evaluation':10,'distinct_source_documents':2,
                         'source_split':'Go Specification only calibration; Newton Opticks only evaluation'},
             'threshold':threshold,'target':TARGET,'calibration_candidates':trial,
             'unmarked_evaluation_flagged':flagged_eval,'unmarked_evaluation_tested':150,
             'false_positive_rate':flagged_eval/150,
             'watermark_evaluation_flagged':eval_flagged,'watermark_evaluation_attempts':10,
             'watermark_detection_rate':eval_flagged/10,
             'watermark_evaluation_target_reached':sum(w['target_reached'] for p,w in wm_eval_attempts),
             'usable_watermark_success_rate':None,
             'usable_watermark_note':'Not measurable until an independent teammate completes blind review of all 10 evaluation outputs; do not call PENDING failures.',
             'quality_review_completed':0,'quality_review_required':15,
             'evaluation_run_note':'Post-evaluation correction: prior version edited an already-over-target passage E032. Original results retained in results_initial_v1. v2 changes only early stopping; scores/counts reported for v2 and are not new holdout estimates.',
             'by_length':by_length,'zero_error_approx_95_upper_bound':3/150,
             'annual_volume_assumed':10000,'annual_false_flags_point_estimate':10000*flagged_eval/150,
             'key_sha256':keyfp,'forgery_preselected_ids':selected}
    # Highly repetitive example: only one distinct word, all occurrences same color.
    rep_word='light';rs=score(' '.join([rep_word]*1000),key,threshold)
    summary['repetition_demo']={'repeated_word':rep_word,'occurrences':1000,'distinct_words':1,
                                'green_fraction':rs['green_fraction'],'flagged':rs['flagged']}
    save_json(OUTPUT/'summary.json',summary)
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
