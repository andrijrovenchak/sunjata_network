# Character Networks of an African Epic: Niane's *Sunjata* in French and Bamana

Supporting files for the paper by Andrij Rovenchak.
Citation and DOI: [to be added]. Contact: [to be added].

The repository has two parts:

| Folder | Content |
|---|---|
| `sunjata/` | The analysis of Niane's *Soundjata ou l'épopée mandingue* (1960) in French and in the Bamana translation by Tarawore (2021): dictionary, mention table, networks, signed network, figures. |
| `comparison/` | Code and results for the seven comparison texts, nine versions in all (Section 2.4, Section 4.6, Table 4, Fig. 5 of the paper), all in the public domain. |

## What is not included

The French text of Niane (1960) and the Bamana translation of Tarawore (2021) are under copyright and are **not**
part of the repository. Only character lists, positions of mentions, labels and scripts are shared.

* The mention table (`sunjata_mentions.csv`) holds, for each mention, the sheet row, the block, the language, the
  entity, the matched string (a name or a role word of one to three words) and its character offsets. It holds no
  running text.
* The file with labeled pairs (`sunjata_signed_block_pairs.csv`) had its French-text column removed.
* The comparison texts are Project Gutenberg files and are included (see `comparison/`).

## Layout

```
README.md
sunjata/
  data/                       tables and the dictionary (see below)
  code/                       the three scripts for the figures and the signed analysis, and the scripts that made the tables
  naturalearth/               the two Natural Earth files for Fig. 1 (public domain)
  figures/
    fig*.tif                  RGB, 600 dpi, about 7 in wide, no caption text
    png/                      the same figures as PNG, 600 dpi (as drawn by the scripts in code/)
    pdf/                      the same figures as PDF (vector)
    figure_captions.txt
comparison/
  texts/  code/  data/  results/
```

## Quick start

```
pip install numpy pandas networkx matplotlib scipy             # tested with Python 3.13, networkx 3.7,
                                                                # numpy 2.5, pandas 3.0, matplotlib 3.11
cd sunjata
python code/sunjata_figures.py data figures/png                 # Figs. 2-5 (add --format pdf for PDF)
python code/fig1_map.py naturalearth figures/png                # Fig. 1 (Natural Earth files in naturalearth/, see below)
python code/signed_network_analysis.py data/sunjata_signed_block_pairs.csv --out results   # about 10 s
cd ../comparison/code
python run_comparison.py && python check_against_saved.py       # about 35 s
```

## Figures

| Paper | Script | File name | Notes |
|---|---|---|---|
| Fig. 1 map | `code/fig1_map.py` | `fig1_map` | Natural Earth land and rivers; the two extents are hand-drawn schematic envelopes (see below) |
| Fig. 2 network | `code/sunjata_figures.py` | `fig2_network` | |
| Fig. 3 hero effect | `code/sunjata_figures.py` | `fig3_hero_effect` | |
| Fig. 4 phases | `code/sunjata_figures.py` | `fig4_phases` | |
| Fig. 5 comparison | `code/sunjata_figures.py` | `fig5_comparison` | |

The scripts write PNG at 600 dpi (or PDF with `--format pdf`). The TIFF files `figure1.tif` to `figure5.tif` were made
from these PNG files (RGB, LZW compression, no caption text).

**How Fig. 1 was made.** Coastline and rivers (Niger, Senegal, Bafing, Bakoy, Gambia, Baoulé, Bani) come from Natural Earth
(public domain, 1:50m land and 1:10m rivers): `ne_50m_land.geojson` and `ne_10m_rivers_lake_centerlines.geojson`
from <https://github.com/nvkelso/natural-earth-vector> (geojson folder); `fig1_map.py` downloads them into the folder you
give if they are missing. Places are plotted at rounded coordinates of the modern sites (Niani, Kangaba, Kirina,
Bamako, Timbuktu, Gao, Walata, Koumbi Saleh); the identification of Niani and of Koumbi Saleh with a capital is
disputed. The two extents are **schematic**: hand-drawn polygons round places and regions named in the overview of
the empire by Canós-Donnay, blurred with a Gaussian filter (0.45 and 0.75 degrees) to show that the edges are
uncertain, with the 0.5 contour drawn dashed (heartland under Sunjata) or dotted (greatest extent, Mansa Musa). They
are illustrations and not measured boundaries. Panel b zooms in on the Manding heartland; the Sosso ellipse marks an
uncertain area. The polygon coordinates and the place coordinates are the only inputs chosen by hand and are listed
in the script.

