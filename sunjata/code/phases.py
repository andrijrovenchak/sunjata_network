import sys,itertools,collections,numpy as np,pandas as pd,networkx as nx
sys.path.insert(0,'.')
from cmp_metrics import graph,remove
from epic_metrics import metrics
O='/mnt/user-data/outputs/'
m=pd.read_csv(O+'sunjata_mentions.csv',keep_default_na=False); c=m[(m.type=='character')&(m.ambiguous!='yes')]
RB=pd.read_csv('/home/claude/results/sunjata_row_to_block.csv').set_index('row').block
bu=lambda r:int(RB.loc[r])+26
ROWS={int(r):set(g) for r,g in c.assign(unit=c.block+26).groupby('unit').entity}      # key = block+26
LAST=2391
CH0=[(27,'La parole du griot'),(54,'Les premiers rois du Manding'),(118,'La femme-buffle'),(391,"L'enfant-lion"),(453,"L'enfance"),(542,'Le réveil du lion'),(789,"L'exil"),(1141,'Soumaoro Kanté, le roi-sorcier'),(1196,'Histoire'),(1271,'Les feuilles de baobab'),(1414,'Le retour'),(1614,'Le nom des héros'),(1681,'Nana Triban et Balla Fasséké'),(1775,'Krina'),(2107,"L'empire"),(2188,'Kouroukan-Fougan'),(2343,'Niani'),(2450,'Le Manding éternel')]
CH=[(bu(r),n) for r,n in CH0]
_S=[bu(r) for r in (27,391,789,1141,1414,2107)]
PH=[('A ancestry and birth',_S[0],_S[1]-1),('B childhood',_S[1],_S[2]-1),('C exile',_S[2],_S[3]-1),('D Soumaoro and preparation',_S[3],_S[4]-1),('E return and war',_S[4],_S[5]-1),('F empire',_S[5],LAST)]
def sub(lo,hi): return {r:s for r,s in ROWS.items() if lo<=r<=hi}
def phase_of(r):
    for i,(n,lo,hi) in enumerate(PH):
        if lo<=r<=hi: return i
H='Soundjata'
def split_by(units,cuts):    # cuts: sorted boundaries (list of first rows of slices 2..k)
    out={}
    for r,s in units.items():
        s2=set(s)
        if H in s2:
            k=int(np.searchsorted(cuts,r,side='right')); s2.discard(H); s2.add(f'{H}#{k+1}')
        out[r]=s2
    return out
def rassort(U):
    G=graph(U); G.remove_nodes_from(list(nx.isolates(G)))
    return nx.degree_assortativity_coefficient(G) if G.number_of_edges()>=3 and len(set(dict(G.degree).values()))>1 else np.nan
if __name__=='__main__':
    rows=[];casts={}
    for i,(n,lo,hi) in enumerate(PH):
        U=sub(lo,hi); G=graph(U); G.remove_nodes_from(list(nx.isolates(G))); casts[i]=set(G.nodes)
        nrows=hi-lo+1; hrows=sum(H in s for s in U.values())
        d=dict(G.degree); top=sorted(d,key=d.get,reverse=True)[:3]
        met=metrics(G,nrand=30) if G.number_of_edges()>5 else {}
        rows.append(dict(phase=n,blocks=nrows,blocks_with_chars=len(U),N=G.number_of_nodes(),E=G.number_of_edges(),hero_block_share=round(hrows/nrows,3),
            hero_degree=d.get(H,0),hub_share=round(max(d.values())/(G.number_of_nodes()-1),2),top3='; '.join(f'{t} {d[t]}' for t in top),
            r=round(met.get('r_k',np.nan),3),C=met.get('C'),C_rand=met.get('C_rand'),giant_pct=met.get('giant_pct')))
    T=pd.DataFrame(rows); pd.set_option('display.width',250); print(T.to_string())
    T.to_csv(O+'sunjata_phase_networks.csv',index=False)
    # cast overlap
    J=pd.DataFrame([[len(casts[i]&casts[j])/len(casts[i]|casts[j]) for j in casts] for i in casts],index=[p[0] for p in PH],columns=[p[0][0] for p in PH]).round(2); print(J)
    allc=set().union(*casts.values()); cnt=collections.Counter(x for s in casts.values() for x in s)
    print('characters',len(allc),'present in 1 phase',sum(v==1 for v in cnt.values()),'in >=4',sum(v>=4 for v in cnt.values()))
    only=collections.defaultdict(list)
    for x,v in cnt.items():
        if v==1: only[[i for i in casts if x in casts[i]][0]].append(x)
    print({PH[i][0]:len(v) for i,v in only.items()})
    pd.DataFrame([dict(entity=x,phases_present=cnt[x],phases=''.join(PH[i][0][0] for i in casts if x in casts[i]),blocks=sum(x in s for s in ROWS.values())) for x in sorted(allc,key=lambda z:-cnt[z])]).to_csv(O+'sunjata_phase_cast.csv',index=False)
    # hero split: natural phases vs equal-length slices vs random cut points
    tot_lo,tot_hi=27,LAST; full=ROWS
    print('r full',round(rassort(full),3),'hero removed',round(rassort(remove(full,H)),3))
    nat=[p[1] for p in PH[1:]]; print('split at 5 narrative boundaries (6 phases)',round(rassort(split_by(full,nat)),3))
    for k in (3,6): 
        eq=list(np.linspace(tot_lo,tot_hi,k+1)[1:-1]); print(f'equal-length split in {k}',round(rassort(split_by(full,eq)),3))
    rng=np.random.default_rng(1); vals=[]
    for _ in range(1000):
        cuts=sorted(rng.choice(np.arange(tot_lo+50,tot_hi-50),5,replace=False)); vals.append(rassort(split_by(full,cuts)))
    vals=np.array(vals); print('random 5 cuts: mean %.3f  2.5-97.5%% [%.3f, %.3f]'%(np.nanmean(vals),*np.nanpercentile(vals,[2.5,97.5])))
    print('share of random splits with r >= narrative value:',np.nanmean(vals>=rassort(split_by(full,nat))))
    # chapter-level split (18 chapters)
    chn=[c[0] for c in CH[1:]]; print('split by 17 chapter boundaries (18 slices)',round(rassort(split_by(full,chn)),3))
    # bootstrap over rows for narrative split change
    keys=np.array(sorted(ROWS)); rng=np.random.default_rng(2); dl=[];lv=[]
    allrows=np.arange(tot_lo,tot_hi+1)
    for _ in range(300):
        draw=np.sort(rng.choice(allrows,len(allrows),replace=True)); U={}
        for j,u in enumerate(draw):
            if u in ROWS: U[u+j*1e-6]=ROWS[u]
        # positions: boundaries are on original scale; resampled rows keep original row numbers so slices stay valid
        U2={ (u if False else k):s for k,s in U.items()}
        a=rassort(U2); b=rassort(split_by(U2,nat))
        if not(np.isnan(a) or np.isnan(b)): dl.append(b-a); lv.append(b)
    print('bootstrap: change in r after narrative split  median %.3f 95%% [%.3f, %.3f]; level 95%% [%.3f, %.3f]'%(np.median(dl),*np.percentile(dl,[2.5,97.5]),*np.percentile(lv,[2.5,97.5])))
