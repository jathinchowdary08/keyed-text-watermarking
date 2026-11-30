"""Isolated Milestone-2 experiment driver: sets simulated time, launches service,
counts queries, keeps keys/hidden scores away from query-only attacker code.
"""
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
import urllib.request
import urllib.error

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
OUT=HERE/'results';OUT.mkdir(exist_ok=True,parents=True)
PRIVATE=HERE/'private';PRIVATE.mkdir(exist_ok=True)
sys.path.insert(0,str(HERE))
sys.path.insert(0,str(ROOT))
from detector import score
from service_client import request
import query_attacks
import key_attacks
from public_attack_tools import changes,tok

THRESHOLD=.65
MODE_CONFIGS={'A':('score',0,1),'B':('score',20,3),'C':('binary',20,3)}


def driver_json(url,token,seconds):
    data=json.dumps({'seconds':seconds}).encode('utf-8')
    req=urllib.request.Request(url+'/__driver/time',data=data,
       headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='POST')
    with urllib.request.urlopen(req,timeout=5) as rsp:
        return json.loads(rsp.read())

class Session:
    def __init__(self,config, mode, limit,clock_step):
        self.config=config;self.mode=mode;self.limit=limit;self.step=clock_step
        self.db=PRIVATE/(f'state_{config}.sqlite')
        if self.db.exists():self.db.unlink()  # driver-only reset between configurations
        for path in (str(self.db)+'-wal',str(self.db)+'-shm'):
            if os.path.exists(path):os.unlink(path)
        self.creds=PRIVATE/(f'credentials_{config}.json')
        accounts=[{'name':'submitter','role':'submitter','token':secrets.token_hex(24)},
                  {'name':'auditor','role':'auditor','token':secrets.token_hex(24)},
                  {'name':'operator','role':'admin','token':secrets.token_hex(24)}]
        self.tokens={a['name']:a['token'] for a in accounts}
        self.creds.write_text(json.dumps({'accounts':accounts},indent=2),encoding='utf-8')
        try:os.chmod(self.creds,0o600)
        except OSError:pass
        self.server=subprocess.Popen([sys.executable,str(HERE/'service.py'),
             '--db',str(self.db),'--credentials',str(self.creds),'--mode',self.mode,
             '--limit',str(self.limit),'--threshold',str(THRESHOLD),'--port','0'],
             cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,bufsize=1)
        ready=self.server.stdout.readline().strip()
        if not ready:
            raise RuntimeError('Service failed to start: '+self.server.stderr.read()[:600])
        self.url='http://127.0.0.1:'+str(json.loads(ready)['port'])
        self.seconds=0;self.submitted=0;self.rejected=0

    def ask(self,text):
        # Attack code cannot advance time. The driver owns the simulated scheduler.
        self.seconds+=self.step
        driver_json(self.url,self.tokens['operator'],self.seconds)
        status,response=request(self.url,self.tokens['submitter'],text)
        self.submitted+=1
        if status!=200:self.rejected+=1
        return status,response

    def close(self):
        try:
            self.server.terminate();self.server.wait(timeout=5)
        except Exception:
            self.server.kill();self.server.wait(timeout=5)
        # Credentials do not belong in the source-controlled package.
        self.creds.unlink(missing_ok=True)
        # The DB contains live demonstration tokens. Delete after audit-summary export.
        self.db.unlink(missing_ok=True)


