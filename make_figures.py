"""Dark figures for the bergstromgis.com page, from notebook 01's saved tables.

Run after notebook 01:   ~/miniconda3/envs/geo/bin/python make_figures.py
Reads data/processed/*.csv and data/ref/community_areas.geojson. Writes figures/system_dark.png,
dow_dark.png, map_dark.png, downtown_dark.png, stations_dark.png and hero_dark.png (1200x630 card).
An optional argument sends the output elsewhere; env LS_PROC reads the tables from elsewhere.
"""
import os
import sys
from pathlib import Path

import geopandas as gpd
import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent
PROC = Path(os.environ.get("LS_PROC", ROOT / "data" / "processed"))
REF = ROOT / "data" / "ref"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "figures"
OUT.mkdir(parents=True, exist_ok=True)

CREDIT = "Brian Bergstrom  ·  December 2026  ·  bergstromgis.com"
SRC = "Data: CTA 'L' station entries, City of Chicago data portal. January to October of each year."

# bergstromgis.com brand tokens (orange + blue validated on this background for the rideshare post)
BG, TEXT, SUB, MUTED, LAND = "#120D0B", "#F1E7D6", "#D8CAB4", "#B4A28C", "#2A201B"
ORANGE, BLUE, DIMBAR = "#e76624", "#4a9ad6", "#4a3a30"
# Orange = furthest behind, gray = about the system average (64%), cream = close but still below 2019,
# blue ONLY for stations busier than 2019. Redone twice on 2026-12-31 after r/CTA readers said the colors
# were hard to read (first: all orange/brown; then: pale blue for 70-100% read as "above 2019").
# Checked with the dataviz validator on BG, all pairs: CVD and normal-vision separation pass, all 3:1+ contrast.
STEPS = ["#d24e18", "#f39a5e", "#8c847c", "#ddd6cb", "#3b97ea"]
BINS = [0, 0.5, 0.6, 0.7, 1.0]
BIN_LABELS = ["under 50%", "50 to 60%", "60 to 70%", "70 to 100%", "busier than 2019"]
HALO = [pe.withStroke(linewidth=3, foreground=BG)]
plt.rcParams.update({"font.family": "DejaVu Sans", "text.color": TEXT, "axes.edgecolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.labelcolor": MUTED,
                     "axes.facecolor": BG, "figure.facecolor": BG})

years = pd.read_csv(PROC / "system_years.csv")
dow = pd.read_csv(PROC / "day_of_week.csv")
st = pd.read_csv(PROC / "stations.csv")
areas = gpd.read_file(REF / "community_areas.geojson").to_crs(26971)
pts = gpd.GeoDataFrame(st, geometry=gpd.points_from_xy(st["lon"], st["lat"]), crs=4326).to_crs(26971)


def footer(fig, source=SRC, y=0.02):
    fig.text(0.015, y + 0.035, source, fontsize=8, color=MUTED, ha="left", va="bottom")
    fig.text(0.015, y, CREDIT, fontsize=8, color=MUTED, ha="left", va="bottom")


def style_ax(ax, grid="y"):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.spines["left"].set_color(DIMBAR); ax.spines["bottom"].set_color(DIMBAR)
    ax.tick_params(length=0)
    ax.grid(axis=grid, color=DIMBAR, lw=0.6, alpha=0.6); ax.set_axisbelow(True)


def pct(v):
    return f"{v * 100:.0f}%"


def color_for(v):
    return STEPS[np.digitize(v, BINS[1:])]


# ---------- 1. the system since 2001 ----------
def system():
    y = years.copy()
    y["weekend"] = (y["saturday"] + y["sunday"]) / (y.loc[y.y == 2019, "saturday"].item() + y.loc[y.y == 2019, "sunday"].item())
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.subplots_adjust(left=0.08, right=0.86, top=0.8, bottom=0.18)
    ax.axhline(1, color=MUTED, lw=0.8, ls=(0, (3, 3)))
    ax.plot(y["y"], y["weekday_vs_2019"], color=ORANGE, lw=2.2, marker="o", ms=3.5)
    ax.plot(y["y"], y["weekend"], color=BLUE, lw=2.2, marker="o", ms=3.5)
    style_ax(ax)
    ax.set_ylim(0, 1.35); ax.set_xlim(2000.5, 2026.5)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: pct(v)))
    ax.set_ylabel("entries per day, share of 2019", fontsize=9)
    last = y.iloc[-1]
    ax.text(2026.4, last["weekday_vs_2019"], f"  Weekdays\n  {pct(last['weekday_vs_2019'])}", color=ORANGE,
            fontsize=10, va="center", weight="bold", clip_on=False)
    ax.text(2026.4, last["weekend"], f"  Weekends\n  {pct(last['weekend'])}", color=BLUE, fontsize=10,
            va="center", weight="bold", clip_on=False)
    ax.text(2001, 1.03, "2019 level", color=MUTED, fontsize=8.5, va="bottom")
    ax.text(2020, 0.24, "COVID", color=SUB, fontsize=8.5, ha="center")
    fig.text(0.015, 0.93, "Weekends are nearly back on the 'L'. Weekdays aren't.", fontsize=15, weight="bold", color=TEXT)
    fig.text(0.015, 0.865, "Average daily entries at all CTA 'L' stations, January to October, as a share of 2019",
             fontsize=9.5, color=SUB)
    footer(fig)
    fig.savefig(OUT / "system_dark.png", dpi=150); plt.close(fig)


