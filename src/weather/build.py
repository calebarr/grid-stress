"""Build tidy weather tables from the raw downloads in data/raw/weather/ (run download.py first).

Outputs, in data/interim/weather/ (not committed):
    weather_daily.csv                 one row per zone, station and day; the table the merge step uses
    weather_hourly.parquet            one row per zone, station and UTC hour
    coverage_by_station_year.csv      share of hours/days with data, for checking gaps
Column definitions are in docs/weather_and_figures.md.

Usage, from the repo root:
    python src/weather/build.py
"""
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
RAW = REPO / "data" / "raw" / "weather"
OUT = REPO / "data" / "interim" / "weather"

KNOTS_TO_MPH = 1.15078

# Cloud cover codes, least to most covered. VV ("vertical visibility") means fog, snow or
# haze hides the sky. ASOS "CLR" means no clouds below 12,000 ft.
SKY_RANK = {"CLR": 0, "SKC": 0, "NSC": 0, "NCD": 0, "FEW": 1, "SCT": 2, "BKN": 3, "OVC": 4, "VV": 5}
SKY_NAME = {0: "clear", 1: "few clouds", 2: "partly cloudy", 3: "mostly cloudy", 4: "overcast", 5: "sky obscured"}

# METAR present-weather patterns. (?<!FZ) keeps freezing rain/drizzle out of plain rain/drizzle.
WX_PATTERNS = {
    "is_thunder": r"TS",
    "is_freezing_rain": r"FZ(RA|DZ)",
    "is_snow": r"SN|SG",
    "is_ice_pellets": r"PL",
    "is_rain": r"(?<!FZ)RA",
    "is_drizzle": r"(?<!FZ)DZ",
    "is_fog_mist": r"FG|BR",
}
PRECIP = re.compile(r"RA|DZ|SN|SG|PL|GS|GR|UP")


def at_station(token):
    """Vicinity (VC) and blowing/drifting (BL, DR) codes describe weather near, not at, the airport."""
    core = token.lstrip("+-")
    return not core.startswith(("VC", "BL", "DR"))


def is_precip_token(token):
    return bool(PRECIP.search(token.lstrip("+-")))


def weather_flags(codes):
    """Yes/no flags, precipitation intensity and one plain-English condition per report."""
    tokens = codes.fillna("").str.split().map(lambda ts: [t for t in ts if at_station(t)])
    flags = pd.DataFrame({name: tokens.map(lambda ts, rx=re.compile(p): any(rx.search(t) for t in ts))
                          for name, p in WX_PATTERNS.items()})

    def intensity(ts):
        precip = [t for t in ts if is_precip_token(t)]
        if not precip:
            return None
        if any(t.startswith("+") for t in precip):
            return "heavy"
        if all(t.startswith("-") for t in precip):
            return "light"
        return "moderate"

    flags["precip_intensity"] = tokens.map(intensity)
    return flags


def condition(row):
    """One label per hour: the most notable weather, else the cloud cover."""
    word = {"light": "light ", "heavy": "heavy ", "moderate": ""}.get(row.precip_intensity, "")
    if row.is_thunder:
        return "thunderstorm"
    if row.is_freezing_rain:
        return word + "freezing rain"
    if row.is_snow and (row.is_rain or row.is_drizzle):
        return word + "rain and snow"
    if row.is_snow:
        return word + "snow"
    if row.is_ice_pellets:
        return word + "ice pellets"
    if row.is_rain:
        return word + "rain"
    if row.is_drizzle:
        return word + "drizzle"
    # UP (sensor can't tell the type), hail, or measurable precipitation with no type code at
    # all: automated sensors sometimes report heavy snow as freezing fog.
    if pd.notna(row.precip_intensity) or row.precip_in > 0:
        return word + "precipitation, type unknown"
    if row.is_fog_mist:
        return "fog or mist"
    return row.cloud_cover


def build_station_hourly(station):
    files = sorted((RAW / "iem_asos").glob(f"{station}_*.csv"))
    df = pd.concat([pd.read_csv(f, na_values=["M"], keep_default_na=False, dtype={"p01i": str, "wxcodes": str})
                    for f in files], ignore_index=True)
    df["valid"] = pd.to_datetime(df["valid"], utc=True)

    # Routine reports come in at about :52 and describe the hour ending then, so round to the
    # nearest hour (12:52 -> 13:00). If two reports land in one hour, keep the closer one.
    df["utc_hour"] = df["valid"].dt.round("h")
    df["offset"] = (df["valid"] - df["utc_hour"]).abs()
    df = df.sort_values(["utc_hour", "offset"]).drop_duplicates("utc_hour", keep="first")

    sky = df[["skyc1", "skyc2", "skyc3", "skyc4"]].apply(lambda col: col.map(SKY_RANK)).max(axis=1)
    out = pd.DataFrame({
        "utc_hour": df["utc_hour"],
        "temp_f": df["tmpf"],
        "dewpoint_f": df["dwpf"],
        "rel_humidity_pct": df["relh"],
        "feels_like_f": df["feel"],
        "wind_dir_deg": df["drct"],
        "wind_speed_mph": df["sknt"] * KNOTS_TO_MPH,
        "wind_gust_mph": df["gust"] * KNOTS_TO_MPH,
        "visibility_mi": df["vsby"],
        "altimeter_inhg": df["alti"],
        "sea_level_pressure_mb": df["mslp"],
        "cloud_cover": sky.map(SKY_NAME),
        "precip_in": pd.to_numeric(df["p01i"].replace("T", "0"), errors="coerce"),
        "precip_trace": df["p01i"].eq("T"),
        "ice_accretion_in": df["ice_accretion_1hr"],
        "wx_codes": df["wxcodes"],
    }).reset_index(drop=True)
    out = pd.concat([out, weather_flags(out["wx_codes"]).reset_index(drop=True)], axis=1)
    out["condition"] = out.apply(condition, axis=1)
    out["observed"] = True
    return out


