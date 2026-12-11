"""Download raw weather data for the 20 PJM zones (no API keys needed).

Hourly airport observations come from the Iowa Environmental Mesonet (IEM) ASOS archive,
which stores every routine airport weather report (METAR):
    https://mesonet.agron.iastate.edu/request/download.phtml
Daily precipitation, snowfall, snow depth and high/low temperatures come from NOAA's
GHCN-Daily, through the NCEI Access Data Service:
    https://www.ncei.noaa.gov/access/services/data/v1

Usage, from the repo root:
    python src/weather/download.py --start 2020-01-01 --end 2025-01-01
Raw files go to data/raw/weather/, which is not committed. Files that already exist are skipped,
so the script can be re-run after an interruption. The full download takes about 30 minutes.
"""
import argparse
import time
from pathlib import Path

import pandas as pd
import requests

HERE = Path(__file__).resolve().parent
RAW = HERE.parents[1] / "data" / "raw" / "weather"

IEM_URL = "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py"
IEM_FIELDS = [
    "tmpf", "dwpf", "relh", "feel",              # temperature, dewpoint (F), humidity (%), feels-like (F)
    "drct", "sknt", "gust",                      # wind direction (deg), speed and gust (knots)
    "vsby", "alti", "mslp",                      # visibility (mi), altimeter (inHg), sea-level pressure (mb)
    "skyc1", "skyc2", "skyc3", "skyc4",          # cloud cover by layer (CLR/FEW/SCT/BKN/OVC/VV)
    "skyl1", "skyl2", "skyl3", "skyl4",          # cloud layer heights (ft)
    "wxcodes",                                   # present weather codes, e.g. "-RA BR", "+SN"
    "p01i",                                      # precipitation in the past hour (in, liquid equivalent)
    "ice_accretion_1hr",                         # ice from freezing rain in the past hour (in)
]
NCEI_URL = "https://www.ncei.noaa.gov/access/services/data/v1"
NCEI_TYPES = "PRCP,SNOW,SNWD,TMAX,TMIN"


def get(url, params, out, tries=4):
    """GET url and save the body to out, retrying on network errors and 5xx responses."""
    for attempt in range(tries):
        try:
            r = requests.get(url, params=params, timeout=300)
            if r.status_code < 500:
                r.raise_for_status()
                out.write_bytes(r.content)
                return
        except requests.ConnectionError:
            pass
        except requests.Timeout:
            pass
        time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"giving up on {url} -> {out.name}")


def download_hourly(station, start, end):
    """One file per station-year of routine (hourly) reports, times in UTC."""
    for year in range(start.year, end.year + 1):
        out = RAW / "iem_asos" / f"{station}_{year}.csv"
        if out.exists():
            continue
        s, e = max(start, pd.Timestamp(year, 1, 1)), min(end, pd.Timestamp(year + 1, 1, 1))
        params = {
            "station": station, "data": IEM_FIELDS, "tz": "Etc/UTC", "format": "onlycomma",
            "latlon": "no", "elev": "no", "missing": "M", "trace": "T", "direct": "no",
            "report_type": "3",   # routine hourly reports only (no specials)
            "year1": s.year, "month1": s.month, "day1": s.day,
            "year2": e.year, "month2": e.month, "day2": e.day,
        }
        out.parent.mkdir(parents=True, exist_ok=True)
        get(IEM_URL, params, out)
        print(f"  {out.name}: {out.stat().st_size / 1e6:.1f} MB")
        time.sleep(2)   # be gentle with IEM's free service


def download_daily(ghcn_id, start, end):
    out = RAW / "ghcn_daily" / f"{ghcn_id}.csv"
    if out.exists():
        return
    params = {
        "dataset": "daily-summaries", "stations": ghcn_id, "dataTypes": NCEI_TYPES,
        "startDate": f"{start:%Y-%m-%d}", "endDate": f"{end:%Y-%m-%d}",
        "units": "standard", "format": "csv", "includeStationName": "true",
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    get(NCEI_URL, params, out)
    print(f"  {out.name}: {out.stat().st_size / 1e3:.0f} KB")
    time.sleep(2)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--start", default="2020-01-01")
    ap.add_argument("--end", default="2025-01-01", help="exclusive for hourly data, inclusive for daily")
    args = ap.parse_args()
    start, end = pd.Timestamp(args.start), pd.Timestamp(args.end)

    stations = pd.read_csv(HERE / "stations.csv").drop_duplicates("station")
    for row in stations.itertuples():
        print(f"{row.station} ({row.station_name})")
        download_hourly(row.station, start, end)
        download_daily(row.ghcn_id, start, end)
        if row.snow_ghcn_id != row.ghcn_id:   # airports with no snowfall observer use a nearby station
            download_daily(row.snow_ghcn_id, start, end)


if __name__ == "__main__":
    main()
