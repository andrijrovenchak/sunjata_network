import sys, json, shutil
sys.path.insert(0, '/tmp/claude-0/s/368703139284/scratchpad/scripts_blk')
import pandas as pd
from matcher import find_mentions, nfc

SP = '/tmp/claude-0/s/368703139284/scratchpad'
OUT = '/mnt/user-data/outputs'

df = pd.read_csv(f'{SP}/full_text.csv')
df['bam'] = df['bam'].fillna('')
df['fra'] = df['fra'].fillna('')
ent = json.load(open(f'{SP}/entities_v2.json', encoding='utf-8'))

rows, tab = find_mentions(df, ent)
m = pd.DataFrame(rows)

# sanity: matched_text is exactly the slice of the original text; sheet_row exists
by = df.set_index('sheet_row')
for r in m.itertuples():
    assert nfc(by.loc[r.sheet_row, r.lang])[r.char_start:r.char_end] == r.matched_text

m['lang'] = m['lang'].map({'fra': 'fr', 'bam': 'bam'})
type_order = {'character': 0, 'role': 1, 'editorial': 2}
m = m.sort_values(['sheet_row', 'lang', 'char_start', 'entity']).reset_index(drop=True)
m = m[['sheet_row', 'lang', 'entity', 'type', 'matched_text', 'char_start', 'char_end',
       'match_kind', 'ambiguous', 'candidates']]
m['ambiguous'] = m['ambiguous'].map({True: 'yes', False: ''})
m.to_csv(f'{OUT}/sunjata_mentions.csv', index=False, encoding='utf-8-sig')

amb = (m[m.ambiguous == 'yes'].groupby(['lang', 'matched_text', 'candidates']).size()
       .reset_index(name='n_mentions').sort_values(['n_mentions'], ascending=False))
amb.to_csv(f'{OUT}/sunjata_ambiguous_aliases.csv', index=False, encoding='utf-8-sig')

json.dump(ent, open(f'{OUT}/sunjata_entities.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

print('mention rows:', len(m), '| ambiguous rows:', int((m.ambiguous == 'yes').sum()))
print(m.groupby(['type', 'match_kind']).size())
print('rows with at least one mention:', m.sheet_row.nunique(), 'of', len(df))
print('entities with zero mentions:', [k for k in ent if k not in set(m.entity)])
