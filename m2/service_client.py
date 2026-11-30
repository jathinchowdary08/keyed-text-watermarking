"""Public, credential-only client; contains no key, detector internals or admin token."""
import argparse,json,urllib.request,urllib.error

def request(url, token, text=None, audit=False):
    endpoint='/audit' if audit else '/detect'
    data=None if audit else json.dumps({'text':text}).encode('utf-8')
    req=urllib.request.Request(url+endpoint,data=data,headers={'Authorization':'Bearer '+token,'Content-Type':'application/json'},method='GET' if audit else 'POST')
    try:
        with urllib.request.urlopen(req,timeout=8) as rsp:return rsp.status,json.loads(rsp.read())
    except urllib.error.HTTPError as exc:return exc.code,json.loads(exc.read())

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--url',required=True);p.add_argument('--token',required=True)
    p.add_argument('--text');p.add_argument('--audit',action='store_true')
    args=p.parse_args()
    status,payload=request(args.url,args.token,args.text,args.audit)
    print(json.dumps({'status':status,'response':payload},indent=2))
