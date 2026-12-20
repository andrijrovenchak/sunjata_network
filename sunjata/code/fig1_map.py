#!/usr/bin/env python3
"""Fig. 1 of the Sunjata paper: map of the Mali empire (two panels).

Usage:
    python fig1_map.py [NE_DIR] [OUT_DIR] [--format png|pdf]

NE_DIR holds two Natural Earth files (public domain, https://www.naturalearthdata.com):
    ne_50m_land.geojson                      1:50m land
    ne_10m_rivers_lake_centerlines.geojson   1:10m rivers
If they are missing, the script tries to download them from the Natural Earth vector repository
(https://github.com/nvkelso/natural-earth-vector). NE_DIR defaults to ./naturalearth and OUT_DIR to ./figures.
Needs matplotlib, numpy, scipy and pillow.

How the figure was made
1. Coastline and rivers (Niger, Senegal, Bafing, Bakoy, Gambia, Baoule, Bani) come from Natural Earth.
2. Places are plotted at rounded coordinates of the modern sites (Niani, Kangaba, Kirina, Bamako, Timbuktu, Gao,
   Walata, Koumbi Saleh). The identification of Niani and of Koumbi Saleh with a capital is disputed.
3. The two extents are hand-drawn schematic envelopes (polygons core_poly and musa_poly below) round places and
   regions named in Canos-Donnay's overview of the empire. The polygons are blurred with a Gaussian filter
   (0.45 and 0.75 degrees) to show that their edges are uncertain; the 0.5 contour is drawn dashed (heartland
   under Sunjata) or dotted (greatest extent, Mansa Musa). They are illustrations, not measured boundaries.
4. Panel b zooms in on the Manding heartland; the Sosso ellipse marks an uncertain area, not a point.
The coordinates of the polygons and of the places are the only inputs that were chosen by hand.
"""
import argparse
import json
import urllib.request
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import ConnectionPatch, Ellipse, Patch, PathPatch, Rectangle
from matplotlib.path import Path as MPath
from scipy.ndimage import gaussian_filter

NE_URL = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/"
NE_FILES = ("ne_50m_land.geojson", "ne_10m_rivers_lake_centerlines.geojson")

C_MUSA, C_MUSA_D = "#2F6DAE", "#1F4E82"
C_CORE, C_CORE_D = "#E08A1E", "#9A5A06"
LAND, SEA, RIVER = "#F2F0EB", "#E8EFF4", "#7FA3C0"
RIVER_NAMES = {"Niger", "Sénégal", "Bafing", "Bakoy", "Gambia", "Baoulé", "Bani"}

# schematic envelopes of the two extents (lon, lat), drawn by hand
CORE_POLY = np.array([(-9.8, 11.0), (-8.0, 10.6), (-6.6, 11.4), (-6.2, 13.0), (-7.0, 14.4),
                      (-8.6, 14.6), (-9.9, 13.4), (-10.2, 12.0)])
MUSA_POLY = np.array([(-16.5, 12.4), (-16.0, 14.0), (-14.0, 16.0), (-11.5, 16.6), (-8.0, 18.0),
                      (-5.5, 17.6), (-2.0, 17.8), (0.8, 17.2), (1.0, 15.6), (-1.0, 15.0),
                      (-3.5, 13.8), (-4.5, 12.0), (-5.0, 10.5), (-8.0, 9.8), (-11.5, 10.6),
                      (-14.0, 11.2)])


def set_style():
    plt.rcParams.update({
        "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 9,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 8,
        "axes.titleweight": "regular", "axes.titlelocation": "left",
        "xtick.direction": "out", "ytick.direction": "out",
        "legend.frameon": False, "figure.dpi": 100, "savefig.dpi": 600,
        "savefig.bbox": "tight", "pdf.fonttype": 42, "ps.fonttype": 42,
    })


def panel_letter(ax, letter, dx, dy=1.02):
    ax.text(dx, dy, letter, transform=ax.transAxes, fontsize=10, fontweight="bold", ha="left", va="bottom")


def get_natural_earth(ne_dir):
    ne_dir.mkdir(parents=True, exist_ok=True)
    for name in NE_FILES:
        if not (ne_dir / name).exists():
            print("downloading", name)
            urllib.request.urlretrieve(NE_URL + name, ne_dir / name)
    land = json.loads((ne_dir / NE_FILES[0]).read_text())
    riv = json.loads((ne_dir / NE_FILES[1]).read_text())
    return land, riv


