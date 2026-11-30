"""Milestone 2 local HTTP detection service (stdlib only).

The key is loaded solely by the separately launched service process. SQLite
persists authentication, rate windows and metadata across client restarts.
The special simulation-clock endpoint is driver-only, guarded by its own token;
attack modules never receive that token, key path, or DB handle.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import threading
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from detector import score

BASE_TIME = datetime(2026, 11, 29, tzinfo=timezone.utc)

class Store:
    def __init__(self, path, accounts, rate_limit):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.lock = threading.RLock()
        self.rate_limit = rate_limit
        with self.lock:
            self.db.executescript('''
              CREATE TABLE IF NOT EXISTS accounts (account TEXT PRIMARY KEY, token TEXT UNIQUE NOT NULL, role TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS request_windows (account TEXT NOT NULL, window INTEGER NOT NULL,
                       count INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(account,window));
              CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY, account TEXT, at_utc TEXT NOT NULL,
                       operation TEXT NOT NULL, outcome TEXT NOT NULL, rate_limited INTEGER NOT NULL,
                       response_mode TEXT NOT NULL);
              CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT NOT NULL);
            ''')
            for a in accounts:
                self.db.execute('INSERT OR REPLACE INTO accounts VALUES (?,?,?)', (a['name'],a['token'],a['role']))
            self.db.execute("INSERT OR IGNORE INTO config VALUES('clock','0')")
            self.db.commit()

    def clock(self):
        with self.lock:
            return int(self.db.execute("SELECT value FROM config WHERE key='clock'").fetchone()[0])

    def set_clock(self, n):
        with self.lock:
            if n < self.clock():
                raise ValueError('Clock may advance only; reset by the experiment driver using a fresh DB')
            self.db.execute("UPDATE config SET value=? WHERE key='clock'",(str(n),))
            self.db.commit()

    def account(self, token):
        with self.lock:
            for row in self.db.execute('SELECT account, token, role FROM accounts'):
                if hmac.compare_digest(row[1],token):return {'name':row[0], 'role':row[2]}
        return None

    def log(self,account,operation,outcome,limited,mode):
        dt=(BASE_TIME+timedelta(seconds=self.clock())).isoformat()
        with self.lock:
            self.db.execute('INSERT INTO logs(account,at_utc,operation,outcome,rate_limited,response_mode) VALUES(?,?,?,?,?,?)',
                (account,dt,operation,outcome,int(limited),mode))
            self.db.commit()

    def allow(self,account):
        if self.rate_limit <= 0:return True
        with self.lock:
            w = self.clock() // 60
            row=self.db.execute('SELECT count FROM request_windows WHERE account=? AND window=?',(account,w)).fetchone()
            n=int(row[0]) if row else 0
            if n>=self.rate_limit:return False
            self.db.execute('INSERT INTO request_windows(account,window,count) VALUES(?,?,1) ON CONFLICT(account,window) DO UPDATE SET count=count+1',(account,w))
            self.db.commit()
            return True

    def audit(self):
        with self.lock:
            rows=self.db.execute('SELECT account,at_utc,operation,outcome,rate_limited,response_mode FROM logs ORDER BY id').fetchall()
        return [dict(zip(('account','timestamp','operation','outcome','rate_limited','response_mode'),r)) for r in rows]

class Handler(BaseHTTPRequestHandler):
    def log_message(self,format,*args):pass
    def reply(self,status,payload):
        b=json.dumps(payload,ensure_ascii=False).encode('utf-8')
        self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b)
    def body(self):
        size=int(self.headers.get('Content-Length','0'))
        if size>100000:return None
        try:return json.loads(self.rfile.read(size).decode('utf-8'))
        except (ValueError,UnicodeDecodeError):return None
    def authenticate(self,operation):
        a=self.server.store.account(self.headers.get('Authorization','').removeprefix('Bearer '))
        if not a:self.server.store.log(None,operation,'invalid_credentials',False,self.server.response_mode)
        return a
    def do_GET(self):
        if self.path!='/audit':return self.reply(404,{'error':'not_found'})
        a=self.authenticate('audit')
        if not a:return self.reply(401,{'error':'invalid_credentials'})
        if a['role'] not in ('auditor','admin'):
            self.server.store.log(a['name'],'audit','forbidden',False,self.server.response_mode)
            return self.reply(403,{'error':'forbidden'})
        self.server.store.log(a['name'],'audit','success',False,self.server.response_mode)
        return self.reply(200,{'logs':self.server.store.audit()})
    def do_POST(self):
        op=self.path
        a=self.authenticate(op)
        if not a:return self.reply(401,{'error':'invalid_credentials'})
        if op=='/__driver/time':
            if a['role']!='admin':
                self.server.store.log(a['name'],op,'forbidden',False,self.server.response_mode)
                return self.reply(403,{'error':'forbidden'})
            b=self.body()
            if not isinstance(b,dict) or not isinstance(b.get('seconds'),int):
                return self.reply(400,{'error':'invalid_clock'})
            try:self.server.store.set_clock(b['seconds'])
            except ValueError:return self.reply(400,{'error':'clock_not_monotonic'})
            # driver operations excluded from attacker-accessible metadata queries
            return self.reply(200,{'seconds':self.server.store.clock()})
        if op!='/detect':return self.reply(404,{'error':'not_found'})
        if a['role']!='submitter':
            self.server.store.log(a['name'],op,'forbidden',False,self.server.response_mode)
            return self.reply(403,{'error':'forbidden'})
        if not self.server.store.allow(a['name']):
            self.server.store.log(a['name'],op,'rate_limited',True,self.server.response_mode)
            return self.reply(429,{'error':'rate_limited'})
        b=self.body()
        if not isinstance(b,dict) or not isinstance(b.get('text'),str):
            self.server.store.log(a['name'],op,'invalid_input',False,self.server.response_mode)
            return self.reply(400,{'error':'invalid_input'})
        try:r=score(b['text'],self.server.key,self.server.threshold)
        except (TypeError,ValueError) as exc:
            self.server.store.log(a['name'],op,'invalid_input',False,self.server.response_mode)
            return self.reply(400,{'error':str(exc)})
        self.server.store.log(a['name'],op,'success',False,self.server.response_mode)
        payload={'flagged':r['flagged']}
        if self.server.response_mode=='score':payload['green_fraction']=round(r['green_fraction'],4)
        return self.reply(200,payload)


def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=0)
    p.add_argument('--db',required=True);p.add_argument('--credentials',required=True)
    p.add_argument('--key-file',default=str(ROOT/'secrets/key.hex'))
    p.add_argument('--threshold',type=float,default=.65)
    p.add_argument('--mode',choices=['score','binary'],default='score')
    p.add_argument('--limit',type=int,default=20)
    x=p.parse_args()
    creds=json.loads(Path(x.credentials).read_text(encoding='utf-8'))
    db=Store(x.db,creds['accounts'],x.limit)
    server=ThreadingHTTPServer(('127.0.0.1',x.port),Handler)
    server.store=db;server.response_mode=x.mode;server.key=bytes.fromhex(Path(x.key_file).read_text(encoding='utf-8').strip());server.threshold=x.threshold
    print(json.dumps({'ready':True,'port':server.server_port}),flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