# ---------- 2. day of the week ----------
def days():
    fig, ax = plt.subplots(figsize=(8, 4.6))
    fig.subplots_adjust(left=0.1, right=0.97, top=0.78, bottom=0.2)
    colors = [ORANGE if d in ("Mon", "Fri") else DIMBAR for d in dow["day"]]
    ax.bar(dow["day"], dow["vs_2019"], color=colors, width=0.62)
    for i, r in dow.iterrows():
        ax.text(i, r["vs_2019"] + 0.015, pct(r["vs_2019"]), ha="center", va="bottom", fontsize=11, color=TEXT, weight="bold")
        ax.text(i, 0.03, f"{r['2026'] / 1000:.0f}k\nvs {r['2019'] / 1000:.0f}k", ha="center", va="bottom", fontsize=8, color=TEXT)
    style_ax(ax)
    ax.set_ylim(0, 0.8)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: pct(v)))
    ax.set_ylabel("2026 entries as a share of 2019", fontsize=9)
    fig.text(0.015, 0.92, "Mondays and Fridays came back least", fontsize=15, weight="bold", color=TEXT)
    fig.text(0.015, 0.855, "Average weekday entries at all 'L' stations, 2026 vs 2019 (bars show entries per day)",
             fontsize=9.5, color=SUB)
    footer(fig)
    fig.savefig(OUT / "dow_dark.png", dpi=150); plt.close(fig)


# ---------- 3. map ----------
LABELS = {"Cermak-Chinatown": (1, 0), "Morgan-Lake": (-1, 0), "Forest Park": (-1, 0), "Monroe/State": (1, 0),
          "O'Hare Airport": (1, 0.6)}


def draw_map(ax, labels=True, legend=True, size=1.0):
    areas.plot(ax=ax, color=LAND, edgecolor=BG, linewidth=0.5)
    g = pts.sort_values("wk_rides_2019", ascending=False)
    ax.scatter(g.geometry.x, g.geometry.y, s=(10 + g["wk_rides_2019"] / 70) * size,
               c=[color_for(v) for v in g["weekday_vs_2019"]], edgecolors=BG, linewidths=0.7, zorder=3)
    if labels:
        for name, (dx, dy) in LABELS.items():
            r = pts[pts["station"] == name]
            if r.empty:
                continue
            r = r.iloc[0]
            off = 900
            ax.annotate(f"{name.replace('-Lake', '').replace(' Airport', '')}\n{pct(r['weekday_vs_2019'])}",
                        (r.geometry.x, r.geometry.y), (r.geometry.x + dx * off, r.geometry.y + dy * off),
                        fontsize=8, color=TEXT, ha="left" if dx > 0 else "right" if dx < 0 else "center",
                        va="center" if dy == 0 else "top" if dy < 0 else "bottom", path_effects=HALO, zorder=4)
    if legend:
        h = [Line2D([], [], marker="o", ls="", ms=8, markerfacecolor=c, markeredgecolor=BG, label=l)
             for c, l in zip(STEPS, BIN_LABELS)]
        leg = ax.legend(handles=h, title="Weekday entries,\n2026 vs 2019", loc="lower left", frameon=False,
                        fontsize=8, title_fontsize=8.5, labelcolor=SUB)
        leg.get_title().set_color(SUB)
    ax.set_axis_off()


def station_map():
    fig, ax = plt.subplots(figsize=(7, 9))
    fig.subplots_adjust(left=0.02, right=0.98, top=0.88, bottom=0.08)
    draw_map(ax)
    fig.text(0.03, 0.95, "How far each 'L' station has come back", fontsize=14, weight="bold", color=TEXT)
    fig.text(0.03, 0.92, "Weekday entries, January to October 2026, as a share of 2019. Bigger dot = busier in 2019.",
             fontsize=8.8, color=SUB)
    footer(fig, "Data: CTA 'L' station entries, City of Chicago data portal.")
    fig.savefig(OUT / "map_dark.png", dpi=150); plt.close(fig)


