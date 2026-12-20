#!/usr/bin/env python3
"""Figures for the Sunjata narrative-network paper.

Reads the shared analysis files (character mentions, network tables, comparison tables)
and draws four figures (Figs. 2-5 of the paper). Only plain matplotlib, networkx, pandas and numpy are needed.

Usage:
    python sunjata_figures.py DATA_DIR [OUT_DIR] [--format png|pdf|svg|eps]

DATA_DIR holds sunjata_mentions.csv, sunjata_network_edges.csv, sunjata_network_metrics.csv,
sunjata_phase_networks.csv, comparison_network_metrics_v2.csv and
comparison_assortativity_bootstrap_v2.csv. OUT_DIR defaults to ./figures.

Figures (7.2 in wide, the full page width of a journal):
    fig2_network       Fig. 2 of the paper: the character network with and without the hero
    fig3_hero_effect   Fig. 3: assortativity of the Sunjata network by scenario and by link rule
    fig4_phases        Fig. 4: the six narrative phases of the epic
    fig5_comparison    Fig. 5: nine other texts compared with Sunjata, assortativity and attack
(Fig. 1, the map, is drawn separately.)
"""
import argparse
import re
from collections import Counter
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd

HERO = "Soundjata"            # spelling in the French text
HERO_LABEL = "Sunjata"        # spelling used in the paper
# narrative phases = ranges of aligned blocks of the parallel text, from the French chapter titles
PHASES = [("A", "ancestry", 1, 348), ("B", "childhood", 349, 723), ("C", "exile", 724, 1058),
          ("D", "Soumaoro", 1059, 1324), ("E", "war", 1325, 1989), ("F", "empire", 1990, 2365)]

# colors (Okabe-Ito set, distinguishable in deuteranopia) bound to scenarios across figures
C_FULL, C_REMOVED, C_SPLIT3, C_SPLIT5 = "#4D4D4D", "#E69F00", "#0072B2", "#56B4E9"
C_ATTACK = "#D55E00"           # perturbation marks only
C_GREY, C_LIGHT = "#6B6B6B", "#C8C8C8"

TEXT_LABELS = {
    "Sunjata (blocks)": "Sunjata (Niane)",
    "Beowulf": "Beowulf",
    "Gallic War I-IV": "Gallic War I–IV",
    "Gallic War I-VII": "Gallic War I–VII",
    "St Francis (Sabatier, ch. I-XX)": "St Francis (Sabatier)",
    "Laxdaela Saga": "Laxdæla saga",
    "Pride and Prejudice (full)": "Pride and Prejudice",
    "Pride and Prejudice (ch. 1-22)": "Pride and Prejudice, ch. 1–22",
    "Candide": "Candide",
    "Forsyte Part I": "Man of Property, Part I",
}


def set_style():
    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 8,
        "axes.titleweight": "regular", "axes.titlelocation": "left",
        "axes.spines.top": False, "axes.spines.right": False,
        "xtick.direction": "out", "ytick.direction": "out",
        "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 600,
        "savefig.bbox": "tight", "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
    })


def panel_letter(ax, letter, dx=-0.12, dy=1.04):
    ax.text(dx, dy, letter, transform=ax.transAxes, fontsize=10, fontweight="bold",
            ha="left", va="bottom")


def flatten_alpha(fig):
    """Replace each semi-transparent mark by the same color blended with white (for EPS,
    which has no transparency). On a white background the figure looks the same."""
    from matplotlib.collections import Collection
    from matplotlib.colors import to_rgba, to_rgba_array

    def blend(rgba):
        r, g, b, a = rgba
        return (r * a + 1 - a, g * a + 1 - a, b * a + 1 - a, 1.0)

    def flatten(art):
        alpha = art.get_alpha() if hasattr(art, "get_alpha") else None
        if alpha is None or alpha >= 1:
            return
        if hasattr(art, "get_edgecolor"):                                       # patches, collections
            fc, ec = to_rgba_array(art.get_facecolor()), to_rgba_array(art.get_edgecolor())
            many = isinstance(art, Collection)       # collections take a list of colors, patches one color
            if len(fc):
                art.set_facecolor([blend(c) for c in fc] if many else blend(fc[0]))
            if len(ec):
                art.set_edgecolor([blend(c) for c in ec] if many else blend(ec[0]))
        elif hasattr(art, "get_color"):                                         # lines, text
            art.set_color(blend(to_rgba(art.get_color(), alpha)))
        art.set_alpha(None)

    for art in fig.findobj():
        flatten(art)
        if hasattr(art, "get_bbox_patch") and art.get_bbox_patch() is not None:   # box behind a label
            flatten(art.get_bbox_patch())

