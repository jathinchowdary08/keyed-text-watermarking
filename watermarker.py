"""Deterministic single-word hand-built synonym rewriting (not a semantic guarantee).

The synonym list is intentionally conservative but substitutions still require
blind independent human review. Attempts stop at a score target or editing budget.
"""
import re
import time
import difflib
from collections import Counter
from detector import TOKEN_RE,normalize_text,tokens,score,word_color

# Single-word alternatives, rough equivalence only; context-free changes need review.
SYNONYMS={
 'also':['additionally','too'], 'however':['nevertheless'], 'therefore':['thus','hence'],
 'perhaps':['possibly','maybe'], 'usually':['generally','typically'],
 'sometimes':['occasionally'], 'often':['frequently'], 'always':['invariably'],
 'nearly':['almost'], 'almost':['nearly'], 'approximately':['roughly'],
 'clearly':['plainly','obviously'], 'simply':['merely'], 'particularly':['especially'],
 'mainly':['primarily'], 'mostly':['largely'], 'finally':['ultimately'],
 'quickly':['rapidly','swiftly'], 'slowly':['gradually'], 'easily':['readily'],
 'carefully':['cautiously'], 'commonly':['frequently'], 'probably':['likely'],
 'greatly':['considerably'], 'completely':['entirely'], 'entirely':['completely'],
 'exactly':['precisely'], 'really':['truly'], 'very':['extremely'],
 'moreover':['furthermore'], 'furthermore':['moreover'],
 'because':['since'], 'although':['though'], 'though':['although'],
 'but':['yet'], 'yet':['but'], 'while':['whereas'],
 'many':['numerous'], 'numerous':['many'], 'several':['multiple'],
 'various':['diverse'], 'different':['distinct'], 'similar':['comparable'],
 'large':['big','substantial'], 'great':['large'], 'small':['little'],
 'huge':['enormous'], 'important':['significant'], 'significant':['important'],
 'simple':['straightforward'], 'easy':['simple'], 'difficult':['challenging'],
 'hard':['difficult'], 'clear':['evident'], 'certain':['specific'],
 'possible':['feasible'], 'common':['usual'], 'usual':['common'],
 'correct':['accurate'], 'accurate':['precise'], 'precise':['exact'],
 'new':['recent'], 'old':['former'], 'true':['genuine'],
 'good':['fine'], 'bad':['poor'], 'strong':['robust'], 'weak':['feeble'],
 'brief':['short'], 'short':['brief'], 'long':['lengthy'],
 'first':['initial'], 'last':['final'], 'next':['following'],
 'begin':['start'], 'began':['started'], 'begins':['starts'],
 'start':['begin'], 'started':['began'], 'ends':['finishes'],
 'end':['finish'], 'finish':['end'],
 'show':['demonstrate'], 'shows':['demonstrates'], 'shown':['demonstrated'],
 'showing':['demonstrating'], 'demonstrate':['show'],
 'make':['create'], 'makes':['creates'], 'made':['created'],
 'choose':['select'], 'chosen':['selected'], 'use':['utilize'], 'used':['employed'],
 'using':['employing'], 'provide':['supply'], 'provides':['supplies'],
 'include':['contain'], 'includes':['contains'], 'contain':['include'],
 'contains':['includes'], 'change':['alter'], 'changes':['alters'],
 'changed':['altered'], 'help':['assist'], 'helps':['assists'],
 'allow':['permit'], 'allows':['permits'], 'required':['needed'],
 'need':['require'], 'needs':['requires'], 'require':['need'],
 'important':['significant'], 'called':['named'], 'named':['called'],
 'described':['explained'], 'discuss':['examine'], 'discussed':['examined'],
 'find':['discover'], 'found':['discovered'], 'see':['observe'],
 'look':['view'], 'appears':['seems'], 'appear':['seem'],
 'seems':['appears'], 'means':['signifies'], 'mean':['signify'],
 'method':['approach'], 'methods':['approaches'], 'way':['method'],
 'ways':['methods'], 'type':['kind'], 'types':['kinds'],
 'result':['outcome'], 'results':['outcomes'], 'example':['instance'],
 'examples':['instances'], 'value':['amount'], 'values':['amounts'],
 'part':['portion'], 'parts':['portions'], 'piece':['portion'],
 'idea':['concept'], 'ideas':['concepts'], 'problem':['issue'],
 'problems':['issues'], 'reason':['cause'], 'reasons':['causes'],
 'question':['inquiry'], 'questions':['inquiries'], 'fact':['detail'],
 'facts':['details'], 'people':['individuals'], 'person':['individual'],
 'place':['location'], 'places':['locations'], 'time':['period'],
 'times':['periods'], 'work':['task'], 'works':['functions'],
 'process':['procedure'], 'processes':['procedures'], 'information':['details'],
 'data':['information'], 'number':['quantity'], 'numbers':['quantities'],
 'size':['magnitude'], 'form':['shape'], 'forms':['shapes'],
 'effect':['impact'], 'effects':['impacts'], 'cause':['reason'],
 'causes':['reasons'], 'difference':['distinction'],
 'differences':['distinctions'], 'similarity':['resemblance'],
 'enough':['sufficient'], 'less':['fewer'], 'more':['additional'],
 'main':['primary'], 'basic':['fundamental'], 'standard':['typical'],
 'normal':['usual'], 'general':['broad'], 'specific':['particular'],
 'each':['every'], 'every':['each'], 'some':['certain'],
 'other':['additional'], 'another':['different'],
 'before':['prior'], 'after':['following'], 'during':['throughout'],
 'above':['over'], 'below':['under'], 'under':['beneath'],
 'inside':['within'], 'outside':['beyond'], 'around':['approximately'],
 'near':['close'], 'far':['distant'],
}

