import re, json, bisect, collections
SP='/tmp/claude-0/s/368703139284/scratchpad'
import sys; sys.path.insert(0,SP+'/scripts_blk')
from cmp_dicts import D
def build_text(sents): 
    starts=[];pos=0
    for s in sents: starts.append(pos); pos+=len(s)+1
    return ' '.join(sents), starts
def compile_aliases(ent):
    items=[]
    for name,al in ent.items():
        for a in al:
            rule=None
            if isinstance(a,tuple): rule,marker,a=a
            items.append((a,name,(rule,marker) if rule else None))
    items.sort(key=lambda x:-len(x[0]))
    return items
def mentions(sents, ent, marker_pos=None):
    text,starts=build_text(sents); items=compile_aliases(ent)
    taken=[False]*len(text); out=[]
    for a,name,rule in items:
        pat=re.compile(r'(?<![\wÀ-ÿ])'+re.escape(a)+r'(?![\wÀ-ÿ])')
        for m in pat.finditer(text):
            s,e=m.start(),m.end()
            if any(taken[s:e]): continue
            if rule:
                kind,marker=rule; mp=marker_pos[marker]
                if kind=='before' and s>=mp: continue
                if kind=='after' and s<mp: continue
            for i in range(s,e): taken[i]=True
            out.append((s,e,name,a))
    out.sort()
    return text,starts,out
def to_units(text,starts,ments,words=None):
    """return dict unit-> set(entity) for sentence units and, if words, for fixed windows of `words` words"""
    sent={}; win={}
    wstarts=[m.start() for m in re.finditer(r'\S+',text)]
    for s,e,name,a in ments:
        si=bisect.bisect_right(starts,s)-1; sent.setdefault(si,set()).add(name)
        if words:
            wi=bisect.bisect_right(wstarts,s)-1; win.setdefault(wi//words,set()).add(name)
    return sent,win,len(starts),len(wstarts)
