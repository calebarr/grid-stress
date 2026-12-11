"""Shared pieces for the figures: the look, the drawing helpers, and the loaders for the team's merged tables."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from matplotlib import patheffects
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath

import paths
from zone_outlines import MAP_CRS

DPI = 200

# Neutral colors, used the same way in every figure. The four colors that carry meaning are in make_figures.py.
SURFACE, INK, INK2 = "#fcfcfb", "#0b0b0b", "#52514e"
GRID, AXIS, LAND = "#e1e0d9", "#c3c2b7", "#ebe9e2"
BLUE_RAMP = ["#cde2fb", "#b7d3f6", "#9ec5f4", "#86b6ef", "#6da7ec", "#5598e7", "#3987e5",
             "#2a78d6", "#256abf", "#1c5cab", "#184f95", "#104281", "#0d366b"]   # steps 100..700
GROWTH_CLASSES = [(-np.inf, 0, "#d2d0c5", "Fell or flat"), (0, 5, BLUE_RAMP[1], "Up 0–5%"),
                  (5, 15, BLUE_RAMP[5], "Up 5–15%"), (15, np.inf, BLUE_RAMP[10], "Up more than 15%")]

plt.rcParams.update({
    "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 9,
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.labelcolor": INK2, "axes.labelsize": 9, "axes.axisbelow": True,
    "xtick.color": AXIS, "ytick.color": AXIS, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "ytick.major.size": 0, "xtick.major.size": 3,
    "grid.color": GRID, "grid.linewidth": 0.8, "legend.frameon": False, "legend.fontsize": 8.5,
})

YEARS = [2020, 2021, 2022, 2023, 2024]
BASE = ("2020", "2023")          # years that set the "top 5% of days" levels
YEAR_COLOR = dict(zip(YEARS, [BLUE_RAMP[i] for i in (3, 5, 7, 9, 12)]))   # light to dark by year
PANELS = [("DOM", "Dominion (Virginia), the data center hub"), ("PE", "PECO (Philadelphia), a comparison zone")]
SPIKE = 200          # a "price spike" is any hour above this many dollars per MWh
STORM = ("2022-12-23", "2022-12-26")
USUAL = ("2022-12-01", "2022-12-20")   # the "usual level" the storm is compared with
ZONE_NAMES = {
    "DOM": "Dominion (Virginia)", "EKPC": "East Kentucky", "AEP": "AEP (Ohio, West Virginia)", "ATSI": "FirstEnergy (Ohio)",
    "DUQ": "Duquesne (Pittsburgh)", "RECO": "Rockland (New Jersey)", "AE": "Atlantic City", "DAY": "Dayton",
    "PS": "PSE&G (New Jersey)", "DPL": "Delmarva", "JC": "Jersey Central", "AP": "Allegheny Power", "BC": "Baltimore",
    "DEOK": "Duke (Cincinnati)", "PL": "PPL (Pennsylvania)", "PEP": "Pepco (Washington)", "CE": "ComEd (Chicago)",
    "PN": "Penelec (Pennsylvania)", "PE": "PECO (Philadelphia)", "ME": "Met-Ed (Pennsylvania)",
}
_cache = {}


# ---------------------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------------------
def finish(fig, name, folder=None):
    folder = folder or paths.FIGURES
    folder.mkdir(parents=True, exist_ok=True)
    fig.savefig(folder / f"{name}.png", dpi=DPI)
    plt.close(fig)
    print("wrote", folder / f"{name}.png")


def halo(color=SURFACE, width=2.5):
    return [patheffects.withStroke(linewidth=width, foreground=color)]


def rounded_bar(ax, x, height, width, color, radius_px=8):
    """A bar with a rounded data end and a square base. Call after the axis limits are set."""
    box = ax.get_window_extent()
    rx = radius_px * (ax.get_xlim()[1] - ax.get_xlim()[0]) / box.width
    ry = min(radius_px * (ax.get_ylim()[1] - ax.get_ylim()[0]) / box.height, height)
    left, right = x - width / 2, x + width / 2
    outline = MplPath(
        [(left, 0), (left, height - ry), (left, height), (left + rx, height), (right - rx, height),
         (right, height), (right, height - ry), (right, 0), (left, 0)],
        [MplPath.MOVETO, MplPath.LINETO, MplPath.CURVE3, MplPath.CURVE3, MplPath.LINETO,
         MplPath.CURVE3, MplPath.CURVE3, MplPath.LINETO, MplPath.CLOSEPOLY])
    ax.add_patch(PathPatch(outline, fc=color, ec="none", zorder=3))


def rounded_barh(ax, y, width, height, color, radius_px=5):
    """A horizontal bar with a rounded data end and a square base. Call after the axis limits are set."""
    box = ax.get_window_extent()
    rx = min(radius_px * (ax.get_xlim()[1] - ax.get_xlim()[0]) / box.width, abs(width))
    ry = radius_px * abs(ax.get_ylim()[1] - ax.get_ylim()[0]) / box.height
    bottom, top = y - height / 2, y + height / 2
    outline = MplPath(
        [(0, bottom), (width - rx, bottom), (width, bottom), (width, bottom + ry), (width, top - ry),
         (width, top), (width - rx, top), (0, top), (0, bottom)],
        [MplPath.MOVETO, MplPath.LINETO, MplPath.CURVE3, MplPath.CURVE3, MplPath.LINETO,
         MplPath.CURVE3, MplPath.CURVE3, MplPath.LINETO, MplPath.CLOSEPOLY])
    ax.add_patch(PathPatch(outline, fc=color, ec="none", zorder=3))


def largest_piece(shape):
    return max(getattr(shape, "geoms", [shape]), key=lambda piece: piece.area)


def label_spot(piece, dots, width, height, clearance, inside=1.0):
    """The most central point of a zone piece where a label of this size (in metres) covers no dot.

    "Most central" means farthest from the piece's edge. `inside` is the share of the label that
    must lie within the piece; small or ragged zones need less than 1. Returns None if nothing fits.
    """
    from shapely import box, prepare
    from shapely.geometry import Point

    edge = piece.boundary
    prepare(piece)
    x0, y0, x1, y1 = piece.bounds
    best, best_depth = None, 0
    for x in np.arange(x0 + width / 2, x1 - width / 2, 5e3):
        for y in np.arange(y0 + height / 2, y1 - height / 2, 5e3):
            label = box(x - width / 2, y - height / 2, x + width / 2, y + height / 2)
            if label.buffer(clearance).intersects(dots):
                continue
            fits = piece.contains(label) if inside >= 1 else piece.intersection(label).area >= inside * label.area
            depth = edge.distance(Point(x, y)) if fits and piece.contains(Point(x, y)) else 0
            if depth > best_depth:
                best, best_depth = (x, y), depth
    return best


def minus(text):
    return text.replace("-", "−")


def times(ratio):
    """A ratio in words: 1.4 times, 3.5 times, 6 times, 68 times. Never rounded up to the next whole number."""
    if ratio >= 10:
        return f"{int(ratio)} times"
    return f"{ratio:.1f} times".replace(".0 ", " ") if ratio < 5 else f"{int(ratio)} times"


# ---------------------------------------------------------------------------------------
# Data
# ---------------------------------------------------------------------------------------
def fetch_boundaries():
    """State and county outlines for the maps (U.S. Census cartographic boundary files), downloaded once."""
    files = {
        "cb_2023_us_state_20m.zip": "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_state_20m.zip",
        "cb_2023_us_county_5m.zip": "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_5m.zip",
    }
    paths.PUBLIC.mkdir(parents=True, exist_ok=True)
    for name, url in files.items():
        if not (paths.PUBLIC / name).exists():
            r = requests.get(url, timeout=180)
            r.raise_for_status()
            (paths.PUBLIC / name).write_bytes(r.content)


def dc_load_gw(zone="DOM"):
    """PJM-reported data center load at the July peak, in GW by year (see reference/README.md for the source)."""
    e = pd.read_csv(paths.REFERENCE / "pjm_data_center_load.csv")
    return e[e["zone"] == zone].set_index("year")["value_mw"].sort_index() / 1000


def daily(zone=None):
    """The team's zone-by-day table. With a zone, that zone's rows indexed by date."""
    if "daily" not in _cache:
        cols = ["zone", "date_ept", "mean_load_mw", "peak_load_mw", "max_abs_congestion_price_rt",
                "forced_outages_mw_d0", "tmean_proxy_f", "tmin_f"]
        _cache["daily"] = pd.read_csv(paths.need(paths.DAILY), usecols=cols, parse_dates=["date_ept"])
    d = _cache["daily"]
    return d if zone is None else d[d["zone"] == zone].set_index("date_ept").sort_index()


def hourly(zone):
    """One zone's hourly demand (GW) and real-time price, indexed by Eastern local time."""
    if "hourly" not in _cache:
        h = pd.read_csv(paths.need(paths.HOURLY), usecols=["timestamp_utc", "zone", "load_mw", "total_lmp_rt"])
        h = h[h["zone"].isin([z for z, _ in PANELS])].copy()
        h["local"] = pd.to_datetime(h["timestamp_utc"], utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
        h["gw"] = h["load_mw"] / 1000
        _cache["hourly"] = h
    h = _cache["hourly"]
    return h[h["zone"] == zone].set_index("local").sort_index()


def top5_level(series):
    """The level only the top 5% of days reached in the base years."""
    return series[BASE[0]:BASE[1]].quantile(0.95)


def zone_growth():
    """Change in average demand by zone, first year to last, in percent."""
    d = daily()
    mean = d.groupby(["zone", d["date_ept"].dt.year])["mean_load_mw"].mean().unstack(1)
    return (mean[YEARS[-1]] / mean[YEARS[0]] - 1) * 100


def high_demand_days(zone):
    """Days per year above the zone's own high-demand level."""
    peak = daily(zone)["peak_load_mw"]
    return (peak > top5_level(peak)).groupby(peak.index.year).sum()


def demand_by_temperature(zone):
    """One smoothed curve per year: typical daily peak demand (2020 average = 100) at each temperature.

    Each curve covers only the temperatures that year actually had (its 2nd to 98th percentile).
    """
    from statsmodels.nonparametric.smoothers_lowess import lowess

    d = daily(zone)[["peak_load_mw", "tmean_proxy_f"]].dropna()
    d["index"] = d["peak_load_mw"] / d.loc["2020", "peak_load_mw"].mean() * 100
    grid = np.arange(15, 92)
    curves = {}
    for year in YEARS:
        y = d.loc[str(year)]
        lo, hi = y["tmean_proxy_f"].quantile([0.02, 0.98])
        xs = grid[(grid >= lo) & (grid <= hi)]
        curves[year] = pd.Series(lowess(y["index"], y["tmean_proxy_f"], frac=0.45, xvals=xs), index=xs)
    return curves


def storm_numbers():
    """Demand, forced outages and price in Dominion's zone: the usual level against Winter Storm Elliott's peak."""
    h, d = hourly("DOM"), daily("DOM")
    outages = d["forced_outages_mw_d0"] / 1000
    return {
        "demand": (h[USUAL[0]:USUAL[1]]["gw"].resample("D").max().median(), h[STORM[0]:STORM[1]]["gw"].max()),
        "outages": (outages[USUAL[0]:USUAL[1]].median(), outages[STORM[0]:STORM[1]].max()),
        "price": (h[USUAL[0]:USUAL[1]]["total_lmp_rt"].median(), h[STORM[0]:STORM[1]]["total_lmp_rt"].max()),
    }


def operating_sites(zones):
    """Operating data centers from the team's national list that fall inside a PJM zone.

    Campuses are skipped because their buildings are listed separately.
    """
    import geopandas as gpd

    s = pd.read_csv(paths.need(paths.SITES_US), low_memory=False)
    s = s[(s["stage"] == "Operational") & s["listing_type"].isin(["Facility", "Multi-Tenant Building"]) & s["latitude"].notna()]
    points = gpd.GeoDataFrame(s[["name", "state"]], geometry=gpd.points_from_xy(s["longitude"], s["latitude"]), crs=4326).to_crs(MAP_CRS)
    return gpd.sjoin(points, zones[["zone", "geometry"]], predicate="within").drop(columns="index_right")


def virginia_sites(through=2025):
    """Operating Virginia data centers with a known opening year and capacity, from the team's Virginia list."""
    s = pd.read_csv(paths.need(paths.SITES_VIRGINIA))
    s = s[(s["status"] == "Operating") & s["operating_year"].notna() & s["total_facility_capacity_mw"].notna()].copy()
    s["year"] = s["operating_year"].astype(int)
    return s[s["year"] <= through]
