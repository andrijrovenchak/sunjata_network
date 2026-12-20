"""Restructure sunjata_entities.json: one key per term, add type / roles / notes."""
import json, sys

SRC = '/mnt/user-data/outputs/sunjata_entities.json'
OUT = sys.argv[1] if len(sys.argv) > 1 else '/tmp/claude-0/s/368703139284/scratchpad/entities_v2.json'

old = json.load(open(SRC, encoding='utf-8'))


def E(bam, fr=None, bs=None, typ='character', roles=None, notes=None):
    d = {
        'Bamana Name': bam,
        'French synonyms': list(fr or []),
        'Bamana synonyms': list(bs or []),
        'type': typ,
        'roles': list(roles or []),
    }
    if notes:
        d['notes'] = notes
    return d


new = {}

# ---- 1. carry over entries unchanged (they get type=character, roles filled later) ----
combined_or_renamed = {
    'Reine / Reine-mère', 'Sorcier / Sorcière', 'Esclave / Captif', 'Cavalier(s)',
    'Prince / Princesse', 'Djinn / Génie', 'Farin (gouverneur militaire)',
    'Keleya (épouse de Fakoli)',
}
role_keys = {'Roi', 'Griot', 'Chasseur', 'Devin', 'Forgeron', 'Marabout', 'Ancêtre'}
editorial_prefix = ('Ibn Khaldoun', 'Askia Mohamed', 'Delafosse', 'Fodéba Keïta')

for k, v in old.items():
    if k in combined_or_renamed:
        continue
    if k.startswith(editorial_prefix):
        continue
    typ = 'role' if k in role_keys else 'character'
    new[k] = E(v['Bamana Name'], v['French synonyms'], v['Bamana synonyms'], typ)

# ---- 2. clean-ups of individual entries ----
def upd(key, **kw):
    e = new[key]
    for a, b in kw.items():
        e[a] = b

# bare "Maghan" was listed under Soundjata AND is part of Naré Maghan -> keep the ambiguity explicit:
# Soundjata gets only the unambiguous full forms; bare "Maghan"/"Magan" stays on Naré Maghan as well
# as on Soundjata so the mentions table flags every bare occurrence for manual resolution.
upd('Soundjata',
    **{'French synonyms': ['Djata', 'Sogolon Djata', 'Mari Djata', 'Maghan Soundjata', 'Sondjata', 'Manding-Diara',
                           'lion du Manding', 'Nare Maghan Djata', 'Sogo Sogo Simbon Salaba', "Na'Kamma",
                           'Maghan'],
       'Bamana synonyms': ['Jata', 'Sogolon Jata', 'Mari Jata', 'Magan Sunjata', 'Sonjata', 'Manden Jarakɛba',
                           'Manden Waraba', 'Nare Magan Jata', 'Sogosogo Sinbon Salaba', 'Nakanma', 'Magan']})
upd('Naré Maghan',
    **{'French synonyms': ['Maghan Kon Fatta', 'Naré Maghan Kon Fatta', 'Frako Maghan Keigu', 'Maghan le beau',
                           'Maghan'],
       'Bamana synonyms': ['Magan Kɔnfata', 'Nare Magan Kɔnfata', 'Farakɔ Magan Cɛɲi', 'Magan']})
new['Naré Maghan']['notes'] = ('Bare "Maghan"/"Magan" is also used for Soundjata (e.g. "Maghan Soundjata"); '
                               'bare occurrences are flagged ambiguous in the mentions table.')

upd('Sogolon', **{'French synonyms': ['Sogolon Kèdjou', 'Sogolon Kedjou', 'la femme-buffle', 'Sogolon Kondouto'],
                  'Bamana synonyms': ['Sogolon Keju', 'Sigimuso', 'Sogolon Kudutɔ']})
new['Sogolon']['notes'] = 'Kondouto / Kudutɔ = "la bossue" (hunchback).'

upd('Sassouma Bérété',
    **{'French synonyms': ['Sassouma'], 'Bamana synonyms': ['Sasuma']})
new['Sassouma Bérété']['notes'] = ('The alias "la reine-mère" was removed: it is matched as the role "Reine-mère". '
                                   'In the text (rows ~547-572) it refers to Sassouma.')

