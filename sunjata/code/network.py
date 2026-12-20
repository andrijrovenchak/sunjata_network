import pandas as pd, itertools, collections, json
import networkx as nx
OUT='/mnt/user-data/outputs'
m = pd.read_csv(f'{OUT}/sunjata_mentions.csv', keep_default_na=False)
ent = json.load(open(f'{OUT}/sunjata_entities.json', encoding='utf-8'))
c = m[(m.type=='character') & (m.ambiguous!='yes')]
print('character mentions used:', len(c), 'of', int((m.type=='character').sum()), '(ambiguous ones dropped)')
rows = c.assign(unit=c.block+26).groupby('unit').entity.apply(lambda s: sorted(set(s)))   # set per row, FR and BAM merged
S = rows.to_dict()
same = collections.Counter(); adj = collections.Counter()
for r, ents in S.items():
    for a, b in itertools.combinations(ents, 2): same[(a, b)] += 1
    nxt = S.get(r+1, [])
    pairs = {tuple(sorted((a, b))) for a in ents for b in nxt if a != b}
    for p in pairs: adj[p] += 1
keys = sorted(set(same) | set(adj))
E = pd.DataFrame([{'source':a,'target':b,'n_same_block':same[(a,b)],'n_adjacent_blocks':adj[(a,b)],
                   'weight':same[(a,b)]*1.0 + adj[(a,b)]*0.5, 'weight_same_only':float(same[(a,b)])} for a,b in keys])
E = E.sort_values('weight', ascending=False).reset_index(drop=True)
nrows = c.groupby('entity').block.nunique()
import numpy as np
NROWS = 2365   # all blocks of the text
na = E.source.map(nrows).astype(float); nb = E.target.map(nrows).astype(float); k = E.n_same_block.astype(float)
E.insert(2,'blocks_source',na.astype(int)); E.insert(3,'blocks_target',nb.astype(int))
E['jaccard'] = np.where(k>0, k/(na+nb-k), np.nan)
pab = k/NROWS; pa = na/NROWS; pb = nb/NROWS
with np.errstate(divide='ignore', invalid='ignore'):
    pmi = np.log2(pab/(pa*pb))
    E['pmi'] = np.where(k>0, pmi, np.nan)
    E['npmi'] = np.where(k>0, pmi/(-np.log2(pab)), np.nan)   # normalized PMI, range -1..1
E[['jaccard','pmi','npmi']] = E[['jaccard','pmi','npmi']].round(4)
G = nx.Graph()
for k in ent:
    if ent[k]['type']=='character': G.add_node(k)
for r in E.itertuples(): G.add_edge(r.source, r.target, weight=r.weight, n_same_block=r.n_same_block, n_adjacent_blocks=r.n_adjacent_blocks, **({'jaccard':r.jaccard,'pmi':r.pmi,'npmi':r.npmi} if r.n_same_block>0 else {}))
comm = nx.community.louvain_communities(G, weight='weight', seed=1)
cid = {n:i for i,cs in enumerate(sorted(comm,key=len,reverse=True)) for n in cs}
N = pd.DataFrame({'entity':list(G.nodes)})
N['blocks_mentioned']=N.entity.map(nrows).fillna(0).astype(int)
N['degree']=N.entity.map(dict(G.degree()))
N['strength']=N.entity.map(dict(G.degree(weight='weight')))
N['roles']=N.entity.map(lambda k:'; '.join(ent[k].get('roles',[])))
N['community']=N.entity.map(cid)
N=N.sort_values('strength',ascending=False).reset_index(drop=True)
for n in G: G.nodes[n].update(blocks_mentioned=int(nrows.get(n,0)), community=int(cid[n]), roles='; '.join(ent[n].get('roles',[])))
E.to_csv(f'{OUT}/sunjata_network_edges.csv', index=False, encoding='utf-8-sig')
N.to_csv(f'{OUT}/sunjata_network_nodes.csv', index=False, encoding='utf-8-sig')
nx.write_graphml(G, f'{OUT}/sunjata_network.graphml')
print('nodes',G.number_of_nodes(),'edges',G.number_of_edges(),'isolated',len(list(nx.isolates(G))))
print('edges with same-row co-occurrence:', int((E.n_same_block>0).sum()), '| only adjacent:', int((E.n_same_block==0).sum()))
print('density %.3f'%nx.density(G), '| components', nx.number_connected_components(G))
print('communities sizes', sorted(map(len,comm),reverse=True))
print(E.head(15).to_string()); print(N.head(15).to_string())
for i,cs in enumerate(sorted(comm,key=len,reverse=True)[:6]):
    print(i, sorted(cs, key=lambda n:-G.degree(n,weight='weight'))[:10])

print('--- top by jaccard (n_same>=3)'); print(E[E.n_same_block>=3].sort_values('jaccard',ascending=False).head(12)[['source','target','n_same_block','blocks_source','blocks_target','jaccard','pmi','npmi']].to_string())
print('--- top by npmi (n_same>=3)'); print(E[E.n_same_block>=3].sort_values('npmi',ascending=False).head(12)[['source','target','n_same_block','blocks_source','blocks_target','jaccard','pmi','npmi']].to_string())
print(E[(E.source=='Soumaoro')&(E.target=='Soundjata')][['n_same_block','blocks_source','blocks_target','jaccard','pmi','npmi']])
print('pairs with n_same==1:', int((E.n_same_block==1).sum()), '| n_same==0 (NaN):', int((E.n_same_block==0).sum()))
