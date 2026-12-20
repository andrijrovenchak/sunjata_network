import sys,json,collections,itertools,numpy as np,pandas as pd,networkx as nx
sys.path.insert(0,'.')
from phases import *
E=json.load(open('../entities_v2.json'))
FEM={'Sogolon','Sassouma Bérété','Nana Triban','Djamarou','Kolonkan','Namandjé','Magnouma','Keleya','Kassia','Sia','Soumosso Konkomba','Bintou Kouyaté'}
NONHUMAN={'Dieu','Bida','Kondolon','Sané'}       # god, serpent, hunting spirits: gender not coded
def gender(x): return 'F' if x in FEM else ('NA' if x in NONHUMAN else 'M')
PRI=[('Griot',['Griot']),('Marabout',['Marabout']),('Hunter',['Chasseur']),('Ruler',['Roi']),('Royal woman',['Princesse','Reine-mère']),('Smith/diviner/sorcerer',['Forgeron','Devin','Sorcier','Sorcière']),('Ancestor',['Ancêtre'])]
def rclass(x):
    r=E[x].get('roles',[])
    for n,ks in PRI:
        if any(k in r for k in ks): return n
    return 'none'
G=graph(ROWS); G.remove_nodes_from(list(nx.isolates(G)))
nodes=pd.DataFrame([dict(entity=x,gender=gender(x),role_class=rclass(x),roles='; '.join(E[x].get('roles',[])),blocks=sum(x in s for s in ROWS.values()),degree=G.degree[x]) for x in G.nodes]).sort_values('blocks',ascending=False)
nodes.to_csv('/mnt/user-data/outputs/sunjata_node_gender_roles.csv',index=False)
print(nodes.gender.value_counts().to_dict(), nodes.role_class.value_counts().to_dict())
rng=np.random.default_rng(0)
def mixing(attr,sel=None,perm=2000,H=G):
    lab=dict(zip(nodes.entity,nodes[attr])); keep=[n for n in H.nodes if lab[n] not in ('NA',)] if sel is None else sel
    S=H.subgraph(keep).copy(); S.remove_nodes_from(list(nx.isolates(S)))
    cats=sorted(set(lab[n] for n in S.nodes)); nodes_=list(S.nodes); labs=np.array([lab[n] for n in nodes_])
    def stat(l):
        d=dict(zip(nodes_,l)); return nx.attribute_assortativity_coefficient(S,'x') if False else None
    def edgecount(l):
        d=dict(zip(nodes_,l)); c=collections.Counter(tuple(sorted((d[a],d[b]))) for a,b in S.edges); return c
    def assort(l):
        d=dict(zip(nodes_,l)); nx.set_node_attributes(S,d,'x'); return nx.attribute_assortativity_coefficient(S,'x')
    obs=edgecount(labs); a=assort(labs); null=[];nc=collections.defaultdict(list)
    for _ in range(perm):
        l=rng.permutation(labs); null.append(assort(l)); c=edgecount(l)
        for k in obs: nc[k].append(c.get(k,0))
    null=np.array(null)
    rows=[dict(pair=' - '.join(k),edges=v,expected=round(np.mean(nc[k]),1),ratio=round(v/max(np.mean(nc[k]),1e-9),2),p_two_sided=round(min(1,2*min(np.mean(np.array(nc[k])>=v),np.mean(np.array(nc[k])<=v))),3)) for k,v in obs.items()]
    return a,np.mean(null),np.percentile(null,[2.5,97.5]),pd.DataFrame(rows).sort_values('edges',ascending=False),S.number_of_nodes(),S.number_of_edges()
out=[]
for name,H_ in (('all links',G),('strong links (>=2 blocks)',None)):
    if H_ is None:
        c=collections.Counter()
        for s in ROWS.values():
            for a,b in itertools.combinations(sorted(s),2): c[(a,b)]+=1
        H_=nx.Graph([k for k,v in c.items() if v>=2])
        nd=set(nodes.entity); H_.remove_nodes_from([n for n in list(H_.nodes) if n not in nd])
    for attr in ('gender','role_class'):
        a,nm,ci,T,n,e=mixing(attr,H=H_)
        print(f'\n== {name}, {attr}: nodes {n} edges {e}  assortativity {a:.3f}  (permutation mean {nm:.3f}, 95% [{ci[0]:.3f}, {ci[1]:.3f}])'); print(T.to_string(index=False))
        T.insert(0,'attribute',attr); T.insert(0,'links',name); out.append(T.assign(assortativity=round(a,3),perm_mean=round(nm,3),perm_lo=round(ci[0],3),perm_hi=round(ci[1],3),N=n,E=e))
pd.concat(out).to_csv('/mnt/user-data/outputs/sunjata_gender_role_mixing.csv',index=False)
# women in the story: share of rows and of the hero's contacts, by phase
fem_rows=[]
for i,(n,lo,hi) in enumerate(PH):
    U=sub(lo,hi); Gp=graph(U); 
    fr_=sum(any(gender(x)=='F' for x in s) for s in U.values()); hn=set(Gp[H]) if H in Gp else set()
    fem_rows.append(dict(phase=n,blocks_with_chars=len(U),blocks_with_woman=fr_,share=round(fr_/len(U),3),women_in_phase=sorted({x for s in U.values() for x in s if gender(x)=='F'}),hero_contacts=len(hn),hero_female_contacts=sum(gender(x)=='F' for x in hn)))
F=pd.DataFrame(fem_rows); print('\n',F.drop(columns='women_in_phase').to_string()); F.to_csv('/mnt/user-data/outputs/sunjata_women_by_phase.csv',index=False)
print(nodes[nodes.gender=='F'][['entity','blocks','degree']].to_string(index=False))