upd('Dankaran Touman', **{'French synonyms': ['Dankaran'], 'Bamana synonyms': ['Dankaran', 'Dakaran']})
upd('Kolonkan', **{'French synonyms': ['Sogolon-Kolonkan', 'Koloukan'],
                   'Bamana synonyms': ['Sogolon Kolonkan']})
new['Kolonkan']['notes'] = 'French "Koloukan" (row 537, Sogolon\'s first daughter) is probably the same person: verify.'
upd('Manding Bory', **{'Bamana synonyms': ['Bukari', 'Manden Bukari', 'Mande Bori']})
upd('Balla Fasséké', **{'French synonyms': ['Balla Fasséké Kouyaté', 'Fasséké'],
                        'Bamana synonyms': ['Bala Faseke Kuyate', 'Faseke']})
upd('Lahilatoul Kalabi', **{'French synonyms': ['Lahibatoul Kalabi'],
                            'Bamana synonyms': ['Lahibatuli Kalabi']})
new['Lahilatoul Kalabi']['notes'] = ('Genealogy (rows 65-74): Lawalo > Latal Kalabi > Damai Kalabi > Lahilatoul Kalabi > '
                                     'Kalabi Bomba (elder) and Kalabi Daman (younger) > ... Mamadi Kani. '
                                     'These are distinct individuals, not spelling variants.')
upd('Kalabi Daman', **{'Bamana Name': 'Kalabi Doman'})

# Dynastic titles: descriptions go to notes, not into the alias lists
new['Dalikïmbon'] = E('Dalikinbon', [], ['Dalikinbo'], 'character',
                      notes='Dynastic title of the first king of the Kamara; text also calls Kamandjan "père des Kamara Dalikïmbon": possible identity with Kamandjan, verify.')
new['Sinikïmbon'] = E('Sinikinbon', [], [], 'character',
                      notes='Dynastic title of the second Kamara king (king of the Kamara smiths).')
new['Djolofin Mansa'] = E('Jɔlɔfin Mansa', ['roi du Sénégal'], [], 'character',
                          notes='King of Senegal defeated by Djata.')

# Mythical being, keep as character
new['Bida'] = E('Bida', ['le grand serpent de Wagadou', 'serpent-Bida', 'serpent Bida'], ['Bida sa belebele'], 'character',
                notes='Mythical serpent of the Wagadou forest.')

new['Keleya'] = E('Keleya', [], [], 'character',
                  notes='Fakoli\'s wife (row ~1202). The same string is also a place name (Keyla/Keyila), so mentions are ambiguous with the village.')

# ---- 3. split combined role keys, one key per French term ----
R = {}
R['Roi'] = E('Masakɛ', ['souverain'], ['Mansa', 'Fama'], 'role')
R['Reine'] = E('Masamuso', [], ['Masamusoba'], 'role')
R['Reine-mère'] = E('Masakɛ Bamuso', ['reine mère'], [], 'role',
                    notes='In rows ~547-572 this denotes Sassouma. Bare Bamana "bamuso" just means "mother".')
R['Griot'] = E('Jeli', ['maître de la parole', 'Djeli'], ['jelikɛ', 'kumadonso', 'Belen-Tigui'], 'role')
R['Chasseur'] = E('Donsokɛ', ['Maître Sïmbon'], ['Donso', 'Sinbonkaramɔgɔba'], 'role')
R['Devin'] = E('Filɛlikɛla', [], [], 'role')
R['Forgeron'] = E('Numukɛ', ['forgeron-devin'], ['numu', 'numukɛ filɛlikɛla'], 'role')
R['Sorcier'] = E('Subaga', [], ['domakɛ'], 'role')
R['Sorcière'] = E('Subagamuso', [], ['ɲɛganmuso'], 'role',
                  notes='"les neuf sorcières du Manding" = ɲɛganmuso / subagamuso.')
R['Marabout'] = E('Mɔrikɛ', [], ['mori'], 'role')
R['Sofa'] = E('Sofa', ['soldat', 'guerrier'], ['sɔrɔdasi', 'kɛlɛdɛn'], 'role',
              notes='"sofa" = warrior of the army (kept as loanword in the French text).')
