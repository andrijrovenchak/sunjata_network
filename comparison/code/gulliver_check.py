"""The check behind the sentence in Section 2.4 of the paper: Gulliver's Travels was left out because the narrator is
hardly ever named. Counts 15-word windows with at least one and at least two named characters (names only, no pronouns).
Run prep_texts.py first."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from matching import get_units2
sent, win, ns, nw, m = get_units2('gulliver_full', 'gulliver', 15, False, None)
print('windows', nw, '| with >=1 named character', len(win), '| with >=2 named characters', sum(len(s) >= 2 for s in win.values()))
