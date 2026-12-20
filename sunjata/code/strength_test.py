import sys; sys.path.insert(0,'scripts_blk')
from epic_metrics import *
import collections
def counts(rowsets, adj=False):
    same=collections.Counter(); ad=collections.Counter()
    for r,s in rowsets.items():
        for a,b in itertools.combinations(sorted(s),2): same[(a,b)]+=1
        if adj:
            for a in s:
                for b in rowsets.get(r+1,()):
                    pass
    return same
def graph_thr(rowsets, thr):
    c=counts(rowsets); G=nx.Graph()
    for (a,b),n in c.items():
        if n>=thr: G.add_edge(a,b,n=n)
    return G
def graph_w(rowsets, wthr):
    same=collections.Counter(); adj=collections.Counter()
    for r,s in rowsets.items():
        for a,b in itertools.combinations(sorted(s),2): same[(a,b)]+=1
        nxt=rowsets.get(r+1,())
        for p in {tuple(sorted((a,b))) for a in s for b in nxt if a!=b}: adj[p]+=1
    G=nx.Graph()
    for p in set(same)|set(adj):
        w=same[p]+0.5*adj[p]
        if w>=wthr: G.add_edge(*p,w=w)
    return G
out=[]
def go(label,G):
    d=metrics(G,nrand=30); d['network']=label; out.append(d)
for thr in (1,2,3,5):
    for name,rs in [('full',ROWS),('Sunjata removed',remove_node(ROWS,'Soundjata')),('Sunjata split 3',split_nodes(ROWS,'Soundjata',3,'length')),('Sunjata split 5',split_nodes(ROWS,'Soundjata',5,'length'))]:
        go(f'same-row, >= {thr} rows | {name}', graph_thr(rs,thr))
for wthr in (2,3):
    for name,rs in [('full',ROWS),('Sunjata removed',remove_node(ROWS,'Soundjata')),('Sunjata split 3',split_nodes(ROWS,'Soundjata',3,'length'))]:
        go(f'weight(1 same + 0.5 adjacent) >= {wthr} | {name}', graph_w(rs,wthr))
T=pd.DataFrame(out)[['network','N','E','mean_deg','k_max','giant_pct','C','C_rand','path','path_rand','S','r_k','Q']]
T.to_csv('strength_test.csv',index=False); pd.set_option('display.width',250); print(T.to_string(index=False))