# ---------------------------------------------------------------- data

def load_row_network(data):
    """Same-block network from the mention table: characters named in the same aligned block are linked."""
    m = pd.read_csv(data / "sunjata_mentions.csv")
    # mentions of an ambiguous alias (for example "Maghan", shared by two characters) are left out
    m = m[(m["type"] == "character") & m["ambiguous"].isna()]
    rows = m.groupby("block")["entity"].agg(lambda s: sorted(set(s)))
    G = nx.Graph()
    for ents in rows:
        for a, b in combinations(ents, 2):
            G.add_edge(a, b)
    return G, rows


def layout(G):
    """Rings around the hero: ring 1 holds his neighbors, ring 2 the characters two links away, ring 3 the
    rest of the connected part. Small separate groups sit in a row below. The order around each ring follows
    a force-directed layout, so that characters close to each other in the network stay close on the ring."""
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    main = G.subgraph(comps[0])
    dist = nx.single_source_shortest_path_length(main, HERO)
    base = nx.spring_layout(main, seed=3, k=0.45, iterations=500)
    cx, cy = np.mean([base[n] for n in main], axis=0)
    ang = {n: np.arctan2(base[n][1] - cy, base[n][0] - cx) for n in main}
    pos = {HERO: (0.0, 0.0)}
    for d, radius in ((1, 1.0), (2, 1.9), (3, 2.6)):
        ring = sorted([n for n in main if (dist[n] == d if d < 3 else dist[n] >= 3)], key=lambda n: ang[n])
        for i, n in enumerate(ring):
            t = 2 * np.pi * (i + 0.5) / len(ring) + (0.0 if d == 1 else 0.3 * d)
            pos[n] = (radius * np.cos(t), radius * np.sin(t))
    x0 = -1.2
    for c in comps[1:]:
        sub = G.subgraph(c)
        p = nx.spring_layout(sub, seed=1, scale=0.1) if len(c) > 1 else {n: (0.0, 0.0) for n in c}
        for n, (x, y) in p.items():
            pos[n] = (x0 + x, -3.1 + y)
        x0 += 0.5
    return pos


def r_of(G):
    return nx.degree_assortativity_coefficient(G) if G.number_of_edges() > 1 else float("nan")


def giant_share(G, n_total):
    return max((len(c) for c in nx.connected_components(G)), default=0) / n_total


def phase_table(rows):
    out = []
    for letter, name, lo, hi in PHASES:
        sub = rows[(rows.index >= lo) & (rows.index <= hi)]
        G = nx.Graph()
        for ents in sub:
            for a, b in combinations(ents, 2):
                G.add_edge(a, b)
        H = G.copy()
        H.remove_nodes_from([HERO])
        n_rows = hi - lo + 1   # blocks
        hero_rows = sum(HERO in ents for ents in sub)
        out.append(dict(phase=letter, name=name, blocks=n_rows, N=G.number_of_nodes(),
                        E=G.number_of_edges(), r=r_of(G), r_no_hero=r_of(H),
                        hero_share=hero_rows / n_rows))
    return pd.DataFrame(out)


def ci(s):
    """First two numbers of a string such as '[-0.245, -0.025] med -0.134'."""
    a, b = re.findall(r"-?\d+\.\d+|-?\d+", s)[:2]
    return float(a), float(b)


# ---------------------------------------------------------------- figure 1
"""Figure 1 is a map drawn separately"""

# ---------------------------------------------------------------- figure 2

