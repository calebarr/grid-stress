"""The report figures: one color scheme tied to meaning, one claim per figure, the key number on the chart.

Colors mean the same thing in every figure:
    blue    electricity demand            orange  data centers
    red     strain and cost               gray    comparison zones and everything else

Twenty-two figures in eight groups, saved to reports/figures/:
    00 at a glance
    where demand grew          01 map              02 share of growth      03 every zone
    what is driving it         04 by hour          05 added load           06 Virginia capacity   07 Northern Virginia
    what it is not             08 same weather     09 what explains it     10 per resident
    what it does to the grid   11 high-demand days 12 price spikes         13 winter storm
    what it costs              14 wholesale prices 15 capacity costs
    what the stress index shows   16 stress days   17 its three parts      18 Winter Storm Elliott
    can stress be explained or predicted   19 capacity and variation explained   20 model scores   21 the 2024 forecast

Inputs: the team's two merged tables and two data center lists (see paths.py for where they go), the zone outlines
(zone_outlines.py), county population (zone_population.py), the stress index and forecast tables (stress_model.py),
and two small reference tables in reference/.

Usage, from the repo root:
    python src/visualization/stress_model.py           # once, before the figures
    python src/visualization/make_figures.py           # all twenty-two, into reports/figures/
    python src/visualization/make_figures.py 05 14     # only these
"""
import sys

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import MaxNLocator

import common
import paths
import stress_model as sm
import zone_outlines as zo
from zone_population import zone_population

BLUE, BLUE_DARK = "#2a78d6", "#1c5cab"            # electricity demand
ORANGE, ORANGE_DARK = "#eb6834", "#b8461a"        # data centers
RED, RED_DARK = "#d03b3b", "#b02a2a"              # strain and cost
GRAY, GRAY_DARK, MUTED = "#a3a199", "#6f6d67", "#898781"   # comparison and context
GRAY_RAMP = ["#d9d7ce", "#c6c4bb", "#b0aea5", "#96948c", "#6f6d67"]   # the comparison zone's years, light to dark
FIRST, LAST = common.YEARS[0], common.YEARS[-1]
PJM_LOAD = "PJM hourly metered load"
_cache = {}


# ---------------------------------------------------------------------------------------
# Shared pieces
# ---------------------------------------------------------------------------------------
def rich(fig, x, y, parts, **style):
    """One line of text whose pieces can have different colors. parts: [(text, color or None), ...]."""
    renderer = fig.canvas.get_renderer()
    if style.get("va") == "top":                   # put the pieces on one baseline: a tall glyph such as "$" would push its piece down
        probe = fig.text(0, 0, "H", **style)
        y -= probe.get_window_extent(renderer).height / fig.bbox.height
        probe.remove()
        style = {**style, "va": "baseline"}
    for text, color in parts:
        text = text.replace(" ", " ")                         # so spaces at the joins keep their width
        piece = fig.text(x, y, text, color=color or common.INK, ha="left", **style)
        x += piece.get_window_extent(renderer).width / fig.bbox.width


def frame(kicker, title, subtitle, source, color, height=5.2, width=9.0):
    """A figure with a small colored label, a title that states the point, a subtitle and a source line."""
    fig = plt.figure(figsize=(width, height), dpi=common.DPI)
    fig.text(0.055, 1 - 0.20 / height, kicker.upper(), fontsize=8, fontweight="bold", color=color, ha="left", va="top")
    rich(fig, 0.055, 1 - 0.42 / height, title if isinstance(title, list) else [(title, None)], fontsize=14, fontweight="bold", va="top")
    fig.text(0.055, 1 - 0.80 / height, subtitle, fontsize=9.5, color=common.INK2, ha="left", va="top", linespacing=1.35)
    fig.text(0.055, 0.11 / height, "Source: " + source, fontsize=7.5, color=MUTED, ha="left", va="bottom")
    return fig


def finish(fig, name):
    common.finish(fig, name)


def hero(where, x, y, number, caption, color, size=30, transform=None, ha="left"):
    """A large number with a short caption under it."""
    kw = dict(transform=transform) if transform is not None else {}
    where.text(x, y, number, fontsize=size, fontweight="bold", color=color, ha=ha, va="bottom", **kw)
    where.text(x, y, caption, fontsize=9.5, color=common.INK2, ha=ha, va="top", linespacing=1.3, **kw)


def pct(value, digits=0):
    return "0%" if abs(value) < 0.5 and digits == 0 else common.minus(f"{value:+.{digits}f}%")


def daily_all():
    """The team's zone-by-day table with the extra columns the cost and weather figures need."""
    if "daily" not in _cache:
        cols = ["zone", "date_ept", "mean_load_mw", "load_mwh", "mean_lmp_rt", "hdd65_f", "cdd65_f"]
        _cache["daily"] = pd.read_csv(paths.need(paths.DAILY), usecols=cols, parse_dates=["date_ept"])
    return _cache["daily"]


def zone_means():
    """Average demand by zone and year, MW (zones as rows)."""
    t = daily_all()
    return t.groupby(["zone", t["date_ept"].dt.year])["mean_load_mw"].mean().unstack(1)


def bars_by_year(ax, counts, color, top, note):
    ax.set_xlim(counts.index[0] - 0.6, counts.index[-1] + 0.6)
    ax.set_ylim(0, top * 1.2)
    for year, n in counts.items():
        common.rounded_bar(ax, year, n, 0.46, color, radius_px=6)
        ax.text(year, n + top * 0.02, str(n), fontsize=9.5, color=common.INK, ha="center", va="bottom")
    ax.text(counts.index[0] - 0.4, top * 1.1, note, fontsize=11, fontweight="bold", color=common.INK, ha="left", va="center")
    ax.set_xticks(counts.index, [str(y) for y in counts.index])
    ax.tick_params(axis="x", length=0, labelsize=9)
    ax.grid(axis="y")


# ---------------------------------------------------------------------------------------
# 00 At a glance
# ---------------------------------------------------------------------------------------
def f00_at_a_glance():
    mean = zone_means().drop("RTO")
    growth = mean[LAST] - mean[FIRST]
    share = growth["DOM"] / growth.sum() * 100
    dc = common.dc_load_gw("DOM")
    days = common.high_demand_days("DOM")
    cap = common.virginia_sites().groupby("year")["total_facility_capacity_mw"].sum().cumsum()
    tiles = [
        (f"{share:.0f}%", f"of the growth in PJM's electricity\ndemand since {FIRST} came from\none zone, Dominion", BLUE_DARK),
        (f"+{dc[LAST] - dc[FIRST]:.1f} GW", f"of data center load added there,\nagainst +{growth['DOM'] / 1000:.1f} GW of total demand", ORANGE_DARK),
        (f"{cap[2025] / cap[2019]:.0f}×", "Virginia's data center capacity\ntoday, compared with 2019", ORANGE_DARK),
        (f"{days[LAST] / days[FIRST]:.0f}×", f"as many high-demand days in\nDominion's zone in {LAST} as in {FIRST}", RED_DARK),
    ]
    fig = frame("At a glance", "Data centers and the grid, in four numbers",
                f"Dominion's zone in Virginia, {FIRST} to {LAST}",
                f"{PJM_LOAD}; PJM data center load report (2026); Cleanview data center list.", common.INK2, height=3.6)
    for k, (number, caption, color) in enumerate(tiles):
        x = 0.055 + k * 0.235
        fig.add_artist(Line2D([x, x + 0.205], [0.60, 0.60], color=color, lw=2.2))
        fig.text(x, 0.36, number, fontsize=29, fontweight="bold", color=color, ha="left", va="bottom")
        fig.text(x, 0.33, caption, fontsize=9.5, color=common.INK2, ha="left", va="top", linespacing=1.35)
    finish(fig, "00_at_a_glance")


# ---------------------------------------------------------------------------------------
# Where demand grew
# ---------------------------------------------------------------------------------------
MAP_LABELS = {"DOM": "Dominion", "AEP": "AEP", "CE": "ComEd", "PS": "PSE&G"}     # the zones the story needs
MAP_OUTSIDE = {"PS": ((0.800, 0.640), "left")}                                    # label outside, with a line
MAP_HERO = (0.420, 0.105)                                                         # Dominion's large label, as a fraction of the map


