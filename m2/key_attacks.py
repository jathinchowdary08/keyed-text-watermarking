"""Key-access simulation only. Not imported or exposed to query-only attacks."""
from collections import Counter
import time
from detector import score,word_color
from public_attack_tools import LEXICON,tok,replace_word,changes

def key_forgery(original,key,threshold=.65,max_edits=100):
    start=time.monotonic();current=original;before=score(original,key,threshold)
    options=[]
    freq=Counter(tok(original))
    for w,n in freq.items():
        if word_color(w,key)==1:continue
        for alt in LEXICON.get(w,[]):
            if word_color(alt,key)==1 and len(tok(alt))==1:
                options.append((n,w,alt));break
    options.sort(reverse=True);n=0
    for _,w,alt in options:
        if score(current,key,threshold)['flagged'] or n>=max_edits or time.monotonic()-start >= 900:break
        current=replace_word(current,w,alt);n+=1
    after=score(current,key,threshold)
    return {'edited_text':current,'changed_words':changes(original,current),
            'before_score':before['green_fraction'],'after_score':after['green_fraction'],
            'observed_flag':after['flagged'],'substitution_types':n,
            'elapsed_automated_seconds':time.monotonic()-start}
