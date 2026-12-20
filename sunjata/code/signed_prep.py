import pandas as pd, re, json, itertools
OUT='/mnt/user-data/outputs'
m=pd.read_csv(f'{OUT}/sunjata_mentions.csv',keep_default_na=False)
c=m[(m.type=='character')&(m.ambiguous!='yes')]
R={r:sorted(set(g)) for r,g in c.groupby('sheet_row').entity}
R={r:e for r,e in R.items() if len(e)>=2}
df=pd.read_csv('full_text.csv').fillna(''); fr=dict(zip(df.sheet_row,df.fra))
HOST=r"\b(guerr|combat|bataill|tu[ée]|tuer|tua|meurtr|assassin|massacr|vaincu|vaincre|vainqueur|défait|défaite|détruir|détruit|ennem|haine|haï|maudi|malédiction|trahi|trahison|perfide|jaloux|jalousie|fuir|fuit|fuite|exil|chass[ée]|chasser|lance|flèche|armée|attaqu|assaill|invasion|conquér|conquête|soumet|soumis|esclav|captif|prisonn|rival|menac|défi|affront|humili|insult|mépris|méchan|sorcier|blessé|sang|mort|mourir|périr|poignard|épée|sabre|arc)"
FRIEND=r"\b(frère|soeur|sœur|fils|fille|mère|père|épous|mari|femme|allié|alliance|ami|amitié|aid|secour|protég|fidèl|servi|serviteur|griot|conseill|salu|accueill|offre|cadeau|bénir|béni|bénédiction|embrass|serment|jur|paix|respect|loyal|dévou|compagnon|neveu|oncle|petit-fils|descend|ancêtre|aïeul|roi de|règne|succède|héritier)"
rows=[]
for r,e in sorted(R.items()):
    t=fr[r]; h=len(re.findall(HOST,t.lower())); f=len(re.findall(FRIEND,t.lower()))
    rows.append(dict(row=r,ents=e,n=len(e),h=h,f=f,fr=t))
pd.to_pickle(rows,'signed_rows.pkl')
print(len(rows), 'rows;', sum(len(list(itertools.combinations(x['ents'],2))) for x in rows),'row-pairs')
import statistics; print(statistics.mean(len(x['fr']) for x in rows), max(len(x['fr']) for x in rows))