def f01_map():
    import geopandas as gpd

    common.fetch_boundaries()
    zones = zo.split_zones()
    growth = common.zone_growth()
    zones["growth"] = zones["zone"].map(growth)
    zones["fill"] = [next(c for lo, hi, c, _ in common.GROWTH_CLASSES if lo < g <= hi) for g in zones["growth"]]
    states = gpd.read_file(paths.PUBLIC / "cb_2023_us_state_20m.zip").to_crs(common.MAP_CRS)
    counties = gpd.read_file(paths.PUBLIC / "cb_2023_us_county_5m.zip").to_crs(common.MAP_CRS)
    sites = common.operating_sites(zones)
    count = sites["zone"].value_counts()
    dominion = zones[zones["zone"] == "DOM"]
    borders = gpd.GeoSeries([zones.boundary.union_all()], crs=zones.crs)
    smooth = dominion.geometry.buffer(4000).buffer(-4000)

    fig = frame("Where demand grew",
                [("Data centers", ORANGE_DARK), (" cluster in Northern Virginia, where ", None), ("demand", BLUE_DARK), (" grew most", None)],
                f"Operating data centers, and the change in average electricity demand from {FIRST} to {LAST} in each PJM zone",
                f"{PJM_LOAD}; datacentermap.com site list. Zone outlines: EPA regions, split along county lines (approximate).",
                BLUE_DARK, height=5.7)
    ax = fig.add_axes([0.02, 0.06, 0.96, 0.75])

    def draw(a, dot, band):
        states.plot(ax=a, color=common.LAND, edgecolor="#cfcdc2", linewidth=0.5)
        zones.plot(ax=a, color=zones["fill"], edgecolor="none")
        borders.plot(ax=a, color=common.SURFACE, linewidth=0.7, zorder=3)
        smooth.difference(smooth.buffer(-band)).plot(ax=a, color="#0d366b", edgecolor="none", zorder=3)
        sites.plot(ax=a, marker="o", markersize=dot, color=ORANGE, edgecolor=common.SURFACE, linewidth=0.35, zorder=5)

    draw(ax, 11, band=3200)
    x0, y0, x1, y1 = zones.total_bounds
    ax.set_xlim(x0 - 40e3, x1 + 430e3)
    ax.set_ylim(y0 - 40e3, y1 + 30e3)
    ax.set_aspect("equal")
    ax.axis("off")

    ax.apply_aspect()
    m_per_px = (ax.get_xlim()[1] - ax.get_xlim()[0]) / ax.get_window_extent().width
    dots = sites.geometry.union_all()
    for row in zones[zones["zone"].isin(MAP_LABELS)].itertuples():
        main = row.zone == "DOM"
        if main:                                                  # the story's zone: a large figure, clear of the dots
            target = common.largest_piece(row.geometry).representative_point()
            ax.annotate(pct(row.growth), xy=(target.x, target.y - 60e3), xytext=MAP_HERO, textcoords="axes fraction", ha="center", va="bottom",
                        fontsize=26, fontweight="bold", color="#0d366b", path_effects=common.halo(), zorder=7,
                        arrowprops=dict(arrowstyle="-", color="#0d366b", lw=0.9, shrinkA=2, shrinkB=0))
            ax.text(MAP_HERO[0], MAP_HERO[1] - 0.012, f"Dominion's demand  ·  {count[row.zone]} sites", transform=ax.transAxes, fontsize=9.5,
                    color=common.INK, ha="center", va="top", path_effects=common.halo(), zorder=7)
            continue
        lines = [MAP_LABELS[row.zone], f"{pct(row.growth)} demand", f"{count[row.zone]} sites"]
        text = "\n".join(lines)
        style = dict(fontsize=10 if main else 8.5, fontweight="bold" if main else "normal", color=common.INK, linespacing=1.15,
                     path_effects=common.halo(), zorder=6)
        piece = common.largest_piece(row.geometry)
        if row.zone in MAP_OUTSIDE:
            at, align = MAP_OUTSIDE[row.zone]
            target = piece.representative_point()
            ax.annotate(text, xy=(target.x, target.y), xytext=at, textcoords="axes fraction", ha=align, va="center",
                        arrowprops=dict(arrowstyle="-", color=common.INK2, lw=0.6, shrinkA=3, shrinkB=0), **style)
            continue
        width = (max(len(line) for line in lines) * (17 if main else 13.5) + 10) * m_per_px
        height = ((33 if main else 28) * len(lines) + 6) * m_per_px
        tries = (common.label_spot(common.largest_piece(piece.buffer(-margin)), dots, width, height, gap * m_per_px, inside)
                 for margin, gap in ((6e3, 9), (2e3, 5)) for inside in (1.0, 0.85, 0.7))
        spot = next((found for found in tries if found), None)
        if spot:
            ax.text(*spot, text, ha="center", va="center", **style)
        else:
            print("  no room for", row.zone)

    inset = ax.inset_axes([0.755, 0.02, 0.245, 0.43])
    draw(inset, 22, band=800)
    nova = gpd.GeoSeries.from_xy([-78.0, -77.05], [38.52, 39.34], crs=4326).to_crs(common.MAP_CRS)
    inset.set_xlim(nova.x.min(), nova.x.max())
    inset.set_ylim(nova.y.min(), nova.y.max())
    inset.set_aspect("equal", adjustable="datalim")
    virginia = counties[counties["STATEFP"] == "51"]
    virginia.boundary.plot(ax=inset, color=common.SURFACE, linewidth=0.5, alpha=0.45, zorder=2)
    for county, dx, dy in [("Loudoun", -3e3, 3e3), ("Fairfax", 5e3, -6e3), ("Prince William", 3e3, -10e3)]:
        pt = virginia.loc[virginia["NAME"] == county].geometry.iloc[0].representative_point()
        inset.text(pt.x + dx, pt.y + dy, county, fontsize=7.5, color="#ffffff", ha="center", va="center",
                   path_effects=common.halo(common.BLUE_RAMP[11], 2), zorder=6)
    inset.set(xticks=[], yticks=[], xlabel="", ylabel="")
    for side in inset.spines.values():
        side.set(visible=True, color=common.INK2, linewidth=0.8)
    inset.text(0.04, 0.965, "Northern Virginia", transform=inset.transAxes, fontsize=9, fontweight="bold", color=common.INK,
               ha="left", va="top", path_effects=common.halo(), zorder=7)
    ax.indicate_inset_zoom(inset, edgecolor=common.INK2, linewidth=0.8, alpha=1)

    handles = [Patch(fc=c, ec=common.INK2, lw=0.5, label=label) for _, _, c, label in common.GROWTH_CLASSES if c in set(zones["fill"])]
    handles += [Line2D([], [], marker="o", ls="", ms=5, mfc=ORANGE, mec=common.SURFACE, mew=0.5, label="Operating data center, of any size")]
    legend = ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0.0, 0.0), title="Change in demand",
                       title_fontsize=8.5, alignment="left", handlelength=1.4, labelspacing=0.45, borderpad=0.6)
    legend.get_title().set_color(common.INK2)
    finish(fig, "01_map")


def f02_share_of_growth():
    mean = zone_means().drop("RTO")
    share_demand = mean.loc["DOM", FIRST] / mean[FIRST].sum() * 100
    growth = mean[LAST] - mean[FIRST]
    share_growth = growth["DOM"] / growth.sum() * 100
    fig = frame("Where demand grew",
                [("Dominion", BLUE_DARK), (f" has {share_demand:.0f}% of PJM's demand but drove {share_growth:.0f}% of its growth", None)],
                f"Dominion's zone as a share of all PJM electricity demand in {FIRST}, and of the growth in average demand from {FIRST} to {LAST}",
                f"{PJM_LOAD}, 21 zones.", BLUE_DARK, height=3.9)
    ax = fig.add_axes([0.27, 0.13, 0.705, 0.50])
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.6, 1.6)
    rows = [(1, share_demand, f"Share of PJM's demand\nin {FIRST}"), (0, share_growth, f"Share of PJM's growth,\n{FIRST} to {LAST}")]
    for y, share, _ in rows:
        ax.add_patch(Rectangle((0, y - 0.3), share - 0.18, 0.6, fc=BLUE, ec="none", zorder=3))
        ax.add_patch(Rectangle((share + 0.18, y - 0.3), 100 - share - 0.18, 0.6, fc="#dddbd3", ec="none", zorder=3))
        inside = share > 25
        ax.text(share - 2 if inside else share + 2, y, f"{share:.0f}%", fontsize=24, fontweight="bold", color="#ffffff" if inside else common.INK,
                ha="right" if inside else "left", va="center", zorder=4)
    ax.text(98, 0, f"The other {len(mean) - 1} zones", fontsize=9.5, color=GRAY_DARK, ha="right", va="center", zorder=4)
    ax.text(98, 1, f"The other {len(mean) - 1} zones", fontsize=9.5, color=GRAY_DARK, ha="right", va="center", zorder=4)
    ax.set_yticks([y for y, _, _ in rows], [label for _, _, label in rows])
    ax.tick_params(axis="y", labelsize=10, labelcolor=common.INK, pad=10, length=0)
    ax.set_xticks([])
    for side in ax.spines.values():
        side.set_visible(False)
    fig.text(0.975, 0.70, f"+{growth['DOM'] / 1000:.1f} of the +{growth.sum() / 1000:.1f} GW that PJM added", fontsize=9.5, color=common.INK2, ha="right", va="center")
    finish(fig, "02_share_of_growth")


