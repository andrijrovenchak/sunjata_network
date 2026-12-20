"""Networks from units, hero removal / splitting, structural measures, targeted attack, bootstrap."""
import collections, itertools
import numpy as np, networkx as nx

def graph(units, mode='same', thr=1):
    """binary network: characters linked if they share a unit ('same') or share/neighbour a unit ('adj')"""
    c = collections.Counter()
    for r, s in units.items():
        for a, b in itertools.combinations(sorted(s), 2): c[(a, b)] += 1
        if mode == 'adj':
            for a in s:
                for b in units.get(r + 1, ()):
                    if a != b: c[tuple(sorted((a, b)))] += 1
    G = nx.Graph()
    for (a, b), n in c.items():
        if n >= thr: G.add_edge(a, b)
    return G
def remove(units, n): return {r: s - {n} for r, s in units.items()}
def split(units, n, k, total):
    """replace node n by k nodes n#1..n#k, one for each of k slices of equal text length"""
    edges = np.linspace(0, total, k + 1); out = {}
    for r, s in units.items():
        s2 = set(s)
        if n in s2:
            i = min(max(int(np.searchsorted(edges, r, side='right')) - 1, 0), k - 1); s2.discard(n); s2.add(f'{n}#{i+1}')
        out[r] = s2
    return out
def hero_of(units):
    G = graph(units); return max(G.degree, key=lambda x: x[1])[0]

def powerlaw_gamma(deg, kmin=2):
    d = np.array([x for x in deg if x >= kmin])
    return 1 + len(d) / np.sum(np.log(d / (kmin - 0.5))) if len(d) > 5 else np.nan
def metrics(G, nrand=40, seed=0):
    G = G.copy(); G.remove_nodes_from(list(nx.isolates(G)))
    N, E = G.number_of_nodes(), G.number_of_edges()
    gc = G.subgraph(max(nx.connected_components(G), key=len)).copy()
    deg = [d for _, d in G.degree()]
    C = nx.average_clustering(G)
    l = nx.average_shortest_path_length(gc); diam = nx.diameter(gc)
    rng = np.random.default_rng(seed); Cr, lr = [], []
    for i in range(nrand):                              # random graphs with the same degree sequence
        H = nx.Graph(nx.configuration_model(deg, seed=int(rng.integers(1e9))))
        H.remove_edges_from(nx.selfloop_edges(H))
        Cr.append(nx.average_clustering(H))
        g = H.subgraph(max(nx.connected_components(H), key=len))
        lr.append(nx.average_shortest_path_length(g))
    Crand, lrand = np.mean(Cr), np.mean(lr)
    comms = nx.community.louvain_communities(G, seed=1)
    return dict(N=N, E=E, mean_deg=round(2 * E / N, 2), k_max=max(deg), giant_pct=round(100 * gc.number_of_nodes() / N, 1),
                C=round(C, 3), C_rand=round(Crand, 3), path=round(l, 2), path_rand=round(lrand, 2), diam=diam,
                S=round((C / Crand) / (l / lrand), 2), r_k=round(nx.degree_assortativity_coefficient(G), 3),
                gamma=round(powerlaw_gamma(deg), 2), Q=round(nx.community.modularity(G, comms), 3), n_comm=len(comms))
def attack(G, frac=0.05, by='betweenness', reps=30, seed=0):
    """share of nodes left in the largest component after removing the top `frac` of nodes (betweenness/degree) or `frac` at random"""
    G = G.copy(); G.remove_nodes_from(list(nx.isolates(G))); N = G.number_of_nodes(); n = max(1, round(frac * N))
    gcs = lambda H: max(len(x) for x in nx.connected_components(H)) / N * 100 if H.number_of_nodes() else 0
    if by == 'random':
        rng = np.random.default_rng(seed); v = []
        for _ in range(reps):
            H = G.copy(); H.remove_nodes_from(rng.choice(list(G.nodes), n, replace=False)); v.append(gcs(H))
        return round(float(np.mean(v)), 1)
    score = nx.betweenness_centrality(G) if by == 'betweenness' else dict(G.degree())
    H = G.copy(); H.remove_nodes_from(sorted(score, key=score.get, reverse=True)[:n]); return round(gcs(H), 1)

def boot(units, total, hero, mode, B=200, thr=1, seed=0):
    """bootstrap over units of text (with replacement); r for the full network and after hero removal / split into 3 / 5"""
    rng = np.random.default_rng(seed); keys = np.arange(total); out = {k: [] for k in ('full', 'removed', 'split3', 'split5')}
    for _ in range(B):
        draw = rng.choice(keys, total, replace=True); U = {}
        for j, u in enumerate(np.sort(draw)):
            if u in units: U[u + j * 1e-6] = units[u]
        for k, V in (('full', U), ('removed', remove(U, hero)), ('split3', split(U, hero, 3, total)), ('split5', split(U, hero, 5, total))):
            G = graph(V, mode, thr); G.remove_nodes_from(list(nx.isolates(G)))
            if G.number_of_edges() < 3 or len(set(dict(G.degree).values())) < 2: out[k].append(np.nan); continue
            out[k].append(nx.degree_assortativity_coefficient(G))
    res = {k: np.round(np.nanpercentile(v, [2.5, 50, 97.5]), 3) for k, v in out.items()}
    d = {k: np.round(np.nanpercentile(np.array(out[k]) - np.array(out['full']), [2.5, 50, 97.5]), 3) for k in ('removed', 'split3', 'split5')}
    return res, d