R['Cavalier'] = E('Sotigi', [], [], 'role')
R['Esclave'] = E('Jɔn', [], [], 'role', notes='Same Bamana word (jɔn) as Captif: ambiguous by design.')
R['Captif'] = E('Jɔn', [], [], 'role', notes='Same Bamana word (jɔn) as Esclave: ambiguous by design.')
R['Ancêtre'] = E('Bɛnbakɛ', [], ['bɛnba'], 'role')
R['Djinn'] = E('Jinɛ', [], [], 'role', notes='Category of supernatural beings.')
R['Génie'] = E('Sigifɛn', [], [], 'role', notes='Tentative: Bamana sigifɛn(w) co-occurs with French "génie(s)" (bush spirits).')
R['Prince'] = E('Masaden', [], [], 'role')
R['Princesse'] = E('Masamusonin', [], ['masadenmusonin'], 'role')
R['Farin'] = E('Farin', ['Ké-Farin'], ['Kefarin'], 'role',
               notes='Military-governor title. The French text only glosses it (rows 1773-1774); Bamana "farin" also occurs in other expressions.')
# drop the pre-existing role entries and replace them with the cleaned/split ones
for k in list(new):
    if new[k]['type'] == 'role':
        del new[k]
new.update(R)

# ---- 4. editorial references (not part of the story world) ----
new['Ibn Khaldoun'] = E('Ibini Kalidumu', [], [], 'editorial', notes='Cited in a footnote by the editor.')
new['Askia Mohamed'] = E('Asikiya Mohamɛdi', [], [], 'editorial', notes='Cited in a footnote by the editor.')
new['Delafosse'] = E('Delafɔsi', ['Maurice Delafosse'], [], 'editorial', notes='Cited in a footnote by the editor.')
new['Fodéba Keïta'] = E('Fodeba Keyita', [], [], 'editorial', notes='Cited in a footnote by the editor (recording).')

# ---- 5. additions from the full sweep of uncovered capitalized names ----
def extend(key, fr=(), bs=(), note=None):
    e = new[key]
    for s in fr:
        if s not in e['French synonyms'] and s != key:
            e['French synonyms'].append(s)
    for s in bs:
        if s not in e['Bamana synonyms'] and s != e['Bamana Name']:
            e['Bamana synonyms'].append(s)
    if note:
        e['notes'] = (e['notes'] + ' ' + note) if e.get('notes') else note


# Kondolon and Sané are two distinct supernatural figures, not one entity
del new['Kondolon Ni Sané']
new['Kondolon'] = E('Kɔndɔrɔn', [], ['Kɔndɔrɔ'], 'character',
                    notes='Divinity of the hunt (row 101); invoked together with Sané in the hunters\' oath.')
new['Sané'] = E('Sane', [], [], 'character',
                notes='Inseparable companion of Kondolon (row 102).')

new['Sosso-Balla'] = E('Soso Bala', ['Sosso Balla'], [], 'character',
                       notes='Son of Soumaoro (row 1457). Bare "Balla"/"Bala" is also used for Balla Fasséké and is flagged ambiguous.')
new['Faony Kondé'] = E('Fawoni Kɔnde', ['Faony Diarra', 'Faony'], ['Fawoni Jara', 'Fawoni'], 'character',
                       notes='King of Do and Kri (rows 1641, 1644). Possibly the same ruler as Gnèmo Diarra: verify.')
new['Oumalé Kondé'] = E('Umale Kɔnde', ['Mansa Oumalé Kondé'], ['Masa Umale Kɔnde'], 'character',
                        notes='Named in a praise poem on Do (rows 381-382). Relation to Faony Kondé / Gnèmo Diarra unclear.')
new["Niagalin M'Bali Faly"] = E('Ɲagalin Unbali Fali', [], [], 'character',
                                 notes='Hunter of Sibi, founder of Kà-ba (row 2193).')
new['Sounoumba Traoré'] = E('Sununba Tarawore', ['Sounoumba'], ['Sununba'], 'character',
                            notes='Fisherman, co-founder of Kà-ba (row 2193).')
new['Kita Mansa'] = E('Kitamasa', [], ['Kita Masa'], 'character', notes='King of Kita (row 2116).')
new['Mansa Kourou'] = E('Mansa Kuru', [], ['Masa Kuru'], 'character', notes='King who received Djata (row 2142).')
new['Mansa Traoré'] = E('Mansa Tarawore', [], ['Masa Tarawore'], 'character', notes='King of the Traoré tribe (row 1646).')
new['Kankou Moussa'] = E('Kankun Musa', ['Mansa Moussa', 'Hidji Mansa Moussa', 'Kanku Moussa'],
                         ['Kankan Musa', 'Kanku Musa', 'Masa Musa', 'Hiji Masa Musa'], 'character',
                         notes='Historical emperor (14th c.), mentioned in the editor\'s notes and closing praise. Distinct from "Fadima Moussa".')