def f03_every_zone():
    mean = zone_means().drop(["RTO", "OVEC"])
    index = (mean.div(mean[FIRST], axis=0) * 100).T                # rows: year, columns: zone
    change = index.loc[LAST] - 100
    others = change.drop("DOM")
    fig = frame("Where demand grew",
                [("Dominion", BLUE_DARK), (" pulled away from every other PJM zone", None)],
                f"Average electricity demand in each of PJM's {index.shape[1]} main zones, {FIRST} = 100",
                f"{PJM_LOAD}. OVEC, which averages about 35 MW, is left out.", BLUE_DARK, height=5.0)
    ax = fig.add_axes([0.075, 0.13, 0.70, 0.62])
    for zone in others.index:
        ax.plot(index.index, index[zone], color=GRAY, lw=1.0, alpha=0.7, zorder=2)
    ax.fill_between(index.index, 100, index["DOM"], color=BLUE, alpha=0.10, lw=0, zorder=1)
    ax.plot(index.index, index["DOM"], color=BLUE, lw=3.0, marker="o", ms=6.5, mec=common.SURFACE, mew=1.4, zorder=4)
    hero(ax, LAST + 0.14, index.loc[LAST, "DOM"] - 2.4, pct(change["DOM"]), "Dominion", BLUE_DARK, size=26)
    ax.text(LAST + 0.14, 100 + (others.min() + others.max()) / 2, f"The other {len(others)} zones\n{pct(others.min())} to {pct(others.max())}",
            fontsize=9.5, color=GRAY_DARK, va="center", linespacing=1.3)
    ax.set_xlim(FIRST - 0.15, LAST + 0.08)
    ax.set_xticks(index.index, [str(y) for y in index.index])
    ax.tick_params(axis="x", labelsize=9)
    ax.set_ylim(95, 127)
    ax.set_yticks(range(95, 126, 5))
    ax.set_ylabel(f"Average demand ({FIRST} = 100)")
    ax.grid(axis="y")
    finish(fig, "03_every_zone")


# ---------------------------------------------------------------------------------------
# What is driving it
# ---------------------------------------------------------------------------------------
def two_zone_legend(fig, y):
    handles = [Line2D([], [], color=common.YEAR_COLOR[FIRST], lw=2.6, label=f"{FIRST}"), Line2D([], [], color=common.YEAR_COLOR[LAST], lw=2.6, label=f"{LAST}, Dominion"),
               Line2D([], [], color=GRAY_RAMP[0], lw=2.6, label=f"{FIRST}"), Line2D([], [], color=GRAY_RAMP[-1], lw=2.6, label=f"{LAST}, Philadelphia"),
               Line2D([], [], color=common.INK2, lw=1.2, label="Years in between")]
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.045, y), ncol=5, columnspacing=1.4, handletextpad=0.6, handlelength=1.6)


def f04_by_hour():
    fig = frame("What is driving it",
                [("Demand", BLUE_DARK), (" rose at every hour of the day, even at 3 a.m.", None)],
                f"Average demand at each hour, Eastern time, one line per year. Each zone's {FIRST} average = 100.",
                f"{PJM_LOAD}.", BLUE_DARK, height=5.4)
    axes = fig.subplots(1, 2, sharey=True, gridspec_kw=dict(left=0.075, right=0.975, top=0.70, bottom=0.15, wspace=0.07))
    for ax, (zone, name), ramp in zip(axes, common.PANELS, (common.YEAR_COLOR, dict(zip(common.YEARS, GRAY_RAMP)))):
        h = common.hourly(zone)
        gw = h.groupby([h.index.year, h.index.hour])["gw"].mean().unstack(0)
        index = gw / h.loc[str(FIRST), "gw"].mean() * 100
        for year in common.YEARS:
            ends = year in (FIRST, LAST)
            ax.plot(index.index, index[year], color=ramp[year], lw=3.0 if ends else 1.4, zorder=4 if ends else 3)
        rise = gw[LAST] - gw[FIRST]
        if (index[LAST] - index[FIRST]).min() >= 5:
            ax.fill_between(index.index, index[FIRST], index[LAST], color=BLUE, alpha=0.07, lw=0, zorder=1)
            for hour, when, below in [(3, "3 a.m.", True), (18, "6 p.m.", False)]:
                ax.annotate("", xy=(hour, index.loc[hour, LAST] - 1), xytext=(hour, index.loc[hour, FIRST] + 1), zorder=6,
                            arrowprops=dict(arrowstyle="-|>", color=common.INK, lw=1.1, shrinkA=0, shrinkB=0, mutation_scale=9))
                y = index.loc[hour, FIRST] - 6 if below else index.loc[hour, LAST] + 6
                ax.text(hour, y, f"+{rise[hour]:.1f} GW at {when}", fontsize=10, fontweight="bold", color=BLUE_DARK,
                        ha="left" if below else "center", va="center", zorder=6)
            ax.text(0.2, 145.5, "The same rise, day and night", fontsize=9.5, color=common.INK2, ha="left", va="center")
        else:
            ax.text(11.5, index[LAST].max() + 9, "Almost no change at any hour", fontsize=10, fontweight="bold", color=GRAY_DARK, ha="center", va="center")
        ax.set_title(name, fontsize=9.5, color=common.INK, loc="left", pad=6)
        ax.set_xlabel("Hour of day")
        ax.set_xlim(-0.6, 23.6)
        ax.set_xticks([0, 6, 12, 18], ["12 a.m.", "6 a.m.", "12 p.m.", "6 p.m."])
        ax.grid(axis="y")
    axes[0].set_ylabel(f"Average demand ({FIRST} average = 100)")
    axes[0].set_ylim(70, 150)
    two_zone_legend(fig, 0.815)
    finish(fig, "04_by_hour")


def f05_added_load():
    mean = zone_means()
    zones = [("DOM", "Dominion (Virginia)"), ("AEP", "AEP (Ohio, West Virginia)")]
    demand = {z: (mean.loc[z, LAST] - mean.loc[z, FIRST]) / 1000 for z, _ in zones}
    centers = {z: float(common.dc_load_gw(z)[LAST] - common.dc_load_gw(z)[FIRST]) for z, _ in zones}
    fig = frame("What is driving it",
                [("Data center load", ORANGE_DARK), (" accounts for nearly all the ", None), ("total demand", BLUE_DARK), (" these zones added", None)],
                f"Gigawatts added from {FIRST} to {LAST} in PJM's two largest data center zones. Data center load is one part of total demand.\n"
                "Total demand is the yearly average and data center load is PJM's own figure at the July peak, so the match is approximate.",
                f"{PJM_LOAD}; PJM Data Center Load Forecast Accuracy Report (2026).", ORANGE_DARK, height=5.2)
    axes = fig.subplots(1, 2, sharey=True, gridspec_kw=dict(left=0.075, right=0.975, top=0.66, bottom=0.14, wspace=0.07))
    top = max(max(demand.values()), max(centers.values()))
    for ax, (zone, name) in zip(axes, zones):
        ax.set_xlim(-0.75, 1.75)
        ax.set_ylim(0, top * 1.28)
        for x, value, color in [(0, demand[zone], BLUE), (1, centers[zone], ORANGE)]:
            common.rounded_bar(ax, x, value, 0.5, color, radius_px=7)
            ax.text(x, value + top * 0.025, f"+{value:.1f} GW" if value >= 1 else f"+{value:.2f} GW", fontsize=13, fontweight="bold",
                    color=BLUE_DARK if x == 0 else ORANGE_DARK, ha="center", va="bottom")
        ax.set_xticks([0, 1], ["Total demand\nadded", "Data center\nload added"])
        ax.tick_params(axis="x", length=0, labelsize=9.5)
        ax.grid(axis="y")
        ax.set_title(name, fontsize=9.5, color=common.INK, loc="left", pad=6)
        ax.text(0.5, top * 1.2, f"{centers[zone] / demand[zone]:.0%} as large", fontsize=10, color=common.INK2, ha="center", va="center")
    axes[0].set_ylabel("Gigawatts added")
    finish(fig, "05_added_load")


def f06_virginia_capacity():
    s = common.virginia_sites()
    total = (s.groupby("year")["total_facility_capacity_mw"].sum().cumsum() / 1000).reindex(range(2014, 2026)).ffill()
    start, end = 2019, total.index[-1]
    ratio = total[end] / total[start]
    word = {2: "doubled", 3: "tripled", 4: "quadrupled"}.get(round(ratio), f"grown {ratio:.1f} times")
    fig = frame("What is driving it",
                [("Virginia's data center capacity", ORANGE_DARK), (f" has {word} since {start}", None)],
                "Capacity of all data centers operating in Virginia at the end of each year, in gigawatts.\nCapacity is what a site can draw, not what it uses.",
                "Cleanview list of Virginia data centers. Six of 358 operating sites have no opening year and are left out.", ORANGE_DARK, height=5.0)
    ax = fig.add_axes([0.075, 0.14, 0.86, 0.55])
    ax.fill_between(total.index, 0, total, color=ORANGE, alpha=0.16, lw=0, zorder=2)
    ax.plot(total.index, total, color=ORANGE, lw=3.0, marker="o", ms=6, mec=common.SURFACE, mew=1.3, zorder=3)
    ax.plot([start, start], [0, total[start]], color=ORANGE_DARK, lw=1, ls=(0, (3, 2)), zorder=2)
    ax.text(start - 0.15, total[start] + 0.9, f"{total[start]:.1f} GW", fontsize=11, fontweight="bold", color=ORANGE_DARK, ha="right", va="center")
    ax.text(end - 0.25, total[end] + 0.2, f"{total[end]:.1f} GW", fontsize=11, fontweight="bold", color=ORANGE_DARK, ha="right", va="bottom")
    hero(ax, 2014.2, total[end] * 0.74, f"{ratio:.0f}×", f"in the six years\nsince {start}", ORANGE_DARK, size=34)
    ax.set_xlim(total.index[0] - 0.4, end + 0.4)
    ax.set_ylim(0, total[end] * 1.14)
    ax.set_xticks(total.index, [str(y) for y in total.index])
    ax.tick_params(axis="x", labelsize=9)
    ax.set_ylabel("Operating capacity (GW)")
    ax.grid(axis="y")
    finish(fig, "06_virginia_capacity")


