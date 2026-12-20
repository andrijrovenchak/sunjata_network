#!/usr/bin/env python3
"""Signed-network analysis of the Sunjata character network (Sections 3.5 and 4.4).

Input
-----
sunjata_signed_block_pairs.csv, one row per pair of characters named in the same
aligned block, with the label assigned after reading the block in French:
F (friendly), H (hostile) or N (neutral co-mention).  Columns used: block, source,
target and the label column.  A french_text column, if present, is ignored.

Method
------
* A link takes its sign from the blocks in which the pair co-occurs; neutral
  blocks are ignored.  Main rule: majority of friendly and hostile blocks (a tie
  gives no link).  Check: any hostile block makes the link hostile.
* A triangle is balanced if it has an even number of hostile links.
* Balance is compared with the share of unbalanced triangles after the signs are
  shuffled over the links (1,500 shuffles).
* The fit to two opposing camps is the smallest number of links that a two-camp
  split breaks (local search, 200 random restarts), compared with shuffled signs
  (60 shuffled networks, 15 restarts each).
* Scenarios: the full network, the hero (Soundjata) removed, and the hero split
  into 3 or 5 nodes by textual position (equal stretches of the 2,365 blocks).
* Strong links: only links with at least 1, 2 or 3 signed blocks.

Run:  python signed_network_analysis.py [path/to/sunjata_signed_block_pairs.csv] [--out DIR]
Needs: numpy, pandas, networkx.  Seeds are fixed, so the output is reproducible.
"""
import argparse
import itertools
import os

import networkx as nx
import numpy as np
import pandas as pd

HERO = 'Soundjata'      # node name of Sunjata in the character dictionary
N_BLOCKS = 2365         # number of aligned blocks in the text (blocks are numbered 1..2365)


def load_pairs(path):
    D = pd.read_csv(path, usecols=lambda c: c != 'french_text', keep_default_na=False)
    lab = [c for c in D.columns if c.startswith('label')][0]
    D = D.rename(columns={lab: 'label'})
    if not set(D['label']) <= {'F', 'H', 'N'}:
        raise ValueError('labels must be F, H or N: %s' % sorted(set(D['label'])))
    return D[['block', 'source', 'target', 'label']]


def split_hero(D, name, k):
    """Split a node into k nodes by the position (block number) of each co-occurrence."""
    edges = np.linspace(1, N_BLOCKS + 1, k + 1)
    D = D.copy()

    def f(n, b):
        if n != name:
            return n
        i = min(max(int(np.searchsorted(edges, b, side='right')) - 1, 0), k - 1)
        return '%s#%d' % (name, i + 1)
    D['source'] = [f(n, b) for n, b in zip(D.source, D.block)]
    D['target'] = [f(n, b) for n, b in zip(D.target, D.block)]
    return D


def drop_node(D, name):
    return D[(D.source != name) & (D.target != name)]


def edges_from(D):
    """Counts of friendly and hostile blocks for each pair (neutral blocks are ignored)."""
    D = D[D.label != 'N'].copy()
    D['pair'] = [tuple(sorted(p)) for p in zip(D.source, D.target)]
    g = D.groupby('pair').label.value_counts().unstack(fill_value=0).reindex(columns=['F', 'H'], fill_value=0)
    g.columns = ['n_friendly', 'n_hostile']
    return g


def signed_graph(E, rule='majority'):
    G = nx.Graph()
    for (a, b), r in E.iterrows():
        if rule == 'majority':
            if r.n_friendly == r.n_hostile:
                continue
            s = 1 if r.n_friendly > r.n_hostile else -1
        else:  # any hostile block makes the link hostile
            s = -1 if r.n_hostile > 0 else 1
        G.add_edge(a, b, sign=s)
    return G


def triangles(G):
    tri = set()
    for a, b in G.edges:
        for c in set(G[a]) & set(G[b]):
            tri.add(tuple(sorted((a, b, c))))
    return tri


def balance(G):
    tri = triangles(G)
    s = lambda u, v: G[u][v]['sign']
    unb = sum(1 for a, b, c in tri if s(a, b) * s(b, c) * s(a, c) < 0)
    return len(tri), unb


def null_balance(G, reps=3000, seed=0):
    rng = np.random.default_rng(seed)
    E = list(G.edges)
    signs = np.array([G[u][v]['sign'] for u, v in E])
    tri = triangles(G)
    idx = {frozenset(e): i for i, e in enumerate(E)}
    T = np.array([[idx[frozenset((a, b))], idx[frozenset((b, c))], idx[frozenset((a, c))]] for a, b, c in tri])
    out = []
    for _ in range(reps):
        sg = rng.permutation(signs)
        out.append(np.mean(np.prod(sg[T], axis=1) < 0) * 100)
    return np.array(out)