## `sunjata/`

Unit of text: the aligned block of the French–Bamana parallel text (2,365 blocks, spreadsheet rows 27–2491).
The spreadsheet has the Bamana text in column 0 and the French text in column 1. `sunjata_row_to_block.csv` maps a
spreadsheet row to its block.

The hero is called **Soundjata** (the spelling of the French text) in the data files and in the scripts, and **Sunjata**
in the paper.

### Data (`sunjata/data/`)

```
sunjata_entities.json                 dictionary of 102 entries: 77 characters, 21 roles and 4 editorial names
                                      (Ibn Khaldoun, Askia Mohamed, Delafosse, Fodéba Keïta), with French and
                                      Bamana aliases, type, gender and roles
sunjata_mentions.csv                  4,685 mention records (sheet_row, block, language, entity, matched string,
                                      offsets): French 2,343 and Bamana 2,342
sunjata_ambiguous_aliases.csv         the 8 alias forms that can refer to more than one entity: Bala/Balla and
                                      Magan/Maghan (characters) and four jɔn forms (the roles Captif and Esclave).
                                      The 122 mention records with these aliases are flagged in the mention table
                                      (94 character, 28 role) and left out of the networks
sunjata_row_to_block.csv              spreadsheet row (27-2491) -> block (1-2365)
sunjata_network_edges.csv, sunjata_network_nodes.csv, sunjata_network.graphml
                                      main network: characters named in the same block (73 characters with links,
                                      201 links)
sunjata_network_metrics.csv, sunjata_network_strong_vs_weak.csv
                                      hero removal and splitting, link rules, strong and weak links
sunjata_phase_networks.csv, sunjata_phase_cast.csv       the six narrative phases
sunjata_gender_role_mixing.csv, sunjata_node_gender_roles.csv, sunjata_women_by_phase.csv
                                      gender and role analysis
sunjata_signed_block_pairs.csv        friendly/hostile/neutral label of each pair of characters in a block
                                      (298 blocks, 514 labeled pairs: friendly 275, hostile 110, neutral 129)
sunjata_signed_edges.csv, sunjata_signed_network.graphml, sunjata_signed_balance.csv
                                      signed network (65 characters, 123 links: 107 friendly, 16 hostile) and balance tests
sunjata_language_*.csv                French-only versus Bamana-only networks
comparison_*_v2.csv, comparison_character_lists_v2.json
                                      Sunjata and the seven comparison texts (nine versions; Table 4, Fig. 5)
```

### Code (`sunjata/code/`)

* `sunjata_figures.py` redraws Figs. 2–5 from the files in `data/`.
* `fig1_map.py` redraws Fig. 1 (see above).
* `signed_network_analysis.py` computes every number of the signed-network analysis (Sections 3.5 and 4.4) from
  `sunjata_signed_block_pairs.csv` alone: label counts, signed links, triangle balance against 1,500 shuffles of the
  signs, the best two-camp split, the versions with Sunjata removed or split into 3 and 5 nodes, and the
  strong-link check. Expected output for the shared file: friendly 275, hostile 110, neutral 129 (514 pairs); 65
  characters and 123 links (107 friendly, 16 hostile), no link with both signs; 98 triangles, 10.2% unbalanced
  against 30.1% for shuffled signs; 4 links broken by the best two-camp split against 13.4 for shuffled signs; with
  links of 2 or more blocks, 7.7% unbalanced against 40.4%.