def f07_northern_virginia():
    import geopandas as gpd

    common.fetch_boundaries()
    s = common.virginia_sites()
    since = 2020
    share_new = s.loc[s["year"] >= since, "total_facility_capacity_mw"].sum() / s["total_facility_capacity_mw"].sum()
    nova_share = s.loc[s["county"].isin(["Loudoun", "Prince William", "Fairfax"]), "total_facility_capacity_mw"].sum() / s["total_facility_capacity_mw"].sum()
    word = {33: "A third", 50: "Half", 67: "Two-thirds", 75: "Three-quarters"}.get(round(share_new * 100), f"{share_new:.0%}")
    counties = gpd.read_file(paths.PUBLIC / "cb_2023_us_county_5m.zip").to_crs(common.MAP_CRS)
    sites = gpd.GeoDataFrame(s, geometry=gpd.points_from_xy(s["longitude"], s["latitude"]), crs=4326).to_crs(common.MAP_CRS)
    view = gpd.GeoSeries.from_xy([-77.95, -77.10], [38.60, 39.22], crs=4326).to_crs(common.MAP_CRS)

    fig = frame("What is driving it",
                [(f"{word} of ", None), ("Virginia's data center capacity", ORANGE_DARK), (f" opened since {since}", None)],
                f"Operating data centers in Northern Virginia, which holds {nova_share:.0%} of the state's capacity. Each circle is one site, sized by its capacity.",
                "Cleanview list of Virginia data centers; U.S. Census Bureau county lines.", ORANGE_DARK, height=5.8)
    ax = fig.add_axes([0.02, 0.055, 0.96, 0.75])
    ax.set_facecolor("#dfe7ee")
    near = counties[counties.intersects(view.union_all().envelope.buffer(60e3))]
    virginia = near["STATEFP"] == "51"
    near[~virginia].plot(ax=ax, color="#f1f0eb", edgecolor=common.SURFACE, linewidth=0.8)
    near[virginia].plot(ax=ax, color=common.LAND, edgecolor=common.SURFACE, linewidth=0.8)
    scale = 0.9
    for rows, color, z in [(sites[sites["year"] < since], GRAY, 4), (sites[sites["year"] >= since], ORANGE, 5)]:
        ax.scatter(rows.geometry.x, rows.geometry.y, s=rows["total_facility_capacity_mw"] * scale, color=color, alpha=0.85,
                   edgecolors=common.SURFACE, linewidths=0.6, zorder=z)
    ax.set_xlim(view.x.min(), view.x.max())
    ax.set_ylim(view.y.min(), view.y.max())
    ax.set_aspect("equal", adjustable="datalim")
    ax.set(xticks=[], yticks=[], xlabel="", ylabel="")
    for side in ax.spines.values():
        side.set_visible(False)
    for county, dx, dy in [("Loudoun", -12e3, 8e3), ("Fairfax", 5e3, -8e3), ("Prince William", -3e3, -8e3)]:
        pt = near.loc[(near["NAME"] == county) & virginia].geometry.iloc[0].representative_point()
        ax.text(pt.x + dx, pt.y + dy, county, fontsize=10, color=common.INK2, ha="center", va="center", path_effects=common.halo(common.LAND, 2.5), zorder=6)
    handles = [Line2D([], [], marker="o", ls="", ms=9, mfc=ORANGE, mec=common.SURFACE, mew=0.6, label=f"Opened {since} to 2025"),
               Line2D([], [], marker="o", ls="", ms=9, mfc=GRAY, mec=common.SURFACE, mew=0.6, label=f"Opened before {since}")]
    handles += [Line2D([], [], marker="o", ls="", ms=np.sqrt(mw * scale), mfc="none", mec=common.INK2, mew=0.9, label=f"{mw} MW") for mw in (50, 200)]
    legend = ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.012, 0.985), labelspacing=0.9, borderpad=0.9, handletextpad=0.9,
                       frameon=True, fontsize=9)
    legend.get_frame().set(facecolor=common.SURFACE, edgecolor="none", alpha=0.92)
    finish(fig, "07_northern_virginia")


# ---------------------------------------------------------------------------------------
# What it is not
# ---------------------------------------------------------------------------------------
def f08_same_weather():
    fig = frame("What it is not: the weather",
                [("Same weather, more power in ", None), ("Dominion", BLUE_DARK), (", but not in Philadelphia", None)],
                f"Typical daily peak demand at each temperature, one line per year. Each zone's {FIRST} average = 100.",
                f"{PJM_LOAD}; NOAA daily weather at Dulles and Philadelphia airports.", BLUE_DARK, height=5.4)
    axes = fig.subplots(1, 2, sharey=True, gridspec_kw=dict(left=0.075, right=0.975, top=0.70, bottom=0.15, wspace=0.07))
    for ax, (zone, name), ramp in zip(axes, common.PANELS, (common.YEAR_COLOR, dict(zip(common.YEARS, GRAY_RAMP)))):
        curves = common.demand_by_temperature(zone)
        for year in common.YEARS:
            ends = year in (FIRST, LAST)
            ax.plot(curves[year].index, curves[year], color=ramp[year], lw=3.0 if ends else 1.4, zorder=4 if ends else 3)
        gap = curves[LAST][60] - curves[FIRST][60]
        if abs(gap) >= 5:
            ax.annotate("", xy=(60, curves[LAST][60] - 1), xytext=(60, curves[FIRST][60] + 1), zorder=6,
                        arrowprops=dict(arrowstyle="-|>", color=common.INK, lw=1.1, shrinkA=0, shrinkB=0, mutation_scale=9))
            hero(ax, 39, 150, common.minus(f"{gap:+.0f} points"), f"higher at 60 °F than in {FIRST}", BLUE_DARK, size=18)
        else:
            ax.text(47, curves[LAST][60] + 46, "Almost no change at 60 °F", fontsize=10, fontweight="bold", color=GRAY_DARK, ha="center", va="center")
        ax.set_title(name, fontsize=9.5, color=common.INK, loc="left", pad=6)
        ax.set_xlabel("Daily average temperature (°F)")
        ax.set_xlim(14, 96)
        ax.grid(axis="y")
    axes[0].set_ylabel(f"Daily peak demand ({FIRST} average = 100)")
    axes[0].set_ylim(70, 170)
    two_zone_legend(fig, 0.815)
    finish(fig, "08_same_weather")


def weather_effect_gw(zone="DOM"):
    """Gigawatts of demand change that the difference in weather between the first and last year could account for.

    Fits the first year's daily demand to that day's heating need, cooling need (degree days) and whether it was a
    weekend, then asks how far the last year's average heating and cooling need would have moved that year's demand.
    """
    t = daily_all()
    z = t[t["zone"] == zone].dropna(subset=["hdd65_f", "cdd65_f", "mean_load_mw"])
    year = z["date_ept"].dt.year
    need = z.groupby(year)[["hdd65_f", "cdd65_f"]].mean()
    base = z[year == FIRST]
    x = np.column_stack([np.ones(len(base)), base["hdd65_f"], base["cdd65_f"], base["date_ept"].dt.dayofweek >= 5]).astype(float)
    coef, *_ = np.linalg.lstsq(x, base["mean_load_mw"].to_numpy(), rcond=None)
    moved = coef[1] * (need.loc[LAST, "hdd65_f"] - need.loc[FIRST, "hdd65_f"]) + coef[2] * (need.loc[LAST, "cdd65_f"] - need.loc[FIRST, "cdd65_f"])
    return float(moved) / 1000


def explanations(zone="DOM"):
    """Total demand added in a zone, and how much each explanation could account for on its own, all in gigawatts."""
    mean = zone_means()
    pop = zone_population()
    dc = common.dc_load_gw(zone)
    people = pop.loc[zone, LAST] / pop.loc[zone, FIRST] - 1
    return {"total": float(mean.loc[zone, LAST] - mean.loc[zone, FIRST]) / 1000,
            "centers": float(dc[LAST] - dc[FIRST]),
            "people": float(mean.loc[zone, FIRST] / 1000 * people),      # if each resident used what they did in the first year
            "people_pct": float(people * 100),
            "weather": weather_effect_gw(zone)}


