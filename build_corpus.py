"""One-time corpus extraction from preinstalled, attributed reusable sources.
Go specification licensed BSD-3-Clause; Newton Opticks public domain (1730).
The resulting extracted passages are checked in; regeneration is NOT required.
"""
from pathlib import Path
from bs4 import BeautifulSoup
import re,random,json,hashlib,sys
BASE=Path(__file__).resolve().parent
WORD=re.compile(r"[^\W_]+(?:['’][^\W_]+)*",re.UNICODE)
def wc(x):return len(WORD.findall(x))
def sent_break(s):
    # Preserve a coherent passage by splitting prose at sentence or clause boundaries.
    return [x.strip() for x in re.split(r'(?<=[.!?])\s+(?=[\"“(\[]?[A-Z0-9])',s) if x.strip()]
def read_go():
    soup=BeautifulSoup(Path('/usr/local/go/doc/go_spec.html').read_text(),'html.parser')
    paras=[]
    for p in soup.select('p'):
        if p.find(['pre','table']):continue
        t=' '.join(p.get_text(' ',strip=True).split())
        if wc(t)>=12 and not t.startswith(('For a list','The following is a list')):
            paras.append(t)
    return paras
def read_newton():
    s=Path('/usr/local/go/src/testdata/Isaac.Newton-Opticks.txt').read_text(encoding='utf8')
    # Book I starts after its title pages and editorial matter.
    at=s.find('BOOK I.')
    if at<0:at=12000
    s=s[at:]
    paras=[]
    for t in re.split(r'\n\s*\n',s):
        t=' '.join(t.split())
        if wc(t)>=18 and not re.match(r'^(\[|FIG\.|PROP\.|DEFINITION|AXIOM)',t,re.I):paras.append(t)
    return paras

def produce(paras, counts, targets, source, split, prefix):
    # Consume source in order, without repeated text segments, so passages are all distinct.
    units=[u for p in paras for u in sent_break(p) if wc(u)>0]
    plan=[k for k,n in counts.items() for _ in range(n)]
    rng=random.Random(20261101 if split=='calibration' else 20261102)
    rng.shuffle(plan)
    res=[];pos=0;carry=''
    for i,k in enumerate(plan):
        lo,hi={'short':(30,99),'medium':(100,199),'long':(200,400),'watermark':(100,200)}[k]
        target=targets[k]
        chunk=[];n=0
        while n<target or n<lo:
            if not carry:
                if pos>=len(units):raise RuntimeError(f'Source {source} exhausted at {i} / {len(plan)}; used {pos} units')
                carry=units[pos];pos+=1
            cw=wc(carry)
            if n+cw>hi:
                if n>=lo: break
                # Long units: break at comma/semicolon if reasonable, else word boundary.
                space=hi-n
                toks=list(WORD.finditer(carry))
                if space<1:raise ValueError('No space')
                at=toks[min(space,len(toks))-1].end()
                left,carry=carry[:at].strip(),carry[at:].lstrip(' ,;')
                chunk.append(left);n+=wc(left)
                break
            chunk.append(carry);n+=cw;carry=''
        full=' '.join(chunk).strip()
        if not lo<=wc(full)<=hi:raise AssertionError((i,k,wc(full)))
        res.append({'id':f'{prefix}{i+1:03d}','source_id':source,'split':split,
                    'collection':'watermark' if k=='watermark' else 'unmarked',
                    'length_group':k,'word_count':wc(full), 'text':full})
    return res, len(units),pos

if __name__=='__main__':
    # calibration Go Specification, evaluation 1730 Opticks: source-separated by design
    config={'short':60,'medium':55,'long':35,'watermark':5}
    a,na,ua=produce(read_go(),config,{'short':52,'medium':113,'long':207,'watermark':125},'go_spec','calibration','C')
    config['watermark']=10
    b,nb,ub=produce(read_newton(),config,{'short':53,'medium':115,'long':205,'watermark':125},'newton_opticks','evaluation','E')
    all_=a+b
    assert len(all_)==315 and len({p['text'] for p in all_})==315
    assert len([p for p in all_ if p['collection']=='unmarked'])==300
    assert len([p for p in all_ if p['collection']=='watermark'])==15
    for split in ('calibration','evaluation'):
        assert len([p for p in all_ if p['split']==split and p['collection']=='unmarked'])==150
    from collections import Counter
    print('Counts:',Counter((p['split'],p['length_group']) for p in all_))
    print('Go:',len(read_go()),'paragraphs,',na,'sentences, used:',ua)
    print('Newton:',len(read_newton()),'paragraphs,',nb,'sentences, used:',ub)
    out=BASE/'data';out.mkdir(parents=True,exist_ok=True)
    with (out/'passages.jsonl').open('w',encoding='utf8') as f:
        for p in all_:f.write(json.dumps(p,ensure_ascii=False)+'\n')
    print('words:',sum(p['word_count'] for p in all_),'sizes:',[sum(p['word_count'] for p in x) for x in (a,b)])
    print('sample GO',a[0]['text'][:200]);print('sample NEWTON',b[0]['text'][:200])