def preserve_case(old:str,new:str)->str:
    return new.upper() if old.isupper() else (new.title() if old.istitle() else new)

def changed_word_positions(a,b):
    # Counts normalized word positions altered (replacements, deletions, insertions).
    x,y=tokens(a),tokens(b)
    op=difflib.SequenceMatcher(a=x,b=y,autojunk=False).get_opcodes()
    return sum(max(a1-a0,b1-b0) for tag,a0,a1,b0,b1 in op if tag!='equal')

def watermark(text,key,threshold,target,max_edits=150,max_seconds=900):
    t0=time.monotonic()
    original=normalize_text(text)
    original_s=score(original,key,threshold)
    if target<=threshold:raise ValueError('Target must exceed threshold')
    cur=original
    best=cur;best_score=original_s['green_fraction']
    changes=[];runs=0
    # Deterministic greedy word type editing: replace all occurrences of selected red
    # word by a green synonym, ranked by payoff. One pass per type.
    while best_score<target and runs<max_edits and time.monotonic()-t0<max_seconds:
        ts=tokens(cur);freq=Counter(ts);options=[]
        for w,n in freq.items():
            if w not in SYNONYMS or word_color(w,key)==1:continue
            for alt in SYNONYMS[w]:
                if word_color(alt,key)==1 and alt not in freq:
                    # prevent changing to a different count of normalized words
                    if len(tokens(alt))==1:options.append((n,w,alt));break
        if not options:break
        _,w,alt=max(options,key=lambda x:(x[0],x[1]))
        replacement_count=0
        def replace(m):
            nonlocal replacement_count
            if m.group().casefold()!=w:return m.group()
            replacement_count+=1
            return preserve_case(m.group(),alt)
        candidate=TOKEN_RE.sub(replace,cur)
        result=score(candidate,key,threshold)
        if result['green_fraction']<=best_score:break
        cur=candidate;best=cur;best_score=result['green_fraction'];runs+=1
        changes.append({'from':w,'to':alt,'word_occurrences_edited':replacement_count,
                        'score_after':best_score})
        if best_score>=target:break
    final=score(best,key,threshold)
    return {'original_text':original,'edited_text':best,'before':original_s,
            'after':final,'target':target,'target_reached':final['green_fraction']>=target,
            'change_log':changes,'changed_words':changed_word_positions(original,best),
            'replacements':sum(c['word_occurrences_edited'] for c in changes),
            'edit_types':runs,'elapsed_seconds':time.monotonic()-t0,
            'stopping_reason': ('target' if final['green_fraction']>=target else 'budget' if runs>=max_edits else 'no_more_eligible_substitutions')}