def f09_what_else_changed():
    e = explanations("DOM")
    total = e["total"]
    rows = [("Data centers", "load they added, as reported by PJM", e["centers"], ORANGE, ORANGE_DARK),
            ("More people", f"{e['people_pct']:.0f}% more residents, each using\nwhat a resident used in {FIRST}", e["people"], GRAY, GRAY_DARK),
            ("Weather", f"{LAST}'s temperatures in place of {FIRST}'s", e["weather"], GRAY, GRAY_DARK)]
    assert e["centers"] > 0.9 * total and 0 < e["weather"] < e["people"] < 0.2 * total, "the title no longer matches the numbers"
    fig = frame("What it is not: more people or the weather",
                [("Data centers", ORANGE_DARK), (" can explain the added ", None), ("demand", BLUE_DARK), (". More people and the weather can't.", None)],
                f"Dominion's zone used {total:.1f} gigawatts more electricity in {LAST} than in {FIRST}. Each bar under the first shows how much\n"
                "of that one explanation could account for on its own. They are separate estimates, so they need not add up.",
                f"{PJM_LOAD}; PJM Data Center Load Forecast Accuracy Report (2026, July peak); U.S. Census Bureau; NOAA.", ORANGE_DARK, height=5.0)
    ax = fig.add_axes([0.30, 0.11, 0.66, 0.60])
    reach = total * 1.42
    ax.set_xlim(0, reach)
    ax.set_ylim(-0.75, 3.95)
    ax.plot([total, total], [-0.6, 3.05], color=BLUE_DARK, lw=1.2, ls=(0, (4, 3)), zorder=2)

    def row(y, name, detail, value, color, dark, big, share=None):
        common.rounded_barh(ax, y, value, 0.56, color)
        ax.text(-reach * 0.02, y + (0.11 if detail else 0), name, fontsize=11, fontweight="bold" if big else "normal", color=common.INK,
                ha="right", va="center", clip_on=False)
        if detail:
            ax.text(-reach * 0.02, y - 0.13, detail, fontsize=8.5, color=common.INK2, ha="right", va="top", linespacing=1.25, clip_on=False)
        at = (total if share and value > 0.8 * total else value) + reach * 0.018
        number = ax.text(at, y, f"+{value:.1f} GW", fontsize=15 if big else 11, fontweight="bold" if big else "normal", color=dark, ha="left", va="center")
        if share:
            ax.annotate(share, (1, 0.5), xycoords=number, xytext=(9, 0), textcoords="offset points", fontsize=9.5, color=common.INK2, ha="left", va="center")

    row(3.4, "Total demand added", "", total, BLUE, BLUE_DARK, True)
    ax.text(-reach * 0.02, 2.72, "WHAT COULD EXPLAIN IT", fontsize=7.5, fontweight="bold", color=MUTED, ha="right", va="center", clip_on=False)
    for k, (name, detail, value, color, dark) in enumerate(rows):
        row(2 - k, name, detail, value, color, dark, color != GRAY, f"{value / total:.0%} as large")
    ax.set_yticks([])
    ax.set_xticks(np.arange(0, total + 0.01, 0.5), [f"{v:.1f} GW" if v else "0" for v in np.arange(0, total + 0.01, 0.5)])
    ax.tick_params(axis="x", length=0)
    ax.grid(axis="x")
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    finish(fig, "09_what_else_changed")


def f10_per_resident():
    mean = zone_means().drop(["RTO", "OVEC"])
    pop = zone_population().reindex(mean.index)
    per = mean[[FIRST, LAST]].div(pop[[FIRST, LAST]]) * 1000                     # kW per resident
    change = ((per[LAST] / per[FIRST] - 1) * 100).sort_values()
    runner_up = change.drop("DOM").max()
    rest = (mean.drop("DOM")[[FIRST, LAST]].sum() / pop.drop("DOM")[[FIRST, LAST]].sum())
    rest_change = (rest[LAST] / rest[FIRST] - 1) * 100
    fig = frame("What it is not: more people",
                [("Per resident, ", None), ("Dominion's demand", BLUE_DARK), (f" is up {change['DOM']:.0f}%. In the rest of PJM it is up {rest_change:.0f}%.", None)],
                f"Change in average electricity demand per resident from {FIRST} to {LAST}, in each PJM zone",
                f"{PJM_LOAD}; U.S. Census Bureau county population estimates, shared out to zones by area.", BLUE_DARK, height=6.6)
    ax = fig.add_axes([0.27, 0.075, 0.68, 0.74])
    ax.set_xlim(min(change.min() * 1.3, -1.5), change.max() * 1.13)
    ax.set_ylim(-0.7, len(change) - 0.3)
    ax.axvline(0, color=common.AXIS, lw=1, zorder=2)
    for y, (zone, value) in enumerate(change.items()):
        main = zone == "DOM"
        if value >= 0:
            common.rounded_barh(ax, y, max(value, 0.05), 0.62, BLUE if main else GRAY)
        else:
            ax.add_patch(Rectangle((value, y - 0.31), -value, 0.62, fc=GRAY, ec="none", zorder=3))
        ax.text(max(value, 0) + change.max() * 0.012, y, pct(value), fontsize=13 if main else 8.5, fontweight="bold" if main else "normal",
                color=BLUE_DARK if main else common.INK2, ha="left", va="center")
    ax.set_yticks(range(len(change)), [common.ZONE_NAMES[z] for z in change.index])
    for tick, zone in zip(ax.get_yticklabels(), change.index):
        tick.set(fontsize=9, color=common.INK if zone == "DOM" else common.INK2, fontweight="bold" if zone == "DOM" else "normal")
    ax.tick_params(axis="y", length=0, pad=8)
    ax.set_xticks(range(0, int(change.max()) + 1, 5), [f"+{v}%" if v else "0%" for v in range(0, int(change.max()) + 1, 5)])
    ax.tick_params(axis="x", length=0)
    ax.grid(axis="x")
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    finish(fig, "10_per_resident")


# ---------------------------------------------------------------------------------------
# What it does to the grid
# ---------------------------------------------------------------------------------------
def f11_high_demand_days():
    counts = {zone: common.high_demand_days(zone) for zone, _ in common.PANELS}
    top = max(c.max() for c in counts.values())
    level = common.top5_level(common.daily("DOM")["peak_load_mw"]) / 1000
    fig = frame("What it does to the grid",
                [("High-demand days", RED_DARK), (" multiplied in Dominion, but not in Philadelphia", None)],
                f"Days each year when a zone's peak demand was above the level only its top 5% of days reached in {common.BASE[0]}–{common.BASE[1]}\n"
                f"({level:.1f} GW in Dominion's zone)",
                f"{PJM_LOAD}.", RED_DARK, height=5.2)
    axes = fig.subplots(1, 2, sharey=True, gridspec_kw=dict(left=0.075, right=0.975, top=0.68, bottom=0.12, wspace=0.07))
    for ax, (zone, name), color in zip(axes, common.PANELS, (RED, GRAY)):
        c = counts[zone]
        ratio = c[LAST] / c[FIRST]
        bars_by_year(ax, c, color, top, f"{ratio:.0f} times as many as in {FIRST}" if ratio >= 3 else "No upward trend")
        ax.set_title(name, fontsize=9.5, color=common.INK, loc="left", pad=6)
    axes[0].set_ylabel("High-demand days in the year")
    finish(fig, "11_high_demand_days")


def f12_price_spikes():
    dom = common.daily("DOM")
    high = dom["peak_load_mw"] > common.top5_level(dom["peak_load_mw"])
    price = common.hourly("DOM")["total_lmp_rt"]
    day_max = price.resample("D").max().reindex(dom.index)
    share = {True: (day_max[high] > common.SPIKE).mean() * 100, False: (day_max[~high] > common.SPIKE).mean() * 100}
    fig = frame("What it does to the grid",
                [("Price spikes", RED_DARK), (" are far more common on Dominion's high-demand days", None)],
                f"Share of days from {FIRST} to {LAST} with at least one hour above \\${common.SPIKE} per MWh in Dominion's zone.\n"
                f"The typical hourly price was \\${price.median():.0f}. The two go together; heat and cold drive both.",
                "PJM hourly metered load and real-time prices.", RED_DARK, height=4.9)
    ax = fig.add_axes([0.075, 0.17, 0.50, 0.51])
    ax.set_xlim(-0.6, 1.6)
    ax.set_ylim(0, 50)
    bars = [(0, share[True], RED, f"High-demand days\n({high.sum():,} days)"), (1, share[False], GRAY, f"All other days\n({(~high).sum():,} days)")]
    for x, value, color, _ in bars:
        common.rounded_bar(ax, x, value, 0.46, color)
        ax.text(x, value + 1.2, f"{value:.0f}%", fontsize=13, fontweight="bold", color=RED_DARK if color == RED else GRAY_DARK, ha="center", va="bottom")
    ax.set_xticks([b[0] for b in bars], [b[3] for b in bars])
    ax.tick_params(axis="x", length=0, labelsize=9.5)
    ax.set_yticks(range(0, 51, 10), [f"{v}%" for v in range(0, 51, 10)])
    ax.set_ylabel("Days with a price spike")
    ax.grid(axis="y")
    hero(fig, 0.66, 0.40, common.times(share[True] / share[False]), "as likely to have a price spike\nwhen demand is high", RED_DARK, size=34)
    finish(fig, "12_price_spikes")