def frustration(G, restarts=200, seed=0):
    """Fewest links broken by a split into two camps (friendly inside, hostile between)."""
    nodes = list(G.nodes)
    rng = np.random.default_rng(seed)
    best = 10 ** 9
    for _ in range(restarts):
        side = {n: int(rng.integers(2)) for n in nodes}

        def cost_node(n, sd):
            c = 0
            for m in G[n]:
                same = (side[m] == sd)
                sgn = G[n][m]['sign']
                c += (1 if (sgn < 0 and same) or (sgn > 0 and not same) else 0)
            return c
        improved = True
        while improved:
            improved = False
            for n in rng.permutation(nodes):
                if cost_node(n, 1 - side[n]) < cost_node(n, side[n]):
                    side[n] = 1 - side[n]
                    improved = True
        tot = sum(1 for u, v in G.edges if (G[u][v]['sign'] > 0) != (side[u] == side[v]))
        if tot < best:
            best = tot
    return best


def frustration_null(G, reps=200, seed=1):
    rng = np.random.default_rng(seed)
    E = list(G.edges)
    signs = np.array([G[u][v]['sign'] for u, v in E])
    out = []
    for i in range(reps):
        H = nx.Graph()
        sg = rng.permutation(signs)
        for (u, v), s in zip(E, sg):
            H.add_edge(u, v, sign=int(s))
        out.append(frustration(H, restarts=15, seed=i))
    return np.array(out)


def scenario_row(label, D):
    E = edges_from(D)
    res = {'scenario': label}
    for rule in ('majority', 'any_hostile'):
        G = signed_graph(E, rule)
        nt, nu = balance(G)
        nb = null_balance(G, 1500)
        fr = frustration(G)
        fn = frustration_null(G, 60)
        res.update({
            f'{rule}:nodes': G.number_of_nodes(),
            f'{rule}:edges': G.number_of_edges(),
            f'{rule}:hostile_edges': sum(1 for u, v in G.edges if G[u][v]['sign'] < 0),
            f'{rule}:triangles': nt,
            f'{rule}:unbalanced_pct': round(100 * nu / nt, 1) if nt else np.nan,
            f'{rule}:unbalanced_null_pct': round(nb.mean(), 1),
            f'{rule}:p_value': round(float(np.mean(nb <= 100 * nu / nt)), 4) if nt else np.nan,
            f'{rule}:frustrated_edges_2camps': fr,
            f'{rule}:frustrated_null': round(fn.mean(), 1),
            f'{rule}:frustration_pct': round(100 * fr / G.number_of_edges(), 1)})
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('csv', nargs='?', default='sunjata_signed_block_pairs.csv')
    ap.add_argument('--out', help='folder for signed_balance.csv and signed_strong_links.csv')
    a = ap.parse_args()

    D = load_pairs(a.csv)
    E0 = edges_from(D)
    print('blocks with at least two characters:', D.block.nunique())
    print('labeled pairs: F %d  H %d  N %d  (total %d)' % tuple(
        [int((D.label == x).sum()) for x in 'FHN'] + [len(D)]))
    both = int(((E0.n_friendly > 0) & (E0.n_hostile > 0)).sum())
    print('links with friendly only %d | hostile only %d | both signs %d' % (
        int(((E0.n_friendly > 0) & (E0.n_hostile == 0)).sum()),
        int(((E0.n_friendly == 0) & (E0.n_hostile > 0)).sum()), both))
    pd.set_option('display.width', 250)
    pd.set_option('display.max_columns', 50)

    scen = [('full', D), ('Sunjata removed', drop_node(D, HERO))] + \
           [('Sunjata split into %d' % k, split_hero(D, HERO, k)) for k in (3, 5)]
    T = pd.DataFrame([scenario_row(lab, D_) for lab, D_ in scen])
    print(T.T.to_string())

    rows = []
    print()
    for thr in (1, 2, 3):
        for lab, D_ in [('full', D), ('Sunjata removed', drop_node(D, HERO)),
                        ('Sunjata split 3', split_hero(D, HERO, 3))]:
            E = edges_from(D_)
            E = E[(E.n_friendly + E.n_hostile) >= thr]
            G = signed_graph(E)
            if G.number_of_edges() == 0:
                continue
            nt, nu = balance(G)
            nb = null_balance(G, 1500) if nt else np.array([np.nan])
            fr = frustration(G, 100)
            nh = sum(1 for u, v in G.edges if G[u][v]['sign'] < 0)
            print(f'>= {thr} rows | {lab:16s} nodes {G.number_of_nodes():3d} edges {G.number_of_edges():3d} '
                  f'hostile {nh:2d} triads {nt:3d} unbalanced {100 * nu / max(nt, 1):5.1f}% '
                  f'(shuffled {nb.mean():.1f}%) frustrated {fr}')
            rows.append(dict(min_blocks=thr, scenario=lab, nodes=G.number_of_nodes(), edges=G.number_of_edges(),
                             hostile=nh, triangles=nt, unbalanced_pct=round(100 * nu / max(nt, 1), 1),
                             shuffled_pct=round(nb.mean(), 1), frustrated=fr))
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        T.to_csv(os.path.join(a.out, 'signed_balance.csv'), index=False)
        pd.DataFrame(rows).to_csv(os.path.join(a.out, 'signed_strong_links.csv'), index=False)


if __name__ == '__main__':
    main()