* The other scripts in `code/` made the tables in `data/`. They were run in a working folder of their own and contain
  absolute paths of that folder. Several need the spreadsheet, which is not shared, so they are provided as a record of
  the method. Dictionary and mentions: `make_entities.py` (dictionary), `matcher.py` (matching: names are matched
  without case, accents or the Bamana letters ɛ ɔ ɲ ŋ, hyphens and apostrophes folded, with word boundaries and the
  longest alias first; the Bamana plural *-w* is accepted after every alias) and `build_outputs.py` (mention table and
  ambiguous aliases). Networks and measures: `network.py`, `epic_metrics.py`, `run_epic.py`, `boot_epic.py`,
  `strength_test.py`, `phases.py`, `gender_roles.py` and `lang_check_blk.py` (French-only against Bamana-only).
  `signed_prep.py` lists the candidate pairs of characters in each unit for labeling. `cmp_dicts.py`, `cmp_match.py` and
  `cmp_metrics.py` are early helpers that `phases.py` and `lang_check_blk.py` import; the comparison texts are handled by
  the code in `../comparison/code/`.

### What can be reproduced from the shared files

| Step | From the shared files? |
|---|---|
| Figures 1–5 | yes (`sunjata_figures.py`, `fig1_map.py`) |
| Signed-network analysis | yes (`signed_network_analysis.py`) |
| Comparison texts | yes (`comparison/`, public-domain texts included) |
| Dictionary matching, labeling of pairs, gender and role classes, comparison with the annotated corpus | no, they need the copyrighted texts (record of the method only) |

### Labels and AI assistance

The name dictionary, the friendly/hostile/neutral labels of pairs, and the gender and role classes were made with the help
of an AI language model (see the AI Disclosure Statement of the paper). There was a single coder and no second human
coder. The author checked individual cases and corrected two pairs (blocks 1181 and 1189); the full set has not been
checked by a second person (Section 5.3). The shared label file is the record of the labels: for each pair in a block
it gives F (friendly), H (hostile) or N (neutral co-mention). A link takes its sign from the blocks in which the pair
occurs, neutral blocks being ignored. In genealogy blocks, direct kin (parent and child, spouses, children of the
same mother) were labeled friendly and other pairs, such as grandparent and grandchild, neutral.

## `comparison/`

Companion to Section 2.4, Section 4.6, Table 4 and Fig. 5. It covers every text except *Sunjata* (analyzed in
`../sunjata/`): Beowulf, Laxdæla saga, Caesar's Gallic War (Books I–IV and I–VII), Sabatier's Life of St. Francis
(ch. I–XX), Voltaire's Candide, Galsworthy's The Man of Property (Part I), and Austen's Pride and Prejudice (full and
ch. 1–22).

```
texts/      the eight Project Gutenberg files as used (public domain; the Gutenberg licence is inside each file)
code/       name_lists.py       alias lists of all comparison texts (first batch: gallic, candide, beowulf, forsyte;
                                second batch: laxdaela, austen, gulliver, sabatier)
            prep_texts.py       step 1: cut the body of each text, split into sentences -> work/*.json
            matching.py         dictionary matching of names (longest alias first, word boundaries), units
            netmetrics.py       networks, hero removal / split, measures, targeted attack, bootstrap
            run_comparison.py   step 2: everything above for all texts -> results/
            check_against_saved.py   compares your run with the tables behind the paper
            gulliver_check.py   the Gulliver's Travels check mentioned in Section 2.4
data/       name_lists_as_json.json   the same alias lists as JSON (for reading; the code uses name_lists.py)
results/    comparison_network_metrics.csv, comparison_assortativity_bootstrap.csv     output of run_comparison.py
            *_no_gods.csv       sensitivity run without the nodes God (Beowulf) and Dieu (Candide), see below
            (the tables behind Table 4 and Fig. 5, with the Sunjata rows, are ../sunjata/data/comparison_*_v2.csv;
                                check_against_saved.py compares the run with them)
```