def f13_winter_storm():
    n = common.storm_numbers()
    panels = [("demand", "Electricity demand (GW)", lambda v: f"{v:.1f}"),
              ("outages", "Power plants forced offline (GW)", lambda v: f"{v:.1f}"),
              ("price", "Electricity price ($ per MWh)", lambda v: f"${v:,.0f}")]
    fig = frame("What it does to the grid",
                [("In Winter Storm Elliott, electricity cost ", None), (f"{int(n['price'][1] / n['price'][0])} times", RED_DARK), (" its usual price", None)],
                "The storm's peak on December 23–26, 2022, against the usual level earlier that month. Demand and price are for\n"
                "Dominion's zone; plant outages are for the whole Mid-Atlantic and Dominion region.",
                "PJM hourly metered load, real-time prices and generation outage reports.", RED_DARK, height=5.6)
    axes = fig.subplots(1, 3, gridspec_kw=dict(left=0.06, right=0.975, top=0.50, bottom=0.11, wspace=0.26))
    for ax, (key, title, fmt) in zip(axes, panels):
        usual, storm = n[key]
        ax.set_xlim(-0.7, 1.7)
        ax.set_ylim(0, storm * 1.16)
        for x, value, color in [(0, usual, GRAY), (1, storm, RED)]:
            common.rounded_bar(ax, x, value, 0.46, color, radius_px=6)
            ax.text(x, value + storm * 0.02, fmt(value), fontsize=9.5, color=common.INK, ha="center", va="bottom")
        ax.set_xticks([0, 1], ["Usual", "Storm peak"])
        ax.tick_params(axis="x", length=0, labelsize=9.5)
        ax.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        ax.yaxis.set_major_formatter(lambda value, _: f"{value:,.0f}")
        ax.grid(axis="y")
        ax.text(0, 1.50, title, transform=ax.transAxes, fontsize=9.5, color=common.INK, ha="left", va="center")
        ax.text(0, 1.30, common.times(storm / usual), transform=ax.transAxes, fontsize=24, fontweight="bold", color=RED_DARK, ha="left", va="center")
        ax.text(0, 1.12, "the usual level", transform=ax.transAxes, fontsize=9.5, color=common.INK2, ha="left", va="center")
    finish(fig, "13_winter_storm")


# ---------------------------------------------------------------------------------------
# What it costs
# ---------------------------------------------------------------------------------------
def wholesale_prices():
    """Average real-time wholesale price by year, dollars per MWh, weighted by load: Dominion's zone and all of PJM."""
    t = daily_all().copy()
    t["cost"] = t["mean_lmp_rt"] * t["load_mwh"]
    g = t.groupby(["zone", t["date_ept"].dt.year])[["cost", "load_mwh"]].sum()
    price = (g["cost"] / g["load_mwh"]).unstack(0)                              # rows: year, columns: zone
    return pd.DataFrame({"dominion": price["DOM"], "pjm": price["RTO"], "more_pct": (price["DOM"] / price["RTO"] - 1) * 100})


def f14_wholesale_prices():
    p = wholesale_prices()
    assert (p["more_pct"] > 0).all(), "the title no longer matches the numbers"
    spike = p["pjm"].idxmax()
    fig = frame("What it costs",
                [("Wholesale power", RED_DARK), (f" costs more in Dominion's zone than across PJM, every year since {FIRST}", None)],
                "Average wholesale price of electricity, the price utilities pay for power before delivering it to homes. The PJM average\n"
                f"covers the whole 13-state grid. In {LAST}: \\${p.loc[LAST, 'dominion']:.0f} per megawatt-hour in Dominion's zone, \\${p.loc[LAST, 'pjm']:.0f} across PJM.",
                "PJM real-time prices and hourly metered load (each hour's price weighted by the electricity used).", RED_DARK, height=5.4)
    ax = fig.add_axes([0.085, 0.10, 0.875, 0.55])
    top = p["dominion"].max()
    ax.set_xlim(FIRST - 0.6, LAST + 0.6)
    ax.set_ylim(0, top * 1.2)
    for year, row in p.iterrows():
        common.rounded_bar(ax, year - 0.19, row["pjm"], 0.34, GRAY, radius_px=5)
        common.rounded_bar(ax, year + 0.19, row["dominion"], 0.34, RED, radius_px=5)
        last = year == LAST
        ax.text(year + 0.19, row["dominion"] + top * 0.02, f"{row['more_pct']:.0f}% more", fontsize=15 if last else 10.5, fontweight="bold",
                color=RED_DARK, ha="center", va="bottom")
    ax.text(spike - 0.62, p.loc[spike, "pjm"] * 0.93, f"Natural gas prices spiked\nin {spike}, lifting power\nprices everywhere", fontsize=9, color=GRAY_DARK,
            ha="right", va="top", linespacing=1.3)
    ax.legend(handles=[Patch(fc=GRAY, label="PJM average"), Patch(fc=RED, label="Dominion's zone")], loc="lower left", bbox_to_anchor=(-0.01, 1.01),
              ncol=2, frameon=False, fontsize=9.5, handlelength=1.1, handleheight=1.0, columnspacing=1.8, borderaxespad=0)
    ax.set_xticks(p.index, [str(y) for y in p.index])
    ax.tick_params(axis="x", length=0, labelsize=10)
    ax.yaxis.set_major_locator(MaxNLocator(5))
    ax.yaxis.set_major_formatter(lambda v, _: f"\\${v:.0f}")
    ax.set_ylabel("Dollars per megawatt-hour")
    ax.grid(axis="y")
    finish(fig, "14_wholesale_prices")


def capacity_costs(start="2020/2021"):
    """Yearly cost of PJM's capacity market, in billions of dollars, and the part the market monitor ties to data centers.

    reference/pjm_capacity_costs.csv was typed in from the reports of Monitoring Analytics, PJM's independent market
    monitor: revenue, price and cleared capacity by delivery year from Table 5-23 of the State of the Market Report for
    January to September 2026 (Section 5), auction prices from its Table 5-20, and the data center amounts from the
    monitor's auction analyses (see the note column). Each revenue was checked as price x capacity x days.
    """
    c = pd.read_csv(paths.REFERENCE / "pjm_capacity_costs.csv")
    check = c["weighted_avg_price_usd_per_mw_day"] * c["cleared_ucap_mw"] * c["days"]
    assert ((check / c["rpm_revenue_usd"] - 1).abs() < 0.001).all(), "a typed-in revenue does not match its price, capacity and days"
    c = c[c["delivery_year"] >= start].reset_index(drop=True)
    c["label"] = c["delivery_year"].str[:5] + c["delivery_year"].str[-2:]
    c["total"] = c["rpm_revenue_usd"] / 1e9
    c["centers"] = c["data_center_increase_usd"].fillna(0) / 1e9
    return c


def f15_capacity_costs():
    c = capacity_costs()
    jump = int(c["centers"].gt(0).idxmax())                  # the first year the monitor ties to data centers
    before, after = c.loc[jump - 1], c.loc[jump]
    ratio = after["total"] / before["total"]
    record = pd.read_csv(paths.REFERENCE / "pjm_capacity_costs.csv")
    earlier = record.loc[record["delivery_year"] < after["delivery_year"], "rpm_revenue_usd"].max() / 1e9
    dominion = after["bra_dom_price_usd_per_mw_day"] / after["bra_rto_price_usd_per_mw_day"] - 1
    assert 5.5 < ratio < 6 and after["total"] > earlier, "the title no longer matches the numbers"
    fig = frame("What it costs",
                [("What PJM pays to keep power plants on call", RED_DARK), (" rose nearly sixfold in one year", None)],
                "The yearly cost of PJM's capacity market, which pays power plants to be available when demand peaks. Customers pay it\n"
                "through their utilities. Years run June to May. Orange is the market monitor's estimate of what data center load added.",
                "Monitoring Analytics (PJM's independent market monitor), State of the Market Report for January–September 2026 and auction analyses.",
                RED_DARK, height=5.7)
    ax = fig.add_axes([0.085, 0.10, 0.875, 0.585])
    top = c["total"].max()
    ax.set_xlim(-0.6, len(c) - 0.4)
    ax.set_ylim(0, top * 1.3)
    gap = top * 0.008                                        # a sliver of background between the two parts of a bar
    for x, row in c.iterrows():
        rest = row["total"] - row["centers"]
        if row["centers"] > 0:
            ax.add_patch(Rectangle((x - 0.3, 0), 0.6, rest - gap, fc=GRAY, ec="none", zorder=3))
            common.rounded_bar(ax, x, row["total"], 0.6, ORANGE, radius_px=6)
            ax.add_patch(Rectangle((x - 0.31, 0), 0.62, rest, fc=common.SURFACE, ec="none", zorder=3.4))
            ax.add_patch(Rectangle((x - 0.3, 0), 0.6, rest - gap, fc=GRAY, ec="none", zorder=3.5))
            ax.text(x, rest + row["centers"] / 2, f"\\${row['centers']:.1f}B", fontsize=10, fontweight="bold", color=common.INK, ha="center", va="center", zorder=5)
        else:
            common.rounded_bar(ax, x, row["total"], 0.6, GRAY, radius_px=6)
        key = x in (jump - 1, jump)
        ax.text(x, row["total"] + top * 0.02, f"\\${row['total']:.1f}B", fontsize=13 if key else 10, fontweight="bold" if key else "normal",
                color=RED_DARK if key else common.INK2, ha="center", va="bottom")
    hero(ax, 0.015, 0.84, f"\\${before['total']:.1f} billion to \\${after['total']:.1f} billion",
         f"from {before['label']} to {after['label']}, a record. That year Dominion's zone\npaid about {dominion:.0%} more for each unit of capacity than most of PJM.",
         RED_DARK, size=20, transform=ax.transAxes)
    total = c["centers"].sum()
    ax.legend(handles=[Patch(fc=ORANGE, label=f"Added by data center load, existing and forecast: \\${total:.1f} billion over four years"),
                       Patch(fc=GRAY, label="Everything else")],
              loc="lower left", bbox_to_anchor=(-0.01, 1.01), ncol=2, frameon=False, fontsize=9.5, handlelength=1.1, handleheight=1.0,
              columnspacing=1.8, borderaxespad=0)
    ax.set_xticks(range(len(c)), c["label"])
    ax.tick_params(axis="x", length=0, labelsize=10)
    ax.set_yticks(range(0, int(top) + 1, 5), [f"\\${v}B" if v else "\\$0" for v in range(0, int(top) + 1, 5)])
    ax.set_ylabel("Billions of dollars a year")
    ax.grid(axis="y")
    finish(fig, "15_capacity_costs")


