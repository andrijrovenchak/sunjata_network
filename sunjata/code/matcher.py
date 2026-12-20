"""Alias matching of the entity dictionary against the parallel text."""
import re, json, unicodedata
from collections import defaultdict

# descriptive epithets (coreference) rather than names: reported with match_kind = "epithet"
_EPITHET_SRC = {
    'Soundjata': ['fils de Sogolon', 'fils du Buffle', 'fils du Lion', "l'Enfant de Sogolon", 'enfant-lion',
                  'lion du Manding', "Na'Kamma", 'Sogolon denkɛ', 'Sogolon den', 'Sigimuso Denkɛ', 'Waraba Den',
                  'Manden Jarakɛba', 'Manden Waraba', 'Nakanma'],
    'Soumaoro': ['roi-sorcier'],
    'Fakoli': ["l'époux de Keleya", 'Keleya cɛ'],
    'Sogolon': ['la femme-buffle', 'Sigimuso'],
    'Farakourou': ['le maître des forges'],
    'Sia': ['la belle Sia'],
    'Bida': ['le grand serpent de Wagadou'],
    'Djolofin Mansa': ['roi du Sénégal'],
}

# aliases that are also common words when lowercase: match only if the first letter is capitalized in the text
CASE_SENSITIVE = {('bam', 'bala'), ('bam', 'keleya')}

CMAP = {'ɛ': 'e', 'ɔ': 'o', 'ɲ': 'n', 'ŋ': 'n', 'Ɛ': 'e', 'Ɔ': 'o', 'Ɲ': 'n', 'Ŋ': 'n'}


def nfc(s):
    return unicodedata.normalize('NFC', s)


def fold_char(c):
    if c in CMAP:
        return CMAP[c]
    if c in '-‑–—':
        return ' '
    if c in '’‘`´':
        return "'"
    d = unicodedata.normalize('NFD', c)
    return d[0].lower()


def fold(s):
    return ''.join(fold_char(c) for c in nfc(s))


def norm_alias(a):
    return re.sub(r'\s+', ' ', fold(a)).strip()


EPITHETS = {(k, norm_alias(a)) for k, lst in _EPITHET_SRC.items() for a in lst}


def build_alias_table(entities):
    """returns {lang: {alias_folded: {entity_key: kind}}} ; kind = 'name' | 'synonym'"""
    tab = {'fra': defaultdict(dict), 'bam': defaultdict(dict)}
    for key, e in entities.items():
        fr_forms = [(key, 'name')] + [(s, 'synonym') for s in e['French synonyms']]
        bm_forms = [(e['Bamana Name'], 'name')] + [(s, 'synonym') for s in e['Bamana synonyms']]
        for a, kind in fr_forms:
            na = norm_alias(a)
            if na:
                prev = tab['fra'][na].get(key)
                tab['fra'][na][key] = 'name' if (kind == 'name' or prev == 'name') else 'synonym'
        for a, kind in bm_forms:
            na = norm_alias(a)
            if na:
                prev = tab['bam'][na].get(key)
                tab['bam'][na][key] = 'name' if (kind == 'name' or prev == 'name') else 'synonym'
    return tab


def compile_lang(alias_map, entities, lang):
    plural = {'fra': '(?:s|x)?', 'bam': '(?:w)?'}[lang]
    alts = []
    for alias, owners in alias_map.items():
        is_role = any(entities[k]['type'] == 'role' for k in owners)
        words = [re.escape(w) for w in alias.split(' ')]
        body = r'\s+'.join(words)
        if is_role or lang == 'bam':
            body += plural
        alts.append((len(alias), body))
    alts.sort(key=lambda x: -x[0])
    pat = r"(?<!\w)(?:" + '|'.join(b for _, b in alts) + r")(?!\w)"
    return re.compile(pat)


def lookup(alias_map, folded_match, lang):
    g = re.sub(r'\s+', ' ', folded_match)
    if g in alias_map:
        return g
    suf = {'fra': ('s', 'x'), 'bam': ('w',)}[lang]
    for s in suf:
        if g.endswith(s) and g[:-1] in alias_map:
            return g[:-1]
    return None


def find_mentions(df, entities):
    tab = build_alias_table(entities)
    rx = {l: compile_lang(tab[l], entities, l) for l in tab}
    rows = []
    for _, r in df.iterrows():
        for lang in ('fra', 'bam'):
            text = nfc(r[lang]) if isinstance(r[lang], str) else ''
            if not text:
                continue
            f = fold(text)
            assert len(f) == len(text)
            for m in rx[lang].finditer(f):
                al = lookup(tab[lang], m.group(0), lang)
                if al is None:
                    continue
                if (lang, al) in CASE_SENSITIVE and not text[m.start()].isupper():
                    continue
                owners = dict(tab[lang][al])
                cands = sorted(owners)
                for k in cands:
                    if (k, al) in EPITHETS:
                        owners[k] = 'epithet'
                    rows.append({
                        'sheet_row': int(r['sheet_row']), 'lang': lang, 'entity': k,
                        'type': entities[k]['type'],
                        'matched_text': text[m.start():m.end()],
                        'char_start': m.start(), 'char_end': m.end(),
                        'match_kind': owners[k],
                        'ambiguous': len(cands) > 1,
                        'candidates': ';'.join(cands) if len(cands) > 1 else '',
                    })
    return rows, tab
