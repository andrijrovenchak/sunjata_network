"""Step 2. Networks and measures for the comparison texts (all but Sunjata).

    python prep_texts.py          # once: sentences from the Gutenberg texts
    python run_comparison.py      # about 10-30 minutes on one core; writes ../results/

Writes ../results/comparison_network_metrics.csv and ../results/comparison_assortativity_bootstrap.csv.
Options: --drop-gods  sensitivity run without the node 'God' (Beowulf) and 'Dieu' (Candide)
"""
import sys, pandas as pd, networkx as nx
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))   # the modules sit next to this file
from matching import get_units, get_units2
from netmetrics import graph, remove, split, hero_of, metrics, attack, boot
RES = Path(__file__).resolve().parent.parent / 'results'; RES.mkdir(exist_ok=True)
DROP_GODS = '--drop-gods' in sys.argv
drop1 = {'beowulf': ('God',), 'candide': ('Dieu',)} if DROP_GODS else {}
# (label, key in the sentence file, name list, uses chapter ranges, batch)
TEXTS = [('Beowulf', 'beowulf', 'beowulf', False, 1), ('Candide', 'candide', 'candide', False, 1),
         ('Forsyte Part I', 'forsyte_partI', 'forsyte', False, 1), ('Gallic War I-IV', 'gallic_I-IV', 'gallic', False, 1),
         ('Gallic War I-VII', 'gallic_I-VII', 'gallic', False, 1),
         ('Laxdaela Saga', 'laxdaela', 'laxdaela', True, 2), ('Pride and Prejudice (ch. 1-22)', 'austen_vol1', 'austen', False, 2),
         ('Pride and Prejudice (full)', 'austen_full', 'austen', False, 2), ('St Francis (Sabatier, ch. I-XX)', 'sabatier', 'sabatier', False, 2)]
COLS = ['text', 'unit', 'links', 'scenario', 'hero', 'N', 'E', 'mean_deg', 'k_max', 'giant_pct', 'C', 'C_rand', 'path', 'path_rand', 'S',
        'r_k', 'gamma', 'Q', 'att_top5', 'att_rand5', 'diam', 'n_comm']
rows, boots = [], []
for label, key, d, chap, batch in TEXTS:
    for ut in ('w', 's'):
        if batch == 1: sent, win, ns, nw = get_units(key, d, 15, drop=drop1.get(d, ()))
        else: sent, win, ns, nw, _ = get_units2(key, d, 15, chap)
        units, total = (win, nw) if ut == 'w' else (sent, ns); uname = '15-word windows' if ut == 'w' else 'sentences'
        h = hero_of(units)
        for mode in ('same', 'adj'):
            for scen, U in (('full', units), ('hero removed', remove(units, h)), ('hero split 3', split(units, h, 3, total)),
                            ('hero split 5', split(units, h, 5, total))):
                G = graph(U, mode)
                if G.number_of_edges() < 5: continue
                r = metrics(G, nrand=30); r.update(text=label, unit=uname, links='same unit' if mode == 'same' else 'same or neighboring unit',
                                                   scenario=scen, hero=h)
                if mode == 'same' and scen == 'full':
                    Gc = G.copy(); Gc.remove_nodes_from(list(nx.isolates(Gc)))
                    r['att_top5'] = attack(Gc, 0.05, 'betweenness'); r['att_rand5'] = attack(Gc, 0.05, 'random')
                rows.append(r)
        if ut == 'w':
            res, dd = boot(units, total, h, 'same')
            boots.append(dict(text=label, unit=uname, **{f'r_{k}_95CI': f'[{v[0]}, {v[2]}] med {v[1]}' for k, v in res.items()},
                              **{f'delta_{k}_95CI': f'[{v[0]}, {v[2]}]' for k, v in dd.items()}))
    print('done', label, flush=True)
tag = '_no_gods' if DROP_GODS else ''
T = pd.DataFrame(rows).reindex(columns=COLS); T.to_csv(RES / f'comparison_network_metrics{tag}.csv', index=False)
pd.DataFrame(boots).to_csv(RES / f'comparison_assortativity_bootstrap{tag}.csv', index=False)