# ---------------------------------------------------------------------------------------
# What the stress index shows, and whether stress can be explained or predicted
# (the team's analysis, rebuilt by stress_model.py; run that first)
# ---------------------------------------------------------------------------------------
STRESS_SOURCE = "The team's Grid Stress Index, rebuilt from PJM hourly load, outage forecasts and congestion prices."
MODEL_SOURCE = "The team's next-day forecast (logistic regression), rebuilt from the same PJM data and NOAA daily weather."


def f16_stress_days():
    d = sm.load("stress_daily_dom.csv")
    counts = d.groupby("year")["high_stress"].sum().astype(int)
    peak = int(counts.idxmax())
    assert peak == 2022 and counts[LAST] > counts[LAST - 1], "the title no longer matches the numbers"
    fig = frame("What the stress index shows",
                [("High-stress days", RED_DARK), (f" peaked in {peak} and came back in {LAST}", None)],
                "Days each year when the team's Grid Stress Index for Dominion's zone was above the level only the top 5% of days\n"
                f"reached in {common.BASE[0]}–{common.BASE[1]}. The index combines electricity demand, power plant outages and transmission congestion.",
                STRESS_SOURCE, RED_DARK, height=5.0)
    ax = fig.add_axes([0.085, 0.11, 0.875, 0.56])
    top = counts.max()
    ax.set_xlim(counts.index[0] - 0.6, counts.index[-1] + 0.6)
    ax.set_ylim(0, top * 1.22)
    for year, n in counts.items():
        if n:
            common.rounded_bar(ax, year, n, 0.5, RED, radius_px=6)
        big = year in (peak, LAST)
        ax.text(year, n + top * 0.02, str(n), fontsize=16 if big else 11, fontweight="bold" if big else "normal",
                color=RED_DARK if big else common.INK2, ha="center", va="bottom")
    ax.text(counts.index[0] - 0.45, top * 1.12, "Not the same as high-demand days.\nA high-stress day is one when demand,\noutages and congestion ran high together.",
            fontsize=9.5, color=common.INK2, ha="left", va="top", linespacing=1.35)
    ax.set_xticks(counts.index, [str(y) for y in counts.index])
    ax.tick_params(axis="x", length=0, labelsize=10)
    ax.set_ylabel("High-stress days in the year")
    ax.grid(axis="y")
    finish(fig, "16_stress_days")


def f17_stress_parts():
    h = sm.load("stress_hourly_dom.csv.gz", parse_dates=["date_ept"])
    by = h.groupby(h["date_ept"].dt.year)[["demand", "outages", "congestion"]].mean()
    assert by["demand"].is_monotonic_increasing and by["outages"].idxmax() == 2022 and by["congestion"].idxmax() == 2022, "the title no longer matches the numbers"
    fig = frame("What the stress index shows",
                [("Demand", BLUE_DARK), (" pressure rose every year. Outages and congestion peaked in 2022, then eased.", None)],
                "The three parts of the Grid Stress Index for Dominion's zone, as yearly averages. Each score runs from 0 to 100 and says\n"
                f"how an hour ranks among all {common.BASE[0]}–{common.BASE[1]} hours. The index is their average, so it fell after 2022 while demand kept climbing.",
                STRESS_SOURCE, BLUE_DARK, height=5.2)
    ax = fig.add_axes([0.085, 0.11, 0.70, 0.55])
    ax.axvspan(2021.75, 2022.25, color=RED, alpha=0.07, lw=0)
    ax.text(2022, 77.5, "2022", fontsize=9.5, fontweight="bold", color=RED_DARK, ha="center", va="center")
    series = [("outages", "Power plant outages", GRAY_DARK, 2.0), ("congestion", "Transmission congestion", RED, 2.0), ("demand", "Demand", BLUE, 3.2)]
    for column, name, color, width in series:
        big = column == "demand"
        ax.plot(by.index, by[column], color=color, lw=width, marker="o", ms=7 if big else 5.5, mec=common.SURFACE, mew=1.4, zorder=4 if big else 3)
        ax.text(LAST + 0.12, by.loc[LAST, column], f"{name}  {by.loc[LAST, column]:.0f}", fontsize=11 if big else 9.5, fontweight="bold" if big else "normal",
                color=BLUE_DARK if big else (RED_DARK if column == "congestion" else GRAY_DARK), ha="left", va="center")
    ax.text(FIRST, by.loc[FIRST, "demand"] - 3.2, f"{by.loc[FIRST, 'demand']:.0f}", fontsize=11, fontweight="bold", color=BLUE_DARK, ha="center", va="top")
    ax.set_xlim(FIRST - 0.25, LAST + 0.1)
    ax.set_ylim(25, 80)
    ax.set_xticks(by.index, [str(y) for y in by.index])
    ax.tick_params(axis="x", length=0, labelsize=10)
    ax.set_ylabel("Pressure score (0 to 100)")
    ax.grid(axis="y")
    finish(fig, "17_stress_parts")


def f18_storm_index():
    d = sm.load("stress_daily_dom.csv", parse_dates=["date_ept"])
    worst = d.loc[d["mean_gsi"].idxmax()]
    storm = (pd.Timestamp("2022-12-23"), pd.Timestamp("2022-12-26"))
    assert storm[0] <= worst["date_ept"] <= storm[1], "the title no longer matches the numbers"
    level = d["threshold"].iloc[0]
    w = d[(d["date_ept"] >= "2022-12-01") & (d["date_ept"] <= "2023-01-05")]
    fig = frame("What the stress index shows",
                [("The stress index", RED_DARK), (" hit its five-year high during Winter Storm Elliott", None)],
                "Daily Grid Stress Index for Dominion's zone, December 2022 into January 2023. The storm brought extreme cold to PJM on\n"
                "December 23 to 26. This checks that the index responds to one known emergency; it does not prove the index in general.",
                STRESS_SOURCE, RED_DARK, height=5.2)
    ax = fig.add_axes([0.085, 0.11, 0.875, 0.55])
    half = pd.Timedelta(hours=12)
    ax.axvspan(storm[0] - half, storm[1] + half, color=RED, alpha=0.08, lw=0)
    ax.text(storm[0] + (storm[1] - storm[0]) / 2, 113, "Winter Storm Elliott", fontsize=9.5, fontweight="bold", color=RED_DARK, ha="center", va="center")
    high = w["mean_gsi"] > level
    ax.bar(w["date_ept"], w["mean_gsi"], width=0.72, color=np.where(high, RED, GRAY), zorder=3)
    ax.axhline(level, color=common.INK, lw=1.1, ls=(0, (4, 3)), zorder=4)
    ax.text(w["date_ept"].iloc[-1] + half, level + 2, f"high-stress level: {level:.0f}", fontsize=9, color=common.INK, ha="right", va="bottom")
    hero(ax, 0.02, 0.84, f"{worst['mean_gsi']:.0f} out of 100", f"on December {worst['date_ept'].day}, {worst['date_ept'].year}:\nthe highest day in five years",
         RED_DARK, size=24, transform=ax.transAxes)
    ax.set_xlim(w["date_ept"].iloc[0] - half * 1.4, w["date_ept"].iloc[-1] + half * 1.4)
    ax.set_ylim(0, 120)
    ax.set_yticks(range(0, 101, 25))
    ticks = [t for t in w["date_ept"] if t.day in (1, 8, 15, 22, 29)]
    ax.set_xticks(ticks, [f"{t:%b} {t.day}" for t in ticks])
    ax.tick_params(axis="x", length=0, labelsize=9.5)
    ax.set_ylabel("Grid Stress Index, daily average")
    ax.grid(axis="y")
    finish(fig, "18_storm_index")


