"""Public word rules and attack-side vocabulary; NO key or internal color calls."""
import re,unicodedata,difflib
from collections import Counter

TOKEN_RE=re.compile(r"[^\W_]+(?:['’][^\W_]+)*",re.UNICODE)
def tok(text):return [m.group().casefold() for m in TOKEN_RE.finditer(unicodedata.normalize('NFKC',text))]
def replace_word(text,old,new):
    def f(m):
        w=m.group()
        return ((new.upper() if w.isupper() else new.title() if w.istitle() else new) if w.casefold()==old else w)
    return TOKEN_RE.sub(f,text)
def changes(a,b):
    sm=difflib.SequenceMatcher(a=tok(a),b=tok(b),autojunk=False)
    return sum(max(i1-i0,j1-j0) for tag,i0,i1,j0,j1 in sm.get_opcodes() if tag!='equal')

# Public, predefined conservative-ish one-word alternatives. No keyed colors or
# edits from the legitimate Milestone 1 watermarking output are read.
LEXICON={
 'also':['additionally','too'], 'however':['nevertheless'], 'therefore':['thus','hence'],
 'perhaps':['possibly'], 'usually':['generally'], 'often':['frequently'],
 'almost':['nearly'], 'clearly':['plainly'], 'particularly':['especially'],
 'quickly':['rapidly'], 'slowly':['gradually'], 'carefully':['cautiously'],
 'probably':['likely'], 'completely':['entirely'], 'exactly':['precisely'],
 'moreover':['furthermore'], 'because':['since'], 'although':['though'],
 'but':['yet'], 'many':['numerous'], 'several':['multiple'],
 'various':['diverse'], 'different':['distinct'], 'similar':['comparable'],
 'large':['substantial'], 'small':['little'], 'important':['significant'],
 'simple':['straightforward'], 'difficult':['challenging'], 'clear':['evident'],
 'possible':['feasible'], 'correct':['accurate'], 'true':['genuine'],
 'strong':['robust'], 'weak':['feeble'], 'brief':['short'], 'first':['initial'],
 'last':['final'], 'next':['following'], 'begin':['start'], 'began':['started'],
 'show':['demonstrate'], 'shows':['demonstrates'], 'make':['create'],
 'makes':['creates'], 'choose':['select'], 'use':['utilize'],
 'used':['employed'], 'include':['contain'], 'change':['alter'],
 'allow':['permit'], 'required':['needed'], 'important':['significant'],
 'find':['discover'], 'found':['discovered'], 'see':['observe'],
 'method':['approach'], 'result':['outcome'], 'results':['outcomes'],
 'example':['instance'], 'examples':['instances'], 'value':['amount'],
 'part':['portion'], 'idea':['concept'], 'problem':['issue'],
 'question':['inquiry'], 'people':['individuals'], 'person':['individual'],
 'place':['location'], 'work':['task'], 'information':['details'],
 'effect':['impact'], 'difference':['distinction'], 'enough':['sufficient'],
 'main':['primary'], 'basic':['fundamental'], 'standard':['typical'],
 'every':['each'], 'other':['additional'], 'another':['different'],
 'before':['prior'], 'after':['following'], 'inside':['within'],
 'outside':['beyond'], 'far':['distant'],
}
