import sys; sys.path.insert(0,'/tmp/claude-0/s/368703139284/scratchpad/scripts_blk')
from cmp_metrics import graph, remove, split, nx, np, pd, itertools, collections
from epic_metrics import metrics
OUT='/mnt/user-data/outputs'
m=pd.read_csv(f'{OUT}/sunjata_mentions.csv',keep_default_na=False)
c=m[(m.type=='character')&(m.ambiguous!='yes')].copy(); c['u']=c.block-1
N=2365
U={l:{int(u):set(g) for u,g in c[c.lang==l].groupby('u').entity} for l in ('fr','bam')}
U['both']={int(u):set(g) for u,g in c.groupby('u').entity}
print('mentions: fr',int((c.lang=="fr").sum()),'bam',int((c.lang=="bam").sum()))
# ---- row level agreement
rows=sorted(set(U['fr'])|set(U['bam']))
ex=sum(1 for r in rows if U['fr'].get(r,set())==U['bam'].get(r,set()))
jac=np.mean([len(U['fr'].get(r,set())&U['bam'].get(r,set()))/len(U['fr'].get(r,set())|U['bam'].get(r,set())) for r in rows])
pairs_fb=sum(len(U['fr'].get(r,set())&U['bam'].get(r,set())) for r in rows)
nf=sum(len(v) for v in U['fr'].values()); nb=sum(len(v) for v in U['bam'].values())
print(f'rows with a character in either language: {len(rows)}; identical sets in {ex} ({100*ex/len(rows):.1f}%); mean row Jaccard {jac:.3f}')
print(f'entity-row hits: fr {nf}, bam {nb}, both {pairs_fb}  -> share of bam hits also found in fr {100*pairs_fb/nb:.1f}%, share of fr hits also found in bam {100*pairs_fb/nf:.1f}%')
# per-entity asymmetry
cnt=collections.defaultdict(lambda:[0,0,0])
for r in rows:
    f=U['fr'].get(r,set()); b=U['bam'].get(r,set())
    for e in f|b: cnt[e][0 if (e in f and e in b) else (1 if e in f else 2)]+=1
A=pd.DataFrame([(e,*v,sum(v)) for e,v in cnt.items()],columns=['entity','rows_both','rows_fr_only','rows_bam_only','rows_any']).sort_values('rows_any',ascending=False)
A['agreement']=(A.rows_both/A.rows_any).round(3); A.to_csv(f'{OUT}/sunjata_language_agreement_by_character.csv',index=False,encoding='utf-8-sig')
print(A.head(12).to_string(index=False)); print('lowest agreement (>=10 rows):'); print(A[A.rows_any>=10].sort_values('agreement').head(10).to_string(index=False))
# ---- networks per language
res=[]; G0={}
for l in ('fr','bam','both'):
    for scen,V in (('full',U[l]),('Sunjata removed',remove(U[l],'Soundjata')),('Sunjata split 3',split(U[l],'Soundjata',3,N)),('Sunjata split 5',split(U[l],'Soundjata',5,N))):
        G=graph(V,'same'); 
        if scen=='full': G0[l]=G
        d=metrics(G,nrand=40); d.update(language={'fr':'French only','bam':'Bamana only','both':'both (used so far)'}[l],scenario=scen); res.append(d)
T=pd.DataFrame(res)[['language','scenario','N','E','mean_deg','k_max','giant_pct','C','C_rand','path','path_rand','S','r_k','gamma','Q']]
T.to_csv(f'{OUT}/sunjata_language_comparison_metrics.csv',index=False,encoding='utf-8-sig'); pd.set_option('display.width',250); print(T.to_string(index=False))
# ---- edge / node agreement
Ef={frozenset(e) for e in G0['fr'].edges}; Eb={frozenset(e) for e in G0['bam'].edges}
print(f'edges: fr {len(Ef)}, bam {len(Eb)}, both {len(Ef&Eb)}, edge Jaccard {len(Ef&Eb)/len(Ef|Eb):.3f}; share of bam edges also in fr {100*len(Ef&Eb)/len(Eb):.0f}%; of fr edges in bam {100*len(Ef&Eb)/len(Ef):.0f}%')
nodes=sorted(set(G0['fr'])|set(G0['bam']))
from scipy.stats import spearmanr
df=[G0['fr'].degree(n) if n in G0['fr'] else 0 for n in nodes]; db=[G0['bam'].degree(n) if n in G0['bam'] else 0 for n in nodes]
print('degree Spearman fr vs bam:',round(spearmanr(df,db)[0],3),'| nodes fr',G0['fr'].number_of_nodes(),'bam',G0['bam'].number_of_nodes(),'common',len(set(G0['fr'])&set(G0['bam'])))
for l in ('fr','bam'): print(l,'top hubs:',[(n,d) for n,d in sorted(G0[l].degree,key=lambda x:-x[1])[:6]])
# edges seen in >=2 rows
def thr_edges(V,t):
    cc=collections.Counter()
    for r,s in V.items():
        for a,b in itertools.combinations(sorted(s),2): cc[frozenset((a,b))]+=1
    return {e for e,n in cc.items() if n>=t}
for t in (2,3):
    a,b=thr_edges(U['fr'],t),thr_edges(U['bam'],t); print(f'edges seen in >={t} rows: fr {len(a)}, bam {len(b)}, overlap {len(a&b)} (Jaccard {len(a&b)/len(a|b):.2f})')
# community agreement
from sklearn.metrics import adjusted_rand_score
cf=nx.community.louvain_communities(G0['fr'],seed=1); cb=nx.community.louvain_communities(G0['bam'],seed=1)
lab=lambda cs:{n:i for i,s in enumerate(cs) for n in s}; lf,lb=lab(cf),lab(cb); com=sorted(set(lf)&set(lb))
print('community agreement (ARI) on common nodes:',round(adjusted_rand_score([lf[n] for n in com],[lb[n] for n in com]),3))
# paired bootstrap of r(full), delta(split3) per language
rng=np.random.default_rng(0); out={k:[] for k in ('fr','bam')}; dd={k:[] for k in ('fr','bam')}
for _ in range(200):
    draw=np.sort(rng.choice(N,N,replace=True))
    for l in ('fr','bam'):
        V={}
        for j,u in enumerate(draw):
            if u in U[l]: V[u+j*1e-6]=U[l][u]
        G=graph(V); G.remove_nodes_from(list(nx.isolates(G))); r1=nx.degree_assortativity_coefficient(G)
        G2=graph(split(V,'Soundjata',3,N)); G2.remove_nodes_from(list(nx.isolates(G2))); r2=nx.degree_assortativity_coefficient(G2)
        out[l].append(r1); dd[l].append(r2-r1)
for l in ('fr','bam'): print(l,'r full 95% CI',np.round(np.nanpercentile(out[l],[2.5,50,97.5]),3),'| change with split-3',np.round(np.nanpercentile(dd[l],[2.5,50,97.5]),3))