new['Dieu'] = E('Ala', ['Allah', 'Tout-Puissant', 'Dieu Tout-Puissant', 'Allah Tout-Puissant'],
                ['Ala Taala', 'Masa Taala', 'Masaba Ala', 'Mari Taala'], 'character',
                notes='Deity. Includes liturgical uses ("Dieu soit loué"); filter by hand if only narrative agents are wanted.')
new['Mahomet'] = E('Alakira Mohamadu', ['le Prophète', 'Prophète', 'Mohammadou', "Prophète d'Allah"],
                   ['Alakira', 'Mohamadu'], 'character', notes='The Prophet Muhammad.')
new['Chef de guerre'] = E('Kɛlɛkuntigi', ['Kèlè-Tigui', 'chefs de guerre'], [], 'role')

extend('Soundjata',
       fr=['Maghan Sondjata', 'Nard Maghan Djata', 'Soun-Djata', 'fils de Sogolon', 'fils du Buffle', 'fils du Lion',
           "l'Enfant de Sogolon", 'enfant-lion'],
       bs=['Sogolon denkɛ', 'Sogolon den', 'Sigimuso Denkɛ', 'Waraba Den'],
       note='Epithets "fils de Sogolon", "fils du Buffle/du Lion" were added as aliases (coreference).')
extend('Soumaoro', fr=['Sosso-Soumaoro', 'roi-sorcier'], bs=['Soso Sumaworo'])
extend('Kamandjan', fr=['Kamandjan Kamara', 'Sidi Kamandjan'], bs=['Kamajan', 'Kamanjan Kamara', 'Sibi Kamanjan'])
extend('Fakoli', fr=['Fakoli Dà-Ba', 'Fakoli à la grande bouche', "l'époux de Keleya"], bs=['Fakoli Daba', 'Keleya cɛ'],
       note='"l\'époux de Keleya" / "Keleya cɛ" = Fakoli (row 1996).')
extend('Moussa Tounkara', fr=['Mansa Tounkara', 'Mema Moussa Tounkara', 'Tounkara'], bs=['Masa Tunkara', 'Tunkara'],
       note='Bare "Tounkara" is also a clan name.')
extend('Soumaba Cissé', fr=['Soumala', 'Soumaba'], bs=['Sumaba'])
extend('Siara Kouman Konaté', fr=['Siara Kouman'], bs=['Siyara Kuman'])
extend('Bamari Tagnogokelin', fr=['Bamari Tagnogo Kélin', 'Bamarin Tagnokelin', 'Bamarin', 'Tagnokelin'],
       bs=['Bamari', 'Taɲɔgɔnkelen'])
extend('Naré Maghan', fr=['Frako Maghan Keign', 'Beau Maghan'], bs=['Farakɔrɔ Magan Keɲi'])
extend('Manding Bory', fr=['Manding Boukari', 'Manding Gory', 'Manding Bakary'], bs=['Mande Bakari'])
extend('Soumosso Konkomba', fr=['Soumousso Konkomba'])
extend('Nounfaïri', fr=['Noun Faïri'])
extend('Djeli Mamadou Kouyaté', fr=['Djeli Mamoudou Kouyaté', 'Mamoudou Kouyaté', 'Mamadou Kouyaté'],
       bs=['Jeli Mamadi Kuyate', 'Mamadi Kuyate', 'Jeli Mamadi', 'Mamadu Kuyate'])
extend('Djeli Kedian Kouyaté', fr=['Djeli Kedian'])
extend('Alexandre le Grand',
       fr=['Alexandre', 'Djoul Kara Naïni', 'Djoulou Kara Naïni', 'Djoulou Karo Naïni', 'Doul Kar Naïn', 'Kara Naïn'],
       bs=['Julu Kara Neni', 'Julu Kara Nani', 'Dul Kara Nɛn', 'Alɛkisandiri', 'Alɛkizandiri'],
       note='Djoulou Kara Naïni = Dhul-Qarnayn, the name Muslims give Alexander (editor\'s note, row 786).')
