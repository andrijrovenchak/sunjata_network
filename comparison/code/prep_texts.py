"""Step 1. Cut the body of each Project Gutenberg text and split it into sentences.

Reads the files in ../texts (exact Gutenberg versions are supplied; the line numbers below refer to them)
and writes ../work/sentences.json (Beowulf, Candide, Forsyte, Gallic War) and ../work/sentences_new.json
(Laxdaela saga, Pride and Prejudice, Sabatier, Gulliver). Two slightly different sentence splitters were
used for the two batches (the second has a longer abbreviation list); both are kept as they were run.
"""
import re, json
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
TX, WORK = ROOT / 'texts', ROOT / 'work'
WORK.mkdir(exist_ok=True)
def read(f): return open(TX / f, encoding='utf-8').read().split('\n')

# ---------------------------------------------------------------- batch 1
def clean(lines):
    t = '\n'.join(lines)
    t = re.sub(r'\{\d+[a-z]\}', '', t)                  # Beowulf footnote markers
    t = re.sub(r'\[\d+\]', '', t)
    t = re.sub(r'\[Illustration[^\]]*\]', '', t)
    return t.replace('’', "'").replace('“', '"').replace('”', '"').replace('‘', "'")
ABBR1 = r'(?:Mr|Mrs|Messrs|Dr|St|Mme|Mlle|M|MM|Sr|Jr|vs|cf|viz|Ch|Chap|Lieut|Col|Capt|Gen|Cn|Q|T|L|P|C|A|D|Sp)'
def sentences1(t):
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\b(' + ABBR1 + r')\.', lambda m: m.group(1) + '<DOT>', t)
    t = re.sub(r'(\d)\.(\d)', r'\1<DOT>\2', t)
    parts = re.split(r'(?<=[.!?])["\']?\s+(?=["\'(]?[A-ZÀ-ÖØ-Þ])', t)
    return [p.replace('<DOT>', '.').strip() for p in parts if len(p.split()) >= 2]

g = read('pg10657_caesar_gallic_war.txt')
T1 = {
    'gallic_I-IV':  g[693:3725],                                   # Books I-IV
    'gallic_I-VII': g[693:7397],                                   # Books I-VII
    'forsyte_partI': read('pg2559_galsworthy_man_of_property.txt')[285:4797],
    'candide':      read('pg4650_voltaire_candide_fr.txt')[229:3714],
    'beowulf':      read('pg981_beowulf_gummere.txt')[47:3475],
}
S1 = {k: sentences1(clean(v)) for k, v in T1.items()}
json.dump(S1, open(WORK / 'sentences.json', 'w'), ensure_ascii=False)

# ---------------------------------------------------------------- batch 2
ABBR2 = (r'(?:Mr|Mrs|Messrs|Dr|St|Mme|Mlle|M|Sr|Jr|vs|cf|viz|Ch|Chap|Lieut|Col|Capt|Gen|Cn|Q|T|L|P|C|A|D|Sp|Ib|No|Nos|'
         r'Vol|vol|op|loc|cit|Cel|Soc|Bon|Conform|ff|ch|cap|pp|p|i|ii|iii|iv|v|vi|viii|ix|x)')
def sentences2(t):
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\b(' + ABBR2 + r')\.', lambda m: m.group(1) + '<DOT>', t)
    t = re.sub(r'(\d)\.(\d)', r'\1<DOT>\2', t)
    parts = re.split(r'(?<=[.!?])["\']?\s+(?=["\'(]?[A-ZÀ-ÖØ-Þ])', t)
    return [p.replace('<DOT>', '.').strip() for p in parts if len(p.split()) >= 2]
def norm(t):
    t = t.replace('’', "'").replace('“', '"').replace('”', '"').replace('‘', "'")
    t = re.sub(r'\[Illustration[^\]]*\]', '', t); t = re.sub(r'\[Sidenote:[^\]]*\]', '', t, flags=re.S)
    t = re.sub(r'\[\d+\]', '', t); t = re.sub(r'\[Footnote[^\]]*\]', '', t)
    return t
def strip_notes(lines):
    """drop footnote blocks '  [n] ...' with indented continuation lines"""
    out, skip = [], False
    for l in lines:
        if re.match(r'\s{0,3}\[\d+\]\s', l): skip = True; continue
        if skip:
            if l.startswith('       ') and l.strip(): continue
            if not l.strip(): continue
            skip = False
        out.append(l)
    return out
def rom(x):
    v = {'I': 1, 'V': 5, 'X': 10, 'L': 50}; t = 0
    for a, b in zip(x, x[1:] + ' '): t += -v[a] if b != ' ' and v[a] < v[b] else v[a]
    return t

T2 = {}
lx = read('pg17803_laxdaela_saga.txt')
i0 = next(i for i, l in enumerate(lx) if l.strip() == 'CHAP. I')
i1 = next(i for i, l in enumerate(lx) if "Here is the end of the" in l)
T2['laxdaela'] = [re.sub(r'^CHAP\. ([IVXL]+)\s*$', lambda m: '@@CH%d@@' % rom(m.group(1)), l) for l in lx[i0:i1 + 2]]
au = read('pg1342_austen_pride_and_prejudice.txt')
a0 = next(i for i, l in enumerate(au) if 'START OF THE PROJECT' in l); a1 = next(i for i, l in enumerate(au) if 'END OF THE PROJECT' in l)
au = au[a0 + 1:a1]; st = next(i for i, l in enumerate(au) if 'It is a truth universally acknowledged' in l)
ch = [i for i, l in enumerate(au) if re.match(r'^\s*CHAPTER [IVXL]+\.?\s*$', l)]
en = max(i for i, l in enumerate(au) if 'CHISWICK PRESS' in l); en = max(i for i in range(en) if 'Illustration' in au[i])
T2['austen_full'] = au[st:en]
T2['austen_vol1'] = au[st:ch[22]]                 # chapters 1-22
gu = read('pg829_swift_gullivers_travels.txt'); T2['gulliver_full'] = gu[252:9546]   # only for the check that left Gulliver out
sb = read('pg18787_sabatier_st_francis.txt')
s0 = next(i for i, l in enumerate(sb) if l.strip() == 'CHAPTER I' and i > 1000)
s1 = next(i for i, l in enumerate(sb) if l.strip() == 'CRITICAL STUDY OF THE SOURCES')
T2['sabatier'] = strip_notes(sb[s0:s1])           # chapters I-XX, life proper

S2 = {}
for k, lines in T2.items():
    s = sentences2(norm('\n'.join(lines)))
    if k == 'laxdaela':
        CH = {}
        for i, x in enumerate(s):
            for m in re.finditer(r'@@CH(\d+)@@', x): CH[int(m.group(1))] = i
            s[i] = re.sub(r'@@CH\d+@@\s*', '', x)
        S2['laxdaela_chapters'] = CH
    S2[k] = s
json.dump(S2, open(WORK / 'sentences_new.json', 'w'), ensure_ascii=False)
if __name__ == '__main__':
    for d in (S1, S2):
        for k, s in d.items():
            if isinstance(s, list): print(f'{k:14s} sentences {len(s):6d} words {sum(len(x.split()) for x in s):7d}')