def fig2_network(data):
    G, _ = load_row_network(data)
    edges = pd.read_csv(data / "sunjata_network_edges.csv")
    assert G.number_of_edges() == int((edges["n_same_block"] > 0).sum()), "edge count differs from file"
    N = G.number_of_nodes()
    pos = layout(G)
    H = G.copy()
    H.remove_nodes_from([HERO])
    deg = dict(G.degree())
    k_hero = deg[HERO]
    # label the five best-connected characters after the hero (the hubs named in the caption)
    top = [n for n, _ in sorted(deg.items(), key=lambda kv: (-kv[1], kv[0])) if n != HERO][:5]
    short = {"Sassouma Bérété": "Sassouma", "Dankaran Touman": "Dankaran"}
    LABEL_AT = {"Dankaran Touman": ((-3.0, -1.1), "right"), "Sogolon": ((-2.7, -2.5), "right"),
                "Sassouma Bérété": ((1.0, -3.1), "left"), "Naré Maghan": ((2.4, -2.1), "left")}

    fig, axes = plt.subplots(1, 2, figsize=(6.65, 3.75))
    for ax, graph, show_hero in ((axes[0], G, True), (axes[1], H, False)):
        hero_edges = [e for e in graph.edges if HERO in e]
        other_edges = [e for e in graph.edges if HERO not in e]
        nx.draw_networkx_edges(graph, pos, edgelist=other_edges, ax=ax, width=0.3, edge_color=C_LIGHT, alpha=0.9)
        nx.draw_networkx_edges(graph, pos, edgelist=hero_edges, ax=ax, width=0.5, edge_color=C_SPLIT3, alpha=0.45)
        others = [n for n in graph if n != HERO]
        nx.draw_networkx_nodes(graph, pos, nodelist=others, ax=ax, node_size=[6 + 5 * deg[n] for n in others],
                               node_color="#9A9A9A", edgecolors="white", linewidths=0.4)
        if show_hero:
            nx.draw_networkx_nodes(graph, pos, nodelist=[HERO], ax=ax, node_size=6 + 5 * deg[HERO],
                                   node_color=C_SPLIT3, edgecolors="white", linewidths=0.6)
        # hubs on the crowded lower side get a label placed in free space with a thin leader line;
        # the others are labeled next to their node
        for n in top + ([HERO] if show_hero else []):
            x, y = pos[n]
            name = HERO_LABEL if n == HERO else short.get(n, n)
            if n in LABEL_AT:
                (tx, ty), ha = LABEL_AT[n]
                ax.annotate(name, xy=(x, y), xytext=(tx, ty), fontsize=7, ha=ha, va="center", color="black",
                            arrowprops=dict(arrowstyle="-", lw=0.4, color="#8A8A8A", shrinkA=1.5, shrinkB=1.5),
                            bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.9))
            else:
                dx, dy = x, y
                norm = max(np.hypot(dx, dy), 1e-6)
                tx, ty = (x, y + 0.3) if n == HERO else (x + 0.22 * dx / norm, y + 0.22 * dy / norm)
                ax.text(tx, ty, name, fontsize=7, ha="center", va="center", color="black",
                        bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.8))
        ax.set_axis_off()
        ax.margins(0.06)
        ax.set_aspect('equal')
    axes[0].set_title(f"The hero is linked to {k_hero / (N - 1):.0%} of the other characters", pad=6)
    axes[1].set_title("Without the hero, most of the rest stays connected", pad=6)
    panel_letter(axes[0], "a", dx=-0.04, dy=1.06)
    panel_letter(axes[1], "b", dx=-0.04, dy=1.06)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.03, wspace=0.05)
    return fig


# ---------------------------------------------------------------- figure 3

