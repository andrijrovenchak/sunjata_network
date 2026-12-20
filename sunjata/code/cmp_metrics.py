import sys,json,itertools,collections,numpy as np,pandas as pd,networkx as nx
SP='/tmp/claude-0/s/368703139284/scratchpad'; sys.path.insert(0,SP+'/scripts_blk')
from cmp_match import *
from epic_metrics import metrics, attack, powerlaw_gamma
S=json.load(open(SP+'/cmp/sentences.json'))
def get_units(key,d,words=15):
    sents=S[key]; text,starts=build_text(sents); mp={}
    if d=='candide':
        i=[k for k,s in enumerate(sents) if 'CHAPITRE V.' in s[:40]]; mp['CHAPITRE V']=starts[i[0]]
    text,starts,m=mentions(sents,D[d],mp)
    sent,win,ns,nw=to_units(text,starts,m,words)
    return sent,win,ns,(nw+words-1)//words
def graph(units,mode='same',thr=1):
    c=collections.Counter()
    for r,s in units.items():
        for a,b in itertools.combinations(sorted(s),2): c[(a,b)]+=1
        if mode=='adj':
            for a in s:
                for b in units.get(r+1,()):
                    if a!=b: c[tuple(sorted((a,b)))]+=0.5*0+1   # count each neighboring-unit co-occurrence once
    G=nx.Graph()
    for (a,b),n in c.items():
        if n>=thr: G.add_edge(a,b)
    return G
def remove(units,n): return {r:s-{n} for r,s in units.items()}
def split(units,n,k,total):
    edges=np.linspace(0,total,k+1); out={}
    for r,s in units.items():
        s2=set(s)
        if n in s2:
            i=min(max(int(np.searchsorted(edges,r,side='right'))-1,0),k-1); s2.discard(n); s2.add(f'{n}#{i+1}')
        out[r]=s2
    return out
def hero_of(units):
    G=graph(units); return max(G.degree,key=lambda x:x[1])[0]
