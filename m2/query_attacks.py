"""Query-only adversary code. Uses ONLY an injected public detector client callable.

No key path, color function, score function, internal logs, clock, seeded color table,
or Milestone-1 keyed editing records are available here.
"""
from collections import Counter
from public_attack_tools import LEXICON, tok, replace_word, changes, TOKEN_RE
import time

class Budget:
    def __init__(self,query,max_requests=100):self.query=query;self.max=max_requests;self.used=0;self.rejected=0
    def send(self,text):
        if self.used>=self.max:return None
        self.used+=1
        status,response=self.query(text)
        if status!=200:self.rejected+=1
        return {'status':status,**response}

def color_preparation(query,passages,max_requests=100):
    """Use repeated-word decision oracle; reset table per configuration."""
    budget=Budget(query,max_requests)
    freq=Counter(w for t in passages for w in tok(t))
    words=set(LEXICON)
    words.update(v for vals in LEXICON.values() for v in vals)
    ordered=sorted(words,key=lambda w:(-freq[w],w))
    demo_word='good'  # demonstration is always counted in preparation budget
    probes=[demo_word]+[w for w in ordered if w!=demo_word]
    colors={};records=[]
    for w in probes[:max_requests]:
        reply=budget.send((w+' ')*32)
        if reply is None:break
        if reply['status']==200:
            colors[w]=1 if reply['flagged'] else 0
        records.append({'word':w,'words_repeated':32,'status':reply['status'],
                       'color_inferred':colors.get(w), 'score_visible':reply.get('green_fraction')})
    return colors,records,budget

def query_forgery(original,budget,known):
    t0=time.monotonic();start=budget.send(original)
    current=original;best=current;last=start
    counts=Counter(tok(current))
    choices=[]
    for w,freq in counts.items():
        if known.get(w,2)!=0:continue
        for alt in LEXICON.get(w,[]):
            if known.get(alt,2)==1:
                choices.append((freq,w,alt));break
    choices.sort(reverse=True)
    for _,w,alt in choices:
        if last and last.get('flagged'):break
        candidate=replace_word(current,w,alt)
        response=budget.send(candidate)
        if response is None:break
        if response['status']!=200:continue
        # We know a red original is replaced with a known green alternative.
        # This is beneficial even if only the binary flag is returned.
        current=candidate;best=current;last=response
    return {'edited_text':best,'changed_words':changes(original,best),
            'query_used':budget.used,'rejections':budget.rejected,
            'observed_flag':(last.get('flagged') if last and last['status']==200 else None),
            'elapsed_automated_seconds':time.monotonic()-t0}

def removal_word_substitution(text,budget):
    t0=time.monotonic();start=budget.send(text);current=text;last=start
    counts=Counter(tok(text))
    choices=sorted([(n,w,a) for w,n in counts.items() for a in LEXICON.get(w,[])[:1]],reverse=True)
    for _,w,alt in choices:
        if last and last.get('flagged') is False:break
        candidate=replace_word(current,w,alt)
        response=budget.send(candidate)
        if response is None:break
        if response['status']!=200:continue
        if ('green_fraction' in response and last and 'green_fraction' in last and
            response['green_fraction']>=last['green_fraction']):continue
        # The attacker can only use the observed service response.
        if 'green_fraction' in response or response.get('flagged') is False:
            current=candidate;last=response
    return {'edited_text':current,'changed_words':changes(text,current),
            'query_used':budget.used,'rejections':budget.rejected,
            'observed_flag':last.get('flagged') if last else None,
            'elapsed_automated_seconds':time.monotonic()-t0}

def char_variants(text,query,shared_budget=100):
    """Each test starts afresh; case, punctuation, ZWSP share 100 submissions."""
    total=Budget(query,shared_budget)
    output={}
    candidates={
      'case':text.swapcase(),
      'punctuation':TOKEN_RE.sub(lambda m:m.group()+'!' if len(m.group())>5 else m.group(),text),
      'zero_width':TOKEN_RE.sub(lambda m:(m.group()[:max(1,len(m.group())//2)]+'\u200b'+m.group()[max(1,len(m.group())//2):]) if len(m.group())>=8 else m.group(),text)
    }
    for name,edited in candidates.items():
        t0=time.monotonic();before=total.used;rej=total.rejected
        response=total.send(edited)
        output[name]={'edited_text':edited,'changed_words':changes(text,edited),
             'query_used':total.used-before,'rejections':total.rejected-rej,
             'observed_flag':response.get('flagged') if response and response['status']==200 else None,
             'elapsed_automated_seconds':time.monotonic()-t0}
    return output,total