def fig3_hero_effect(data):
    met = pd.read_csv(data / "sunjata_network_metrics.csv")
    scen, rcol = met.columns[0], "degree_assortativity"
    boot = pd.read_csv(data / "comparison_assortativity_bootstrap_v2.csv")
    b = boot[boot["text"] == "Sunjata (blocks)"].iloc[0]
    A = met[met[scen].str.startswith("A same-block")]

    def val(df, tail):
        return float(df[df[scen].str.endswith(tail)][rcol].iloc[0])

    labels = ["whole\ntext", "hero\nremoved", "hero split\nin 3", "hero split\nin 5"]
    vals = [val(A, "| full"), val(A, "| Sunjata removed"),
            val(A, "split into 3 (equal text length)"), val(A, "split into 5 (equal text length)")]
    cis = [ci(b["r_full_95CI"]), ci(b["r_removed_95CI"]), ci(b["r_split3_95CI"]), ci(b["r_split5_95CI"])]
    cols = [C_FULL, C_REMOVED, C_SPLIT3, C_SPLIT5]
    marks = ["o", "D", "s", "^"]

    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), gridspec_kw=dict(width_ratios=[0.9, 1.5], wspace=0.3))
    ax = axes[0]
    for i, (v, (lo, hi), c, mk) in enumerate(zip(vals, cis, cols, marks)):
        ax.plot([i, i], [lo, hi], color=c, lw=1.4, solid_capstyle="butt")
        ax.plot(i, v, mk, color=c, ms=6, mfc=c if i else "white", mew=1.4)
    ax.axhline(0, color=C_GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
    ax.set_xticks(range(4))
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.5, 3.5)
    ax.set_ylim(-0.30, 0.32)
    ax.set_ylabel("Degree assortativity $r$")
    ax.set_title("$r$ rises toward zero without the hero")
    panel_letter(ax, "a")

    # panel b: r against the number of slices, for three link rules
    ax = axes[1]
    ks = [1, 2, 3, 4, 5, 6, 8, 10, 15, 20]
    pos_k = {k: i + 1 for i, k in enumerate(ks)}
    styles = {"A": ("same block (main)", C_SPLIT3, "o", "-", 1.6),
              "B": ("same block, 3 long genealogy blocks dropped", C_GREY, "s", (0, (4, 2)), 1.1),
              "C": ("same or neighboring block", C_GREY, "^", (0, (1, 1.5)), 1.1)}
    for key, (lab, c, mk, ls, lw) in styles.items():
        sub = met[met[scen].str.startswith(key + " ")]
        removed = float(sub[sub[scen].str.endswith("Sunjata removed")][rcol].iloc[0])
        ys = [float(sub[sub[scen].str.endswith("| full")][rcol].iloc[0])]
        for k in ks[1:]:
            ys.append(float(sub[sub[scen].str.endswith(f"split into {k} (equal text length)")][rcol].iloc[0]))
        xs = [pos_k[k] for k in ks]
        ax.plot(xs, ys, color=c, lw=lw, ls=ls, marker=mk, ms=4.5, mfc=c if key == "A" else "white", mew=1.0,
                label=lab)
        ax.plot([-0.3], [removed], marker="D", color=c, ms=5, mfc=c if key == "A" else "white", mew=1.0, ls="none")
    ax.axhline(0, color=C_GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
    ax.set_xticks([-0.3] + [pos_k[k] for k in ks])
    ax.set_xticklabels(["hero\nremoved"] + ["1\n(whole)"] + [str(k) for k in ks[1:]])
    ax.set_xlabel("Number of pieces the hero is split into")
    ax.set_ylabel("Degree assortativity $r$")
    ax.set_xlim(-0.6, len(ks) + 0.6)
    ax.set_ylim(-0.30, 0.34)
    ax.set_title("The rise holds for the three link rules")
    ax.legend(loc="upper right", handlelength=2.6, borderaxespad=0.1)
    panel_letter(ax, "b")
    fig.subplots_adjust(left=0.08, right=0.96, top=0.88, bottom=0.2)
    return fig


# ---------------------------------------------------------------- figure 4

def fig4_phases(data):
    _, rows = load_row_network(data)
    ph = phase_table(rows)
    ref = pd.read_csv(data / "sunjata_phase_networks.csv")
    assert np.allclose(ph["r"].values, ref["r"].values, atol=0.01), "phase r differs from file"
    assert np.allclose(ph["hero_share"].values, ref["hero_block_share"].values, atol=0.002), "hero share differs from file"
    x = np.arange(len(ph))
    labels = [f"{a}\n{n}" for a, n in zip(ph["phase"], ph["name"])]

    fig, axes = plt.subplots(1, 2, figsize=(7.1, 2.7), gridspec_kw=dict(wspace=0.3))
    ax = axes[0]
    ax.bar(x, ph["hero_share"] * 100, color=C_SPLIT3, width=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Blocks with the hero (% of blocks)", fontsize=8)
    ax.set_ylim(0, 36)
    later = ph["hero_share"].iloc[1:] * 100
    ax.set_title(f"The hero is in {ph['hero_share'].iloc[0]:.0%} of the blocks at first, {later.min():.0f}–{later.max():.0f}% later", fontsize=8)
    panel_letter(ax, "a")

    ax = axes[1]
    ax.axhline(0, color=C_GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
    ax.plot(x, ph["r"], "o-", color=C_SPLIT3, lw=1.4, ms=5, label="all characters")
    ax.plot(x, ph["r_no_hero"], "D--", color=C_REMOVED, lw=1.0, ms=4.5, mfc="white", mew=1.2, label="hero removed")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Degree assortativity $r$ in the phase", fontsize=8)
    ax.set_ylim(-0.6, 0.65)
    pos_phases = ph.loc[ph["r"] > 0, "phase"].tolist()
    ax.set_title("With the hero, $r$ is positive only in phase " + ", ".join(pos_phases), fontsize=8)
    ax.legend(loc="upper center", handletextpad=0.4)
    panel_letter(ax, "b")
    fig.subplots_adjust(left=0.08, right=0.98, top=0.88, bottom=0.2)
    return fig


# ---------------------------------------------------------------- figure 5

def fig5_comparison(data):
    m = pd.read_csv(data / "comparison_network_metrics_v2.csv")
    boot = pd.read_csv(data / "comparison_assortativity_bootstrap_v2.csv")
    keep = m[(m["links"] == "same unit") & (m["unit"].isin(["blocks", "15-word windows"]))]
    full = keep[keep["scenario"] == "full"].set_index("text")
    split = keep[keep["scenario"] == "hero split 3"].set_index("text")
    bt = boot.set_index("text")
    texts = list(full.index)
    delta = {t: split.loc[t, "r_k"] - full.loc[t, "r_k"] for t in texts}
    texts.sort(key=lambda t: -delta[t])           # largest rise at the top
    y = {t: len(texts) - 1 - i for i, t in enumerate(texts)}

    fig, axes = plt.subplots(1, 2, figsize=(6.9, 3.7), gridspec_kw=dict(width_ratios=[1.0, 1], wspace=0.08),
                             sharey=True)
    ax = axes[0]
    for t in texts:
        for off, col, mk, rcol, cicol, fill in ((0.14, C_FULL, "o", full, "r_full_95CI", False),
                                                (-0.14, C_SPLIT3, "s", split, "r_split3_95CI", True)):
            lo, hi = ci(bt.loc[t, cicol])
            ax.plot([lo, hi], [y[t] + off] * 2, color=col, lw=1.0, alpha=0.55, solid_capstyle="butt")
            ax.plot(rcol.loc[t, "r_k"], y[t] + off, mk, color=col, ms=5, mfc=col if fill else "white", mew=1.3)
    ax.axvline(0, color=C_GREY, lw=0.6, ls=(0, (3, 2)), zorder=0)
    ax.axhspan(y["Sunjata (blocks)"] - 0.5, y["Sunjata (blocks)"] + 0.5, color="#EAF2F8", zorder=0, lw=0)
    ax.set_yticks([y[t] for t in texts])
    ax.set_yticklabels([TEXT_LABELS[t] for t in texts])
    ax.set_xlabel("Degree assortativity $r$")
    ax.set_xlim(-0.65, 0.4)
    ax.set_ylim(-0.7, len(texts) - 0.3)
    ax.set_title("$r$ before and after the hero is split in 3")
    ax.plot([], [], "o", color=C_FULL, mfc="white", mew=1.3, ms=5, label="whole text")
    ax.plot([], [], "s", color=C_SPLIT3, ms=5, label="hero split in 3")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.0), handletextpad=0.3, borderaxespad=0.2)
    panel_letter(ax, "a", dx=-0.45)

    ax = axes[1]
    for t in texts:
        ax.plot([full.loc[t, "att_top5"]] * 1, [y[t]], "s", color=C_ATTACK, ms=5)
        ax.plot([full.loc[t, "att_rand5"]], [y[t]], "o", color=C_FULL, mfc="white", mew=1.3, ms=5)
        ax.plot([full.loc[t, "att_top5"], full.loc[t, "att_rand5"]], [y[t]] * 2, color=C_LIGHT, lw=1.0, zorder=0)
    ax.axhspan(y["Sunjata (blocks)"] - 0.5, y["Sunjata (blocks)"] + 0.5, color="#EAF2F8", zorder=0, lw=0)
    ax.set_xlim(0, 105)
    ax.set_xlabel("Largest connected part left (% of nodes)")
    ax.set_title("Attack on the most central 5%")
    ax.plot([], [], "s", color=C_ATTACK, ms=5, label="top 5% by betweenness")
    ax.plot([], [], "o", color=C_FULL, mfc="white", mew=1.3, ms=5, label="random 5%")
    ax.legend(loc="lower left", bbox_to_anchor=(0.0, 0.0), handletextpad=0.3, borderaxespad=0.2)
    panel_letter(ax, "b", dx=-0.06)
    ax.tick_params(axis="y", length=0)
    fig.subplots_adjust(left=0.2, right=0.98, top=0.9, bottom=0.14)
    return fig


FIGURES = {"fig2_network": fig2_network, "fig3_hero_effect": fig3_hero_effect,
           "fig4_phases": fig4_phases, "fig5_comparison": fig5_comparison}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data_dir")
    ap.add_argument("out_dir", nargs="?", default="figures")
    ap.add_argument("--format", default="png", choices=["png", "pdf", "svg", "eps"])
    a = ap.parse_args()
    data, out = Path(a.data_dir), Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    set_style()
    for name, fn in FIGURES.items():
        fig = fn(data)
        if a.format == "eps":
                    flatten_alpha(fig)
        fig.savefig(out / f"{name}.{a.format}")
        plt.close(fig)
        print("saved", out / f"{name}.{a.format}")


if __name__ == "__main__":
    main()
