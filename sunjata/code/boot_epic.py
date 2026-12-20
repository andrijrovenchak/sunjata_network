import sys; sys.path.insert(0,'scripts_blk')
from epic_metrics import *
import numpy as np, networkx as nx, pandas as pd
rowids = sorted(ROWS)            # rows with >=1 character
allrows = np.arange(R0, R1+1)    # resample over ALL text rows (empty ones included)
rng = np.random.default_rng(42)
def rk(rs, mode='same', cap=None):
    G = build(rs, mode, cap); G.remove_nodes_from(list(nx.isolates(G)))
    return nx.degree_assortativity_coefficient(G), nx.average_clustering(G)
def resample():
    draw = rng.choice(allrows, len(allrows), replace=True)
    out = {}
    for i, r in enumerate(draw):       # new key i keeps text order via sorted draw
        pass
    draw = np.sort(draw)
    # keep original row number for the time-split, but allow repeats: use (row + tiny offset) keys
    return {r + j*1e-6: ROWS[r] for j, r in enumerate(draw) if r in ROWS}
def run(cap=None, B=300):
    res = {k: [] for k in ('full','removed','split3','split5')}
    for b in range(B):
        rs = resample()
        res['full'].append(rk(rs,'same',cap))
        res['removed'].append(rk(remove_node(rs,'Soundjata'),'same',cap))
        res['split3'].append(rk(split_nodes(rs,'Soundjata',3,'length'),'same',cap))
        res['split5'].append(rk(split_nodes(rs,'Soundjata',5,'length'),'same',cap))
    rows=[]
    for k,v in res.items():
        a=np.array(v); 
        rows.append((k, *np.round(np.nanpercentile(a[:,0],[2.5,50,97.5]),3), *np.round(np.nanpercentile(a[:,1],[2.5,50,97.5]),3)))
    return pd.DataFrame(rows, columns=['scenario','r_lo','r_med','r_hi','C_lo','C_med','C_hi']), res
for cap in (None,5):
    d,res = run(cap); print('cap',cap); print(d.to_string(index=False))
    # paired differences
    f=np.array(res['full'])[:,0]
    for k in ('removed','split3','split5'):
        diff=np.array(res[k])[:,0]-f; print(f'  r({k}) - r(full): median {np.median(diff):.3f}, 95% [{np.percentile(diff,2.5):.3f}, {np.percentile(diff,97.5):.3f}], P(diff>0)={np.mean(diff>0):.2f}')