def draw(ne_dir):
    land, riv = get_natural_earth(Path(ne_dir))

    # land polygons that touch the map window
    rings = []
    for f in land["features"]:
        g = f["geometry"]
        polys = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
        for poly in polys:
            r = np.array(poly[0])
            if r[:, 0].max() >= -21 and r[:, 0].min() <= 6 and r[:, 1].max() >= 7 and r[:, 1].min() <= 21:
                rings.append(r)
    land_path = MPath.make_compound_path(*[MPath(r) for r in rings])

    river_lines, niger_pts = [], []
    for f in riv["features"]:
        g = f.get("geometry")
        nm = f["properties"].get("name")
        if not g or nm not in RIVER_NAMES:
            continue
        segs = [g["coordinates"]] if g["type"] == "LineString" else g["coordinates"]
        for s in segs:
            s = np.array(s)
            river_lines.append(s)
            if nm == "Niger":
                niger_pts.append(s)
    niger_pts = np.vstack(niger_pts)

    def niger_near(x, y):
        d = np.hypot(niger_pts[:, 0] - x, niger_pts[:, 1] - y)
        return niger_pts[d.argmin()]

    XA, YA = (-18.5, 3.0), (8.7, 19.8)
    step = 0.05
    glon = np.arange(-21, 6 + step, step)
    glat = np.arange(7, 21 + step, step)
    LON, LAT = np.meshgrid(glon, glat)
    gridpts = np.c_[LON.ravel(), LAT.ravel()]

    def fuzzy(poly, sigma_deg):
        m = MPath(poly).contains_points(gridpts).reshape(LON.shape).astype(float)
        return gaussian_filter(m, sigma_deg / step)

    M_core, M_musa = fuzzy(CORE_POLY, 0.45), fuzzy(MUSA_POLY, 0.75)

    def base(ax, xlim, ylim, lat0):
        ax.set_facecolor(SEA)
        patch = PathPatch(land_path, fc=LAND, ec="#B9B6AE", lw=0.4, transform=ax.transData)
        ax.add_patch(patch)
        for s in river_lines:
            ax.plot(s[:, 0], s[:, 1], color=RIVER, lw=0.8, solid_capstyle="round", zorder=2)
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_aspect(1 / np.cos(np.radians(lat0)))
        for sp in ax.spines.values():      # boxed frame, thin and dark grey
            sp.set_visible(True)
            sp.set_linewidth(0.6)
            sp.set_edgecolor("#444")
        return patch

    def fmt_lon(v):
        return f"{abs(v):g}°{'W' if v < 0 else 'E'}"

    def fmt_lat(v):
        return f"{v:g}°N"

    halo = [pe.withStroke(linewidth=2.2, foreground="white")]

    def place(ax, x, y, name, dx, dy, ha, marker="o", va="center"):
        ax.plot([x], [y], marker=marker, ms=3.6, mfc="#222" if marker == "o" else "white",
                mec="#222", mew=0.8, ls="none", zorder=5)
        ax.annotate(name, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va=va,
                    fontsize=8, color="#222", path_effects=halo, zorder=6)

    FW, FH = 7.2, 3.0
    fig = plt.figure(figsize=(FW, FH))
    gs = fig.add_gridspec(1, 2, width_ratios=[4.3, 2.4], wspace=0.12, left=0.055, right=0.995, top=0.90, bottom=0.14)
    axa, axb = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    pa = base(axa, XA, YA, 14)
    ext = [glon[0] - step / 2, glon[-1] + step / 2, glat[0] - step / 2, glat[-1] + step / 2]

    def tint(M, color, amax):
        rgb = matplotlib.colors.to_rgb(color)
        img = np.zeros(M.shape + (4,))
        img[..., :3] = rgb
        img[..., 3] = np.clip(M, 0, 1) * amax
        return img

    im1 = axa.imshow(tint(M_musa, C_MUSA, 0.42), extent=ext, origin="lower", interpolation="bilinear",
                     zorder=1.5, aspect="auto")
    im2 = axa.imshow(tint(M_core, C_CORE, 0.65), extent=ext, origin="lower", interpolation="bilinear",
                     zorder=1.6, aspect="auto")
    c1 = axa.contour(glon, glat, M_musa, levels=[0.5], colors=[C_MUSA_D], linestyles=[(0, (1.2, 2.0))],
                     linewidths=1.1, zorder=3)
    c2 = axa.contour(glon, glat, M_core, levels=[0.5], colors=[C_CORE_D], linestyles=[(0, (4, 2))],
                     linewidths=1.1, zorder=3)
    for art in (im1, im2):
        art.set_clip_path(pa)
    for cs in (c1, c2):
        cs.set_clip_path(pa)
    axa.set_xlim(*XA)
    axa.set_ylim(*YA)
    axa.set_aspect(1 / np.cos(np.radians(14)))

    # extent of the zoom window (panel b), chosen so that its shape fits panel b
    bx0, bx1 = -10.5, -6.2
    fig.canvas.draw()
    h_in = axa.get_position().height * FH
    w_in = axb.get_position(original=True).width * FW
    span = h_in / w_in * (bx1 - bx0) * np.cos(np.radians(12.7))
    by0, by1 = 12.7 - span / 2, 12.7 + span / 2

    place(axa, -3.0074, 16.7735, "Timbuktu", 4, 5, "left")
    place(axa, -0.0447, 16.2717, "Gao", -4, -6, "right")
    place(axa, -7.0, 17.3, "Walata", 0, 8, "center")
    place(axa, -7.9686, 15.7656, "Koumbi Saleh (Ghana?)", -4, -8, "right")
    nx, ny = niger_near(-5.4, 13.9)
    axa.annotate("Niger", (nx, ny), xytext=(5, 5), textcoords="offset points", fontsize=7, style="italic",
                 color="#4F7595", path_effects=halo, zorder=6)
    axa.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fill=False, ec="#333", lw=0.8, zorder=4))
    L = 500 / (111.32 * np.cos(np.radians(9.3)))
    axa.plot([-3.2, -3.2 + L], [9.3, 9.3], color="#222", lw=1.6, solid_capstyle="butt", zorder=6)
    axa.text(-3.2 + L / 2, 9.55, "500 km", ha="center", va="bottom", fontsize=7, color="#222")
    axa.set_xticks([-16, -12, -8, -4, 0])
    axa.set_xticklabels([fmt_lon(v) for v in [-16, -12, -8, -4, 0]])
    axa.set_yticks([10, 12, 14, 16, 18])
    axa.set_yticklabels([fmt_lat(v) for v in [10, 12, 14, 16, 18]])
    axa.set_title("Extent of Mali, c. 1235 and early 14th century", loc="left", fontsize=9)

    base(axb, (bx0, bx1), (by0, by1), 12.7)
    place(axb, -8.38417, 11.37972, "Niani (disputed)", 5, 0, "left")
    place(axb, -8.417, 11.933, "Kangaba", -5, 0, "right")
    place(axb, -8.1516, 12.3063, "Kirina", 5, -1, "left")
    place(axb, -8.0028, 12.6392, "Bamako (modern)", -5, 3, "right", marker="s")
    axb.add_patch(Ellipse((-7.8, 13.75), 1.0, 0.7, fill=False, ec="#444", ls=(0, (1.2, 1.8)), lw=1.0, zorder=4))
    axb.text(-7.8, 14.18, "Sosso (approx.)", ha="center", va="bottom", fontsize=8, color="#222",
             path_effects=halo, zorder=6)
    mx, my = niger_near(-7.3, 13.2)
    axb.annotate("Niger", (mx, my), xytext=(4, -3), textcoords="offset points", fontsize=7, style="italic",
                 color="#4F7595", path_effects=halo, zorder=6)
    Lb = 100 / (111.32 * np.cos(np.radians(11.2)))
    axb.plot([-10.35, -10.35 + Lb], [by0 + 0.2, by0 + 0.2], color="#222", lw=1.6, solid_capstyle="butt", zorder=6)
    axb.text(-10.35 + Lb / 2, by0 + 0.28, "100 km", ha="center", va="bottom", fontsize=7, color="#222")
    axb.set_xticks([-10, -9, -8, -7])
    axb.set_xticklabels([fmt_lon(v) for v in [-10, -9, -8, -7]])
    axb.set_yticks([11, 12, 13, 14])
    axb.set_yticklabels([fmt_lat(v) for v in [11, 12, 13, 14]])
    axb.set_title("The Manding heartland", loc="left", fontsize=9)
    fig.add_artist(ConnectionPatch(xyA=(bx1, by1), coordsA=axa.transData, xyB=(0, 1), coordsB=axb.transAxes,
                                   color="#555", lw=0.5, zorder=1))
    fig.add_artist(ConnectionPatch(xyA=(bx1, by0), coordsA=axa.transData, xyB=(0, 0), coordsB=axb.transAxes,
                                   color="#555", lw=0.5, zorder=1))
    panel_letter(axa, "a", dx=-0.07)
    panel_letter(axb, "b", dx=-0.115)

    h_core = Patch(fc=matplotlib.colors.to_rgba(C_CORE, 0.55), ec=C_CORE_D, ls=(0, (4, 2)), lw=1.1,
                   label="Heartland under Sunjata (c. 1235–1255)")
    h_musa = Patch(fc=matplotlib.colors.to_rgba(C_MUSA, 0.40), ec=C_MUSA_D, ls=(0, (1.2, 2.0)), lw=1.1,
                   label="Greatest extent, Mansa Musa (1312–1337)")
    fig.legend(handles=[h_core, h_musa], loc="lower center", ncol=2, frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, -0.03), handlelength=2.4, columnspacing=2.0)
    return fig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ne_dir", nargs="?", default="naturalearth")
    ap.add_argument("out_dir", nargs="?", default="figures")
    ap.add_argument("--format", default="png", choices=["png", "pdf"])
    a = ap.parse_args()
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    set_style()
    fig = draw(a.ne_dir)
    fig.savefig(out / f"fig1_map.{a.format}")
    plt.close(fig)
    print("saved", out / f"fig1_map.{a.format}")


if __name__ == "__main__":
    main()
