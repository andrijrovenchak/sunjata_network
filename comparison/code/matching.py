"""Dictionary matching of character names in a list of sentences, and conversion to units (sentences, 15-word windows)."""
import re, bisect, json
from pathlib import Path
from name_lists import D, D2
WORK = Path(__file__).resolve().parent.parent / 'work'

def build_text(sents):
    starts, pos = [], 0
    for s in sents: starts.append(pos); pos += len(s) + 1
    return ' '.join(sents), starts

# ---- batch 1 (Beowulf, Candide, Forsyte, Gallic War); aliases may carry a ('before'/'after', marker, text) rule
def compile_aliases(ent):
    items = []
    for name, al in ent.items():
        for a in al:
            rule = None
            if isinstance(a, tuple): rule, marker, a = a
            items.append((a, name, (rule, marker) if rule else None))
    items.sort(key=lambda x: -len(x[0]))           # longest alias first
    return items
def mentions(sents, ent, marker_pos=None):
    text, starts = build_text(sents); items = compile_aliases(ent)
    taken = [False] * len(text); out = []
    for a, name, rule in items:
        pat = re.compile(r'(?<![\wÀ-ÿ])' + re.escape(a) + r'(?![\wÀ-ÿ])')
        for m in pat.finditer(text):
            s, e = m.start(), m.end()
            if any(taken[s:e]): continue
            if rule:
                kind, marker = rule; mp = marker_pos[marker]
                if kind == 'before' and s >= mp: continue
                if kind == 'after' and s < mp: continue
            for i in range(s, e): taken[i] = True
            out.append((s, e, name, a))
    out.sort()
    return text, starts, out
def to_units(text, starts, ments, words=None):
    """dict unit -> set(entity) for sentence units and for fixed windows of `words` words"""
    sent, win = {}, {}
    wstarts = [m.start() for m in re.finditer(r'\S+', text)]
    for s, e, name, a in ments:
        si = bisect.bisect_right(starts, s) - 1; sent.setdefault(si, set()).add(name)
        if words:
            wi = bisect.bisect_right(wstarts, s) - 1; win.setdefault(wi // words, set()).add(name)
    return sent, win, len(starts), len(wstarts)
def get_units(key, d, words=15, drop=()):
    sents = json.load(open(WORK / 'sentences.json'))[key]
    ent = {k: v for k, v in D[d].items() if k not in drop}
    text, starts = build_text(sents); mp = {}
    if d == 'candide':                               # the baron: father before chapter V, son after
        i = [k for k, s in enumerate(sents) if 'CHAPITRE V.' in s[:40]]; mp['CHAPITRE V'] = starts[i[0]]
    text, starts, m = mentions(sents, ent, mp)
    sent, win, ns, nw = to_units(text, starts, m, words)
    return sent, win, ns, (nw + words - 1) // words

# ---- batch 2 (Laxdaela, Pride and Prejudice, Sabatier, Gulliver); aliases may carry ('rng', chapter_from, chapter_to, text)
def mentions2(sents, ent, chap_pos=None, pronoun=None, drop=()):
    text, starts = build_text(sents); items = []
    for name, al in ent.items():
        if name in drop: continue
        for a in al:
            rng = None
            if isinstance(a, tuple):
                _, c0, c1, a = a; rng = (chap_pos[c0], chap_pos[c1] if c1 in chap_pos else len(text) + 1)
            items.append((a, name, rng))
    items.sort(key=lambda x: -len(x[0])); taken = [False] * len(text); out = []
    for a, name, rng in items:
        pat = re.compile(r'(?<![\w])' + re.escape(a) + r'(?![\w])')
        for m in pat.finditer(text):
            s, e = m.start(), m.end()
            if any(taken[s:e]): continue
            if rng and not (rng[0] <= s < rng[1]): continue
            for i in range(s, e): taken[i] = True
            out.append((s, e, name, a))
    if pronoun:                                       # first-person narrator pronouns count as the node (Gulliver check only)
        for m in re.finditer(r"(?<![\w])(I|me|my|myself|Mine|mine)(?![\w'])", text):
            if not any(taken[m.start():m.end()]): out.append((m.start(), m.end(), pronoun, m.group(0)))
    out.sort(); return text, starts, out
def get_units2(key, d, words=15, chapters=False, pronoun=None, drop=()):
    SN = json.load(open(WORK / 'sentences_new.json'))
    sents = SN[key]; cp = None
    if chapters:
        _, starts = build_text(SN[key]); cp = {int(k): starts[v] for k, v in SN['laxdaela_chapters'].items()}
    text, starts, m = mentions2(sents, D2[d], cp, pronoun, drop)
    sent, win, ns, nw = to_units(text, starts, m, words)
    return sent, win, ns, (nw + words - 1) // words, m