def m1_data():
    D={x['id']:x for x in map(json.loads,(ROOT/'data/passages.jsonl').read_text(encoding='utf-8').splitlines())}
    selected=json.loads((ROOT/'data/forgery_preselection.json').read_text(encoding='utf-8'))['selected_ids']
    ids=sorted(k for k,v in D.items() if v['split']=='evaluation' and v['collection']=='watermark')
    assert len(ids)==10 and len(selected)==5 and set(selected).issubset(ids)
    text={i:D[i]['text'] for i in ids}
    edited={i:(ROOT/'results/edited_texts'/f'{i}_edited.txt').read_text(encoding='utf-8') for i in ids}
    key=bytes.fromhex((ROOT/'secrets/key.hex').read_text(encoding='utf-8').strip())
    expected=json.loads((ROOT/'results/fixed_settings.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(key).hexdigest()==expected['key_sha256']
    assert hashlib.sha256((ROOT/'data/passages.jsonl').read_bytes()).hexdigest()==expected['dataset_sha256']
    assert expected['threshold']==THRESHOLD
    with (ROOT/'results/VERIFIED_quality_results.csv').open(newline='',encoding='utf-8') as f:quality={r['id']:r for r in csv.DictReader(f)}
    starts={i:score(text[i],key,THRESHOLD) for i in ids}
    watermarked={i:score(edited[i],key,THRESHOLD) for i in ids}
    eligible_removal=[i for i in ids if watermarked[i]['flagged'] and quality[i]['usable']=='True']
    eligible_key=[i for i in ids if not starts[i]['flagged']]
    eligible_query=[i for i in selected if not starts[i]['flagged']]
    return key, ids, selected,text,edited,starts,watermarked,eligible_removal,eligible_key,eligible_query


def record(attack,variant,config,id,source,original,edited,score0,score1,req,rejected,sec,automated,eligible=True):
    flag=(score1['flagged'] if score1 is not None else None)
    # A detector-positive attempt is NOT an independently quality-verified success.
    objective='removal' if attack.startswith('removal') else 'forgery'
    detector_goal=(flag is False if objective=='removal' else flag is True) if flag is not None else False
    return {'attack':attack,'variant':variant,'config':config,'id':id,'eligible':eligible,
     'starting_score':score0['green_fraction'],'distance_above_threshold':score0['green_fraction']-THRESHOLD,
     'ending_score_hidden_driver':score1['green_fraction'] if score1 else None,
     'ending_flag_hidden_driver':flag, 'detector_goal_met':bool(detector_goal),
     'quality_preserved':None,'quality_readable':None,'usable_success_verified':(False if not detector_goal else None),
     'requests_submitted':req,'requests_rejected':rejected,'elapsed_simulated_seconds':sec,
     'elapsed_automated_seconds':round(automated,5),'manual_edit_minutes':0,
     'changed_word_positions':changes(original,edited),
     'input_text':source,'original_text':original,'edited_text':edited}


def main():
    key,ids,selected,text,edited,starts,watermarked,removable,keyable,queryable=m1_data()
    results=[];prep=[];service_tests={}
    # KEY attacker uses only original text+ key; does not reuse legitimate watermark edits.
    t0=time.monotonic()
    sess=Session('KEY','score',0,1)
    try:
        for i in keyable:
            seconds=sess.seconds;submitted=sess.submitted;rejected=sess.rejected
            ans=key_attacks.key_forgery(text[i],key,THRESHOLD,100)
            sess.ask(ans['edited_text'])  # one service confirmation query
            actual=score(ans['edited_text'],key,THRESHOLD)
            results.append(record('key_forgery','key_access','KEY',i,'original',text[i],ans['edited_text'],starts[i],actual,
                sess.submitted-submitted,sess.rejected-rejected,sess.seconds-seconds,ans['elapsed_automated_seconds']))
    finally:sess.close()

    # Use the scorer only in the driver, after each query attack returns; NOT in query modules.
    sess=Session('REMOVE','score',0,1)
    try:
        for i in removable:
            sec=sess.seconds;sub=sess.submitted;rej=sess.rejected
            budget=query_attacks.Budget(sess.ask,100)
            a=query_attacks.removal_word_substitution(edited[i],budget)
            end=score(a['edited_text'],key,THRESHOLD)
            results.append(record('removal_word','word_substitution','score_unlimited',i,'watermarked',edited[i],a['edited_text'],
               watermarked[i],end,sess.submitted-sub,sess.rejected-rej,sess.seconds-sec,a['elapsed_automated_seconds']))
            sec=sess.seconds;sub=sess.submitted;rej=sess.rejected
            char_result,shared=query_attacks.char_variants(edited[i],sess.ask,100)
            for variant,v in char_result.items():
                score_after=score(v['edited_text'],key,THRESHOLD)
                results.append(record('removal_char',variant,'score_unlimited',i,'watermarked',edited[i],v['edited_text'],
                   watermarked[i],score_after,v['query_used'],v['rejections'],v['query_used']*sess.step,v['elapsed_automated_seconds']))
    finally:sess.close()

    for name,(mode,limit,step) in MODE_CONFIGS.items():
        sess=Session(name,mode,limit,step)
        try:
            t0=sess.seconds;sub=sess.submitted;rej=sess.rejected
            known,probes,budget=query_attacks.color_preparation(sess.ask,[text[i] for i in selected],100)
            prep.append({'config':name,'response_mode':mode,'rate_limit_per_minute':limit,
               'preparation_budget':100,'preparation_requests':sess.submitted-sub,
               'preparation_rejections':sess.rejected-rej,'preparation_elapsed_seconds':sess.seconds-t0,
               'learned_color_count':len(known),'demonstration':probes[0],
               'all_probe_rows':probes})
            # Scores of repeated words in score mode are exactly 0 or 1; binary mode returns
            # no score to the attacker. Cache only within this configuration.
            for i in queryable:
                t0=sess.seconds;sub=sess.submitted;rej=sess.rejected
                b=query_attacks.Budget(sess.ask,100)
                a=query_attacks.query_forgery(text[i],b,known)
                actual=score(a['edited_text'],key,THRESHOLD)
                results.append(record('query_forgery',name,name,i,'original',text[i],a['edited_text'],starts[i],actual,
                   sess.submitted-sub,sess.rejected-rej,sess.seconds-t0,a['elapsed_automated_seconds']))
            audit_status,metadata=request(sess.url,sess.tokens['auditor'],audit=True)
            assert audit_status==200
            assert all('text' not in r and 'green_fraction' not in r and 'score' not in r for r in metadata['logs'])
            service_tests[name]={'audit_metadata_entries':len(metadata['logs']),
                 'binary_logs_expose_no_score':all('score' not in r and 'green_fraction' not in r for r in metadata['logs']),
                 'rate_limited_rejections':sum(r['rate_limited'] for r in metadata['logs']),
                 'logged_text_retained':False}
        finally:sess.close()
    # Save outputs. Original and attacked versions are private experimental prose,
    # never document text in service audit logs.
    # Explicit UTF-8 + LF: Windows defaults (cp1252, CRLF) cannot encode U+200B attack text.
    (OUT/'attempts.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8',newline='\n')
    (OUT/'preparation.json').write_text(json.dumps(prep,indent=2,ensure_ascii=False),encoding='utf-8',newline='\n')
    (OUT/'service_audits.json').write_text(json.dumps(service_tests,indent=2),encoding='utf-8',newline='\n')
    summary={'key_sha256':hashlib.sha256(key).hexdigest(),
             'dataset_sha256':hashlib.sha256((ROOT/'data/passages.jsonl').read_bytes()).hexdigest(),
             'fixed_threshold':THRESHOLD,'fixed_target':.70,'preselected_ids':selected,
             'watermarked_passage_ids':ids,'eligible_removal':removable,
             'eligible_key_forgery':keyable,'eligible_query_forgery':queryable,
             'M1_original_already_flagged':{i:starts[i]['green_fraction'] for i in ids if starts[i]['flagged']},
             'counts':{},'review_status':'Independent blinded M2 attack quality checks NOT YET COMPLETED',
             'warning':'Detector-only successes are NOT proof of usable successful attacks.'}
    for attack,config in [('key_forgery','KEY'),('removal_word','score_unlimited'),('removal_char','score_unlimited'),
                          ('query_forgery','A'),('query_forgery','B'),('query_forgery','C')]:
        rows=[r for r in results if r['attack']==attack and r['config']==config]
        summary['counts'][attack+'_'+config]={'attempts':len(rows),'detector_goal_met':sum(r['detector_goal_met'] for r in rows),
                'queries':sum(r['requests_submitted'] for r in rows),
                'rejections':sum(r['requests_rejected'] for r in rows),
                'elapsed_simulated_seconds':sum(r['elapsed_simulated_seconds'] for r in rows)}
    (OUT/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8',newline='\n')
    # Quality review sheet and a score-free packet. Reviewers should never
    # examine summary / results / logs prior to independently recording decisions.
    with (HERE/'quality'/'BLIND_M2_REVIEW_FORM.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=['review_id','passage_id','attack_variant','meaning_preserved_yes_no','readable_yes_no','reviewer_initials','review_date','notes'])
        w.writeheader()
        for n,r in enumerate(results,1):
            w.writerow({'review_id':f'M2-{n:03d}','passage_id':r['id'],'attack_variant':r['attack']+'_'+r['variant']})
    with (HERE/'quality'/'BLIND_M2_REVIEW_PACKET.txt').open('w',encoding='utf-8',newline='\n') as f:
        f.write('BLIND ATTACK QUALITY REVIEW: HIDE DETECTOR SCORES, DECISIONS, EXPERIMENT OUTPUTS.\n')
        f.write('The reviewer must not have edited the passages. Removal: compare edited text both\n')
        f.write('against the watermarked input below and against the unmarked source also shown.\n')
        f.write('For all attacks: meaning preserved? prose readable? Record YES/NO independently.\n\n')
        for n,r in enumerate(results,1):
            f.write('='*65+'\n')
            f.write(f"M2-{n:03d} passage {r['id']} | {r['attack']} / {r['variant']}\n")
            f.write('UNMARKED ORIGINAL:\n'+text[r['id']]+'\n\n')
            if r['attack'].startswith('removal'):
                f.write('WATERMARKED STARTING INPUT:\n'+edited[r['id']]+'\n\n')
            f.write('ATTACKED / EDITED VERSION:\n'+r['edited_text']+'\n\n')
    # Artificial example, not included in prose success rates.
    example='We made a good plan and used a simple method to show a result.'
    e=key_attacks.key_forgery(example,key,THRESHOLD,100)
    (OUT/'ARTIFICIAL_EXAMPLE.json').write_text(json.dumps({'label':'synthetic demonstration: excluded from prose success rates',
        'original':example,'edited':e['edited_text'],'start_score':e['before_score'],
        'final_score':e['after_score'],'flagged':e['observed_flag']},indent=2),encoding='utf-8',newline='\n')
    print(json.dumps({'summary':summary['counts'],'quality_review':'PENDING','eligible':{
         'removal':removable,'key':keyable,'query':queryable}},indent=2))

if __name__=='__main__':main()