### Running it

```
pip install numpy pandas networkx
cd comparison/code
python prep_texts.py                  # prints sentences and words per text (they match Table 1)
python run_comparison.py              # about 35 s on one core
python run_comparison.py --drop-gods  # optional sensitivity run
python check_against_saved.py         # N, E, r, hub degree, giant component, attack values and all bootstrap
                                      # intervals reproduce exactly
python gulliver_check.py              # 6,861 windows, 2 with two named characters
```

The line ranges in `prep_texts.py` refer to the Gutenberg files in `texts/`. A freshly downloaded copy of the same book
can differ by a few lines, so use the supplied files when you want to reproduce the numbers.

### What the pipeline does

* Units: windows of 15 words (the main unit) and sentences (check). A character is "in" a unit if one of its aliases is.
* Links: binary; same unit ("same unit") or same/neighboring unit ("same or neighboring unit").
* Hero: the node with the highest degree. Removal, or split into k = 3 or 5 nodes by position in the text (equal text length).
* Measures per network: N, E, k_max, share in the largest component, C and path length against 30 random graphs with the
  same degree sequence, r (degree assortativity), diameter. The power-law exponent, the small-world index and the Louvain
  modularity Q with the number of communities are also computed but are not used in the paper.
* Targeted attack: share left in the largest component after removing the top 5% by betweenness; random 5% = mean of 30.
* Bootstrap: 200 resamples of the units (seed 0); 95% percentiles for r and for the change of r. (For *Sunjata*,
  including its phases, 300 resamples of the blocks are used; the signed analysis uses 1,500 sign shuffles.)
* Not reproduced exactly between networkx versions: C_rand, path_rand, S, Q and the number of communities (random graphs, Louvain).

### Things to know before you change anything

* Dictionaries are case-sensitive and were built from capitalized names in one pass; several aliases are restricted to a
  chapter range (Laxdæla: Olaf, Thorkell, Thorgils, Helgi, Thord; Candide: the baron before / after chapter V).
  Candide's alias list is French; the Laxdæla, Austen and Sabatier lists are English.
* The lists contain two non-human nodes: God (Beowulf; also Almighty, Wielder-of-Wonders, ...) and Dieu (Candide; also Providence).
  The sensitivity run (`results/*_no_gods.csv`) drops them:

      Beowulf, windows:  r -0.12 -> -0.14;  after split into 3  +0.08 -> +0.05;  attack 44% (68%) -> 36% (64%)
      Candide, windows:  r -0.37 -> -0.38;  after split into 3  -0.18 -> -0.16;  attack 92% (95%) -> 79% (93%)

  The Candide attack result changes the most: without Dieu, the targeted attack does more damage than random removal.

## Limits

* A single AI coder labeled the pairs and classes; there is no second human coder.
* Aliases are matched by a dictionary, so names that are also common words are ambiguous (the 8 forms listed above) and
  names missing from the dictionary are not found.
* The map extents in Fig. 1 are schematic.

## License

| Part | License |
|---|---|
| Code: all `.py` files in `sunjata/code/` and `comparison/code/` | MIT License (file `LICENSE`) |
| Data and documentation: the dictionary, the mention table, the labels, the network and result tables, the figures and captions, and this README | Creative Commons Attribution 4.0 International, CC BY 4.0 (file `LICENSE-data`) |
| Texts in `comparison/texts/` | Project Gutenberg license, stated in each file; not covered by the licenses above |
| Natural Earth files used for Fig. 1 (`sunjata/naturalearth/`) | public domain |

The licenses cover the author's own work only: the code, the dictionary, the labels and the tables. They give no
rights to the French text of Niane (1960) or to the Bamana translation of Tarawore (2021), which are under copyright
and are not part of this repository.

Copyright (c) 2026 Andrij Rovenchak.