# ---------- 4. downtown vs neighbourhoods, weekday vs weekend ----------
def downtown():
    a = pd.read_csv(PROC / "downtown.csv")       # every station, State/Lake at zero in 2026 (see notebook section 5)
    rows = []
    for dt, name in ((True, "Downtown"), (False, "Rest of the system")):
        r = a[a["downtown"] == dt].iloc[0]
        rows.append((name, r["weekday_vs_2019"], r["weekend_vs_2019"], r["stations"]))
    fig, ax = plt.subplots(figsize=(8, 4.8))
    fig.subplots_adjust(left=0.1, right=0.97, top=0.78, bottom=0.2)
    x = np.arange(2); w = 0.36
    ax.axhline(1, color=MUTED, lw=0.8, ls=(0, (3, 3)))
    for i, (name, wk, we, n) in enumerate(rows):
        for dx, v, c in ((-w / 2, wk, ORANGE), (w / 2, we, BLUE)):
            ax.bar(i + dx, v, width=w - 0.04, color=c)
            ax.text(i + dx, v + 0.02, pct(v), ha="center", va="bottom", fontsize=11, weight="bold", color=TEXT)
    style_ax(ax)
    ax.set_xticks(x, [f"{r[0]}\n({r[3]} stations)" for r in rows], fontsize=10, color=SUB)
    ax.set_ylim(0, 1.2)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: pct(v)))
    ax.set_ylabel("2026 entries as a share of 2019", fontsize=9)
    ax.legend(handles=[Line2D([], [], color=ORANGE, lw=8, label="Weekdays"), Line2D([], [], color=BLUE, lw=8, label="Weekends")],
              loc="upper right", frameon=False, fontsize=9, labelcolor=SUB, ncol=2, bbox_to_anchor=(1, 1.08))
    fig.text(0.015, 0.92, "Downtown came back for weekends, not for work", fontsize=15, weight="bold", color=TEXT)
    fig.text(0.015, 0.855, "Entries per day, January to October 2026 vs 2019. Downtown = Loop, Near North, Near West and Near South.",
             fontsize=9, color=SUB)
    footer(fig)
    fig.savefig(OUT / "downtown_dark.png", dpi=150); plt.close(fig)


# ---------- 5. most and least recovered stations ----------
def stations():
    busy = st[st["wk_rides_2019"] >= 1000]
    top = busy.nlargest(8, "weekday_vs_2019")
    bot = busy.nsmallest(8, "weekday_vs_2019").iloc[::-1]
    d = pd.concat([bot, top.iloc[::-1]]).reset_index(drop=True)
    fig, ax = plt.subplots(figsize=(9, 7))
    fig.subplots_adjust(left=0.27, right=0.95, top=0.86, bottom=0.12)
    yy = np.arange(len(d)) + np.where(np.arange(len(d)) >= 8, 0.8, 0)
    ax.axvline(1, color=MUTED, lw=0.8, ls=(0, (3, 3)))
    ax.barh(yy, d["weekday_vs_2019"], color=[color_for(v) for v in d["weekday_vs_2019"]], height=0.7)
    for y0, (_, r) in zip(yy, d.iterrows()):
        ax.text(r["weekday_vs_2019"] + 0.015, y0, f"{pct(r['weekday_vs_2019'])}   ({r['wk_rides_2026']:,.0f} a day)",
                va="center", fontsize=8.5, color=TEXT)
    lines = lambda l: l if l.count(",") < 2 else f"{l.count(',') + 1} lines"
    ax.set_yticks(yy, [f"{r['station']}  ({lines(r['lines'])})" for _, r in d.iterrows()], fontsize=8.5, color=SUB)
    style_ax(ax, grid="x")
    ax.set_xlim(0, 1.45)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: pct(v)))
    ax.text(0.02, yy[8] + 0.45 + 7.6, "Came back most", fontsize=10, weight="bold", color=TEXT, transform=ax.transData)
    ax.text(0.02, yy[7] + 0.55, "Came back least", fontsize=10, weight="bold", color=TEXT)
    fig.text(0.015, 0.94, "The stations that came back most, and least", fontsize=15, weight="bold", color=TEXT)
    fig.text(0.015, 0.9, "Weekday entries, January to October 2026, as a share of 2019. Stations with at least 1,000 entries a day in 2019.",
             fontsize=8.8, color=SUB)
    footer(fig)
    fig.savefig(OUT / "stations_dark.png", dpi=150); plt.close(fig)


# ---------- hero card ----------
def hero():
    fig = plt.figure(figsize=(8, 4.2))
    ax = fig.add_axes([0.5, 0.02, 0.5, 0.96])
    draw_map(ax, labels=False, legend=False, size=0.55)
    last = years.iloc[-1]; b = years[years.y == 2019].iloc[0]
    we = (last["saturday"] + last["sunday"]) / (b["saturday"] + b["sunday"])
    fig.text(0.05, 0.78, "Which 'L' stations\ncame back?", fontsize=21, weight="bold", color=TEXT, va="top")
    fig.text(0.05, 0.5, f"Weekday riders at each station, 2026 vs 2019.\nAll stations: weekdays {pct(last['weekday_vs_2019'])}, weekends {pct(we)}.",
             fontsize=9, color=SUB, va="top")
    for i, (c, l) in enumerate(zip(STEPS, BIN_LABELS)):
        fig.text(0.07 + (i // 3) * 0.17, 0.33 - (i % 3) * 0.055, "●", color=c, fontsize=11, va="center")
        fig.text(0.095 + (i // 3) * 0.17, 0.33 - (i % 3) * 0.055, l, color=SUB, fontsize=8, va="center")
    fig.text(0.05, 0.06, "bergstromgis.com", fontsize=8, color=MUTED)
    fig.savefig(OUT / "hero_dark.png", dpi=150); plt.close(fig)


for f in (system, days, station_map, downtown, stations, hero):
    f()
    print("ok", f.__name__)
print(f"figures in {OUT}")
