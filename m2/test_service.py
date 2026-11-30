"""Functional tests: invalid creds, role permissions, binary secrecy, persistent limits."""
import json,os
from pathlib import Path
import secrets,subprocess,sys,tempfile
import urllib.request
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from service_client import request
from run_m2_experiments import driver_json

def test():
    with tempfile.TemporaryDirectory() as tmp:
        db=Path(tmp)/'persist.sqlite'
        creds=Path(tmp)/'creds.json'
        accounts=[{'name':n,'role':role,'token':secrets.token_hex(24)} for n,role in
            [('submitter','submitter'),('other_submitter','submitter'),('auditor','auditor'),('operator','admin')]]
        creds.write_text(json.dumps({'accounts':accounts}),encoding='utf-8')
        T={r['name']:r['token'] for r in accounts}
        def start():
            p=subprocess.Popen([sys.executable,str(HERE/'service.py'),'--db',str(db),
               '--credentials',str(creds),'--mode','binary','--limit','2'],
               stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            ready=p.stdout.readline();assert ready,'service startup failed'
            return p,'http://127.0.0.1:'+str(json.loads(ready)['port'])
        proc,url=start()
        try:
            assert request(url,'invalid','hello')[0]==401,'invalid token should be rejected'
            assert request(url,T['auditor'],'hello')[0]==403,'auditor should not detect'
            assert request(url,T['submitter'],audit=True)[0]==403,'submitter should not read logs'
            assert request(url,T['submitter'],'hello')[0]==200
            st,body=request(url,T['submitter'],'hello hello')
            assert st==200 and sorted(body)==['flagged']
            assert request(url,T['submitter'],'hello')[0]==429,'rate limit enforced'
            assert request(url,T['other_submitter'],'hello')[0]==200,'limit per account'
            st,log=request(url,T['auditor'],audit=True)
            assert st==200 and len(log['logs'])>=6
            assert all('score' not in r and 'green_fraction' not in r and 'text' not in r for r in log['logs'])
            assert request(url,T['submitter'],'hello')[0]==429
        finally:proc.terminate();proc.wait(timeout=5)
        proc,url=start()  # same persistent sqlite DB; new client/service process
        try:
            assert request(url,T['submitter'],'hello')[0]==429,'rate limit survives restart'
            assert request(url,T['other_submitter'],'hello')[0]==200
            assert request(url,T['operator'],'hello')[0]==403,'admin cannot use submitter detection API'
            driver_json(url,T['operator'],61)
            assert request(url,T['submitter'],'hello')[0]==200,'rate window resets after simulated minute'
        finally:proc.terminate();proc.wait(timeout=5)
    print('M2 service tests: PASS (authentication, authorization, private logs, binary scores, persistence, per-account limits)')
if __name__=='__main__':test()