extend('Fodéba Keïta', fr=['Kéita Fodeba'])
extend('Dankaran Touman', bs=['Dankaran Tuma'])
extend('Sinikïmbon', fr=['Sininkïmbon'])
extend('Balla Fasséké', fr=['Balla'], bs=['Bala Fasakɛ', 'Bala'],
       note='Bare "Balla"/"Bala" is also used for Sosso-Balla (ambiguous). Bamana bare "Bala" is matched only when capitalized (lowercase bala = balafon).')
extend('Nana Triban', fr=['Triban'], bs=['Tiriban'])
extend('Bilali Bounama', fr=['Bilali'], bs=['Bilali'])
# bare "Balla"/"Bala" also on Sosso-Balla so every bare occurrence is flagged ambiguous
extend('Sosso-Balla', fr=['Balla'], bs=['Bala'])

# ---- 6. roles per character: only where the text states them (checked in context) ----
ROLES = {
    'Soundjata': ['Roi'],
    'Soumaoro': ['Roi', 'Forgeron', 'Sorcier'],          # "le roi-sorcier", lineage of smiths, "grand sorcier"
    'Balla Fasséké': ['Griot'],
    'Naré Maghan': ['Roi'],
    'Sassouma Bérété': ['Reine-mère'],
    'Dankaran Touman': ['Roi'],
    'Fakoli': ['Roi', 'Forgeron', 'Chef de guerre'],     # "roi de la tribu des forgerons Koroma"; war chief of Soundjata
    'Fran Kamara': ['Roi'],
    'Kamandjan': ['Roi'],
    'Soumaba Cissé': ['Roi'],
    'Moussa Tounkara': ['Roi'],
    'Gnankouman Doua': ['Griot'],
    'Gnèmo Diarra': ['Roi'],
    'Mansa Konkon': ['Roi', 'Sorcier'],
    'Nounfaïri': ['Forgeron', 'Devin'],
    'Farakourou': ['Forgeron', 'Devin'],
    'Mamadi Kani': ['Roi', 'Chasseur'],                  # "roi chasseur"
    'Lahilatoul Kalabi': ['Roi'],
    'Bilali Bounama': ['Ancêtre'],
    'Siara Kouman Konaté': ['Ancêtre'],
    'Oulamba': ['Chasseur'], 'Oulani': ['Chasseur'], "Niagalin M'Bali Faly": ['Chasseur'],
    'Kountoun Manian': ['Griot'],
    'Singbin Mara Cissé': ['Marabout'], 'Siriman Touré': ['Marabout'],
    'Djeli Mamadou Kouyaté': ['Griot'], 'Djeli Kedian Kouyaté': ['Griot'],
    'Kolonkan': ['Princesse'], 'Djamarou': ['Princesse'], 'Nana Triban': ['Princesse'],
    'Soumosso Konkomba': ['Sorcière'],                   # one of the nine witches of the Manding
    'Massiran': ['Roi'], 'Bamari Tagnogokelin': ['Roi'], 'Dalikïmbon': ['Roi'], 'Sinikïmbon': ['Roi', 'Forgeron'],
    'Kankou Moussa': ['Roi'], 'Kita Mansa': ['Roi'], 'Mansa Kourou': ['Roi'], 'Mansa Traoré': ['Roi'],
    'Faony Kondé': ['Roi'], 'Oumalé Kondé': ['Roi'], 'Djolofin Mansa': ['Roi'], 'Mansa Samanka': ['Roi'],
    'Fadima Moussa': ['Roi'],
}
for k, rl in ROLES.items():
    assert k in new, k
    for r in rl:
        assert new[k if False else r]['type'] == 'role', r
    new[k]['roles'] = rl

extend('Magnouma', note='Woman at Naré Maghan\'s court (row 1254); not a marabout.')
extend('Noumounkeba', note='Tribal chief who led the defense of Sosso (rows 2027-2066); the Bamana form numukɛba also means "great smith".')
extend('Namandjé', note='Third wife of Naré Maghan, mother of Manding Bory.')
extend('Mandjan Bérété', note='Brother of Sassouma (row 1254).')

# stable ordering: characters, roles, editorial
order = {'character': 0, 'role': 1, 'editorial': 2}
items = sorted(new.items(), key=lambda kv: order[kv[1]['type']])  # sort is stable
json.dump(dict(items), open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('entities:', len(items), {t: sum(1 for _, v in items if v['type'] == t) for t in order})
