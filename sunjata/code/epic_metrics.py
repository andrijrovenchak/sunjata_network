import pandas as pd, numpy as np, itertools, collections, json, networkx as nx
OUT='/mnt/user-data/outputs'
m = pd.read_csv(f'{OUT}/sunjata_mentions.csv', keep_default_na=False)
c = m[(m.type=='character') & (m.ambiguous!='yes')]
ROWS = {r: set(g) for r, g in c.assign(unit=c.block+26).groupby('unit').entity}
R0, R1 = 27, 2391

def build(rowsets, mode='same', cap=None):
    """rowsets: dict row -> set(node). mode 'same' (co-occur in a row) or 'adj' (also in neighbouring rows)."""
    G = nx.Graph()
    for r, s in rowsets.items():
        if cap and len(s) > cap: continue
        for a, b in itertools.combinations(sorted(s), 2): G.add_edge(a, b)
        if mode == 'adj':
            for a in s:
                for b in rowsets.get(r+1, ()):
                    if a != b and not (cap and len(rowsets[r+1]) > cap): G.add_edge(a, b)
    return G

def split_nodes(rowsets, name, k, how='length'):
    """replace node `name` by k nodes name#1..name#k according to row position."""
    rows = sorted(r for r, s in rowsets.items() if name in s)
    if how == 'length': edges = np.linspace(R0, R1+1, k+1)
    else: edges = np.quantile(rows, np.linspace(0, 1, k+1)); edges[-1] += 1
    out = {}
    for r, s in rowsets.items():
        s2 = set(s)
        if name in s2:
            i = int(np.searchsorted(edges, r, side='right')) - 1; i = min(max(i, 0), k-1)
            s2.discard(name); s2.add(f'{name}#{i+1}')
        out[r] = s2
    return out

def remove_node(rowsets, name):
    return {r: s - {name} for r, s in rowsets.items()}

def powerlaw_gamma(deg, kmin=2):
    d = np.array([x for x in deg if x >= kmin])
    return 1 + len(d)/np.sum(np.log(d/(kmin-0.5))) if len(d) > 5 else np.nan

def metrics(G, nrand=40, seed=0):
    G = G.copy(); G.remove_nodes_from(list(nx.isolates(G)))
    N, E = G.number_of_nodes(), G.number_of_edges()
    gc = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    deg = [d for _, d in G.degree()]
    C = nx.average_clustering(G)
    l = nx.average_shortest_path_length(gc); diam = nx.diameter(gc)
    rng = np.random.default_rng(seed); Cr, lr = [], []
    for i in range(nrand):
        H = nx.Graph(nx.configuration_model(deg, seed=int(rng.integers(1e9))))
        H.remove_edges_from(nx.selfloop_edges(H))
        Cr.append(nx.average_clustering(H))
        g = H.subgraph(max(nx.connected_components(H), key=len))
        lr.append(nx.average_shortest_path_length(g))
    Crand, lrand = np.mean(Cr), np.mean(lr)
    comms = nx.community.louvain_communities(G, seed=1)
    return dict(N=N, E=E, mean_deg=round(2*E/N, 2), k_max=max(deg), giant_pct=round(100*gc.number_of_nodes()/N, 1),
                C=round(C, 3), C_rand=round(Crand, 3), path=round(l, 2), path_rand=round(lrand, 2), diam=diam,
                S=round((C/Crand)/(l/lrand), 2), r_k=round(nx.degree_assortativity_coefficient(G), 3),
                gamma=round(powerlaw_gamma(deg), 2), Q=round(nx.community.modularity(G, comms), 3), n_comm=len(comms))

def attack(G, frac=0.05, by='betweenness', reps=30, seed=0):
    G = G.copy(); G.remove_nodes_from(list(nx.isolates(G))); N = G.number_of_nodes(); n = max(1, round(frac*N))
    gcs = lambda H: max(len(x) for x in nx.connected_components(H))/N*100 if H.number_of_nodes() else 0
    if by == 'random':
        rng = np.random.default_rng(seed); v = []
        for _ in range(reps):
            H = G.copy(); H.remove_nodes_from(rng.choice(list(G.nodes), n, replace=False)); v.append(gcs(H))
        return round(float(np.mean(v)), 1)
    score = nx.betweenness_centrality(G) if by == 'betweenness' else dict(G.degree())
    H = G.copy(); H.remove_nodes_from(sorted(score, key=score.get, reverse=True)[:n]); return round(gcs(H), 1)

if __name__ == '__main__':
    sz = collections.Counter(len(s) for s in ROWS.values())
    print('distinct characters per row (rows with >=1):', sorted(sz.items()))
    print('rows with >=2:', sum(v for k, v in sz.items() if k >= 2), ' rows with >=6:', sum(v for k, v in sz.items() if k >= 6))
    big = sorted(((len(s), r) for r, s in ROWS.items()), reverse=True)[:8]; print('largest rows', big)