def build_hourly(stations):
    frames = []
    for station in stations["station"].unique():
        s = build_station_hourly(station)
        s.insert(0, "station", station)
        frames.append(s)
    obs = pd.concat(frames, ignore_index=True)

    # A full hourly grid per station, so missing hours show up as rows with observed = False.
    hours = pd.date_range(obs["utc_hour"].min().floor("D"), obs["utc_hour"].max(), freq="h")
    grid = pd.MultiIndex.from_product([obs["station"].unique(), hours], names=["station", "utc_hour"]).to_frame(index=False)
    hourly = grid.merge(obs, on=["station", "utc_hour"], how="left")
    hourly["observed"] = hourly["observed"].fillna(False).astype(bool)

    hourly = stations[["zone", "station", "station_name", "primary"]].merge(hourly, on="station")
    hourly["primary"] = hourly["primary"].astype(bool)
    flag_cols = list(WX_PATTERNS) + ["precip_trace"]
    hourly[flag_cols] = hourly[flag_cols].astype("boolean")
    hourly.loc[~hourly["observed"], flag_cols] = pd.NA
    for col in ["zone", "station", "station_name", "cloud_cover", "precip_intensity", "condition"]:
        hourly[col] = hourly[col].astype("category")
    return hourly.sort_values(["zone", "station", "utc_hour"]).reset_index(drop=True)


def read_daily(ghcn_id):
    d = pd.read_csv(RAW / "ghcn_daily" / f"{ghcn_id}.csv", dtype=str)
    out = pd.DataFrame({"date": pd.to_datetime(d["DATE"])})
    for name, col in [("precip_in", "PRCP"), ("snowfall_in", "SNOW"), ("snow_depth_in", "SNWD"),
                      ("tmax_f", "TMAX"), ("tmin_f", "TMIN")]:
        out[name] = pd.to_numeric(d[col], errors="coerce") if col in d else pd.NA
    return out


def build_daily(stations):
    """Precipitation and temperatures from the airport; snowfall and snow depth from snow_ghcn_id,
    which is the airport itself except where the airport has no snowfall observer."""
    snow_cols = ["snowfall_in", "snow_depth_in"]
    frames = []
    for row in stations.drop_duplicates("station").itertuples():
        airport = read_daily(row.ghcn_id)
        if row.snow_ghcn_id != row.ghcn_id:
            snow = read_daily(row.snow_ghcn_id)[["date"] + snow_cols]
            airport = airport.drop(columns=snow_cols).merge(snow, on="date", how="outer")
        airport.insert(0, "station", row.station)
        frames.append(airport)
    daily = stations[["zone", "station", "ghcn_id", "snow_ghcn_id", "station_name", "primary"]].merge(
        pd.concat(frames, ignore_index=True), on="station")
    daily["primary"] = daily["primary"].astype(bool)
    return daily.sort_values(["zone", "station", "date"]).reset_index(drop=True)


def coverage(hourly, daily):
    h = hourly.drop_duplicates(["station", "utc_hour"]).assign(year=lambda x: x["utc_hour"].dt.year)
    hc = h.groupby(["station", "year"]).agg(
        hours=("utc_hour", "size"),
        observed_pct=("observed", "mean"),
        temp_pct=("temp_f", lambda s: s.notna().mean()),
        precip_pct=("precip_in", lambda s: s.notna().mean()),
        cloud_pct=("cloud_cover", lambda s: s.notna().mean()),
    )
    d = daily.drop_duplicates(["station", "date"]).assign(year=lambda x: x["date"].dt.year)
    dc = d.groupby(["station", "year"]).agg(
        days=("date", "size"),
        snowfall_days_pct=("snowfall_in", lambda s: s.notna().mean()),
        snow_depth_days_pct=("snow_depth_in", lambda s: s.notna().mean()),
    )
    cov = hc.join(dc, how="outer")
    pct = [c for c in cov.columns if c.endswith("_pct")]
    cov[pct] = (cov[pct] * 100).round(1)
    return cov.reset_index()


def main():
    stations = pd.read_csv(HERE / "stations.csv")
    hourly = build_hourly(stations)
    daily = build_daily(stations)
    OUT.mkdir(parents=True, exist_ok=True)
    hourly.to_parquet(OUT / "weather_hourly.parquet", index=False)
    daily.to_csv(OUT / "weather_daily.csv", index=False)
    cov = coverage(hourly, daily)
    cov.to_csv(OUT / "coverage_by_station_year.csv", index=False)

    print(f"weather_hourly.parquet: {len(hourly):,} rows, {hourly['utc_hour'].min()} to {hourly['utc_hour'].max()}")
    print(f"weather_daily.csv: {len(daily):,} rows, {daily['date'].min():%Y-%m-%d} to {daily['date'].max():%Y-%m-%d}")
    print(cov.groupby("station")[[c for c in cov.columns if c.endswith("_pct")]].min().to_string())


if __name__ == "__main__":
    main()