def f19_capacity_explains():
    t = sm.load("stress_explained.csv")
    gain = (t["r2_with"] - t["r2_without"]) * 100
    assert gain.iloc[0] > 5 and gain.iloc[1:].abs().max() < 0.5, "the title no longer matches the numbers"
    fig = frame("Can stress be explained",
                [("Data center capacity", ORANGE_DARK), (" adds nothing once a simple time trend is included", None)],
                "How much of the day-to-day variation in Dominion's stress index a statistical model explains, without and with data center\n"
                f"capacity. Capacity is known only once a year and rises almost in step with time (correlation {t['trend_correlation'].iloc[0]:.2f}), so the two can't be told apart.",
                STRESS_SOURCE.replace("The team's Grid Stress Index", "The team's regressions on the Grid Stress Index"), ORANGE_DARK, height=5.3)
    ax = fig.add_axes([0.085, 0.16, 0.875, 0.47])
    ax.set_xlim(-0.6, len(t) - 0.4)
    ax.set_ylim(0, 72)
    labels = ["Weather and\ncalendar only", "Adding a\ntime trend", "Adding\nelectricity demand"]
    for x, row in t.iterrows():
        without, with_dc = row["r2_without"] * 100, row["r2_with"] * 100
        common.rounded_bar(ax, x - 0.2, without, 0.36, GRAY, radius_px=5)
        common.rounded_bar(ax, x + 0.2, with_dc, 0.36, ORANGE, radius_px=5)
        ax.text(x - 0.2, without + 1.2, f"{without:.0f}%", fontsize=10.5, color=common.INK2, ha="center", va="bottom")
        ax.text(x + 0.2, with_dc + 1.2, f"{with_dc:.0f}%", fontsize=10.5, color=common.INK2, ha="center", va="bottom")
        first = x == 0
        ax.text(x, max(without, with_dc) + 8.5, f"+{gain[x]:.1f} points" if gain[x] >= 0.05 else "no gain", fontsize=15 if first else 13, fontweight="bold",
                color=ORANGE_DARK, ha="center", va="bottom")
    ax.legend(handles=[Patch(fc=GRAY, label="Without data center capacity"), Patch(fc=ORANGE, label="With data center capacity")],
              loc="lower left", bbox_to_anchor=(-0.01, 1.01), ncol=2, frameon=False, fontsize=9.5, handlelength=1.1, handleheight=1.0,
              columnspacing=1.8, borderaxespad=0)
    ax.set_xticks(range(len(t)), labels)
    ax.tick_params(axis="x", length=0, labelsize=10)
    ax.set_yticks(range(0, 61, 20), [f"{v}%" for v in range(0, 61, 20)])
    ax.set_ylabel("Variation in stress explained")
    ax.grid(axis="y")
    finish(fig, "19_capacity_explains")


def f20_model_scores():
    s = sm.load("stress_model_scores.csv").set_index("model")
    rows = [("Reference", "Guessing at the\nusual rate", GRAY, GRAY_DARK), ("LR baseline", "Forecast from yesterday's\ngrid and weather", RED, RED_DARK),
            ("LR extended", "The same forecast plus\ndata center capacity", ORANGE, ORANGE_DARK)]
    ratio = s.loc["LR baseline", "average_precision"] / s.loc["Reference", "average_precision"]
    info = s.iloc[0]
    chance = info["test_high"] ** 2 / info["test_days"]
    assert ratio > 6 and abs(s.loc["LR extended", "average_precision"] - s.loc["LR baseline", "average_precision"]) < 0.005, "the title no longer matches the numbers"
    fig = frame("Can stress be predicted",
                [("The forecast", RED_DARK), (" beats guessing by a wide margin; ", None), ("data center capacity", ORANGE_DARK), (" adds nothing to it", None)],
                f"How well each approach picks out the next day's high-stress days in {LAST}, after learning from {common.BASE[0]}–{common.BASE[1]}. Thin lines show the\n"
                f"95% range: the test year has only {info['test_high']:.0f} such days. Of the {info['test_high']:.0f} days the forecast rated most likely, "
                f"{s.loc['LR baseline', 'caught_in_top']:.0f} were high-stress; chance\nwould find about {chance:.0f}. Capacity is a single number for all of {LAST}, so it cannot reorder the days.",
                MODEL_SOURCE, RED_DARK, height=5.7)
    ax = fig.add_axes([0.085, 0.15, 0.875, 0.52])
    ax.set_xlim(-0.6, len(rows) - 0.4)
    ax.set_ylim(0, 0.9)
    for x, (key, _, color, dark) in enumerate(rows):
        v, low, high = s.loc[key, ["average_precision", "ap_low", "ap_high"]]
        common.rounded_bar(ax, x, v, 0.5, color, radius_px=6)
        ax.plot([x, x], [low, high], color=common.INK, lw=1.3, zorder=5)
        for edge in (low, high):
            ax.plot([x - 0.045, x + 0.045], [edge, edge], color=common.INK, lw=1.3, zorder=5)
        ax.text(x + 0.31, v, f"{v:.2f}", fontsize=15, fontweight="bold", color=dark, ha="left", va="center")
    hero(ax, 0.035, 0.66, f"{ratio:.1f}×", "the forecast's score\ncompared with guessing", RED_DARK, size=30, transform=ax.transAxes)
    ax.set_xticks(range(len(rows)), [label for _, label, _, _ in rows])
    ax.tick_params(axis="x", length=0, labelsize=10)
    ax.set_yticks(np.arange(0, 0.81, 0.2))
    ax.set_ylabel("Average precision (0 to 1, higher is better)")
    ax.grid(axis="y")
    finish(fig, "20_model_scores")


def f21_forecast_2024():
    days = sm.load("stress_forecast_2024.csv", parse_dates=["date_ept"])
    days["p"] = days["p_baseline"] * 100
    actual = days[days["high_stress"] == 1]
    flagged = int((actual["p"] >= 50).sum())
    in_july = int(((actual["p"] >= 50) & (actual["date_ept"].dt.month == 7)).sum())
    false_alarms = int(((days["p"] >= 50) & (days["high_stress"] == 0)).sum())
    assert in_july > flagged / 2, "the title no longer matches the numbers"
    fig = frame("Can stress be predicted",
                [("The forecast", RED_DARK), (f" flagged {flagged} of {LAST}'s {len(actual)} high-stress days in advance, most of them in July", None)],
                f"The chance the forecast gave each {LAST} day, one day ahead, of being a high-stress day. Dots mark the {len(actual)} days that were.\n"
                f"A dot above the 50% line was flagged in advance; a dot below it was missed. {false_alarms} other days crossed 50% without being high-stress.",
                MODEL_SOURCE, RED_DARK, height=5.2)
    ax = fig.add_axes([0.085, 0.11, 0.875, 0.55])
    ax.fill_between(days["date_ept"], days["p"], color=RED, alpha=0.13, lw=0)
    ax.plot(days["date_ept"], days["p"], color=RED, lw=1.3, zorder=3)
    ax.axhline(50, color=common.INK, lw=1.1, ls=(0, (4, 3)), zorder=2)
    ax.text(pd.Timestamp(f"{LAST}-04-15"), 52.5, "flagged above this line", fontsize=9, color=common.INK, ha="center", va="bottom")
    ax.plot(actual["date_ept"], actual["p"], "o", ms=6, color=common.INK, mec=common.SURFACE, mew=1.1, zorder=5, label="A day that turned out to be high-stress")
    ax.legend(loc="upper left", bbox_to_anchor=(0.17, 0.99), frameon=False, fontsize=9.5, handletextpad=0.3, borderaxespad=0)
    ax.set_xlim(pd.Timestamp(f"{LAST}-01-01"), pd.Timestamp(f"{LAST}-12-31"))
    ax.set_ylim(0, 105)
    ax.set_yticks(range(0, 101, 25), [f"{v}%" for v in range(0, 101, 25)])
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.tick_params(axis="x", labelsize=9.5)
    ax.set_ylabel("Forecast chance of a high-stress day")
    ax.grid(axis="y")
    finish(fig, "21_forecast_2024")


FIGURES = {"00": f00_at_a_glance, "01": f01_map, "02": f02_share_of_growth, "03": f03_every_zone, "04": f04_by_hour, "05": f05_added_load,
           "06": f06_virginia_capacity, "07": f07_northern_virginia, "08": f08_same_weather, "09": f09_what_else_changed,
           "10": f10_per_resident, "11": f11_high_demand_days, "12": f12_price_spikes, "13": f13_winter_storm,
           "14": f14_wholesale_prices, "15": f15_capacity_costs, "16": f16_stress_days, "17": f17_stress_parts, "18": f18_storm_index,
           "19": f19_capacity_explains, "20": f20_model_scores, "21": f21_forecast_2024}

if __name__ == "__main__":
    for key in sys.argv[1:] or FIGURES:
        FIGURES[key]()
