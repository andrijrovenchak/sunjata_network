import sys; sys.path.insert(0,'scripts_blk')
from epic_metrics import *
import pandas as pd
rows=[]
def add(label, G, **kw):
    d=metrics(G); d['scenario']=label; d.update(kw); rows.append(d)
for mode,cap,tag in [('same',None,'A same-row'),('same',5,'B same-row, rows>5 chars dropped'),('adj',None,'C same+adjacent rows')]:
    base = ROWS
    add(f'{tag} | full', build(base,mode,cap), net=tag, variant='full')
    add(f'{tag} | Sunjata removed', build(remove_node(base,'Soundjata'),mode,cap), net=tag, variant='removed')
    for k in (2,3,4,5,6,8,10,15,20):
        add(f'{tag} | Sunjata split into {k} (equal text length)', build(split_nodes(base,'Soundjata',k,'length'),mode,cap), net=tag, variant=f'split{k}')
    if mode=='same':
        for k in (3,5,10):
            add(f'{tag} | Sunjata split into {k} (equal mentions)', build(split_nodes(base,'Soundjata',k,'mentions'),mode,cap), net=tag, variant=f'splitM{k}')
        b2 = split_nodes(split_nodes(base,'Soundjata',5,'length'),'Soumaoro',5,'length')
        add(f'{tag} | Sunjata and Soumaoro each split into 5', build(b2,mode,cap), net=tag, variant='split2x5')
D=pd.DataFrame(rows); cols=['scenario','N','E','mean_deg','k_max','giant_pct','C','C_rand','path','path_rand','diam','S','r_k','gamma','Q','n_comm']
D[cols].to_csv('epic_metrics_all.csv',index=False)
pd.set_option('display.width',250)
print(D[D.net=='A same-row'][cols].to_string(index=False))
print(); print(D[D.net.str.startswith('B')][cols].head(5).to_string(index=False))
print(); print(D[D.net.str.startswith('C')][cols].head(5).to_string(index=False))
# attacks on full network A
G=build(ROWS,'same')
print('attack (A full): top5% betweenness', attack(G,0.05,'betweenness'), '| top5% degree', attack(G,0.05,'degree'), '| random5%', attack(G,0.05,'random'))
G2=build(remove_node(ROWS,'Soundjata'),'same')
print('attack (A Sunjata removed): top5% betw', attack(G2,0.05,'betweenness'), '| random', attack(G2,0.05,'random'))
