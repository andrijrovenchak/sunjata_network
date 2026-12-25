"""Compare ../results/*.csv (your run) with the tables behind the paper, ../../sunjata/data/comparison_*_v2.csv
(the rows of the Sunjata networks are left out: they are not produced by this code).

    python check_against_saved.py

Columns checked exactly: N, E, k_max, giant_pct, C, path, r_k, gamma, att_top5, att_rand5 and all bootstrap intervals.
Not checked: C_rand, path_rand, S, Q, n_comm, diam. They depend on random graphs (configuration model) and on the
Louvain implementation, so they can differ in the second or third digit between networkx versions.
"""
import pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parent.parent / 'results'
S = Path(__file__).resolve().parent.parent.parent / 'sunjata' / 'data'

def saved(name):
    d = pd.read_csv(S / name)
    return d[~d['text'].str.startswith('Sunjata')]

new = pd.read_csv(R / 'comparison_network_metrics.csv'); old = saved('comparison_network_metrics_v2.csv')
key = ['text', 'unit', 'links', 'scenario']
m = old.merge(new, on=key, how='outer', suffixes=('_old', '_new'), indicator=True)
print('rows: saved', len(old), 'new', len(new), '| only in one of them:', int((m._merge != 'both').sum()))
ok = True
for c in ['hero', 'N', 'E', 'k_max', 'giant_pct', 'C', 'path', 'r_k', 'gamma', 'att_top5', 'att_rand5']:
    a, b = m[c + '_old'], m[c + '_new']
    nd = int((~((a == b) | (a.isna() & b.isna()))).sum()) if c == 'hero' else int((~(((a - b).abs() < 1e-9) | (a.isna() & b.isna()))).sum())
    print(f'  {c:10s}', 'identical' if nd == 0 else f'{nd} rows differ'); ok &= nd == 0
bo = saved('comparison_assortativity_bootstrap_v2.csv'); bn = pd.read_csv(R / 'comparison_assortativity_bootstrap.csv')
mm = bo.merge(bn, on=['text', 'unit'], suffixes=('_o', '_n'))
for c in [c for c in bo.columns if c not in ('text', 'unit')]:
    same = bool((mm[c + '_o'] == mm[c + '_n']).all()); ok &= same
    print(f'  {c:20s}', 'identical' if same else 'DIFFERENT')
print('ALL CHECKED COLUMNS REPRODUCE' if ok else 'SOME COLUMNS DIFFER')
