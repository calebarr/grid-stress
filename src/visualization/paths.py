"""Where the figure code finds its inputs and writes its outputs.

Every location is relative to the repo. The two folders that hold the team's shared data can be pointed somewhere
else in .env (see .env.example), for example at the shared Google Drive folder, so the files need not be copied.
"""
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]

try:
    from dotenv import load_dotenv

    load_dotenv(REPO / ".env")
except ImportError:              # .env is optional; without python-dotenv the default folders below are used
    pass


def _folder(variable, default):
    value = os.getenv(variable)
    return Path(value).expanduser() if value else default


PROCESSED = _folder("GRID_STRESS_PROCESSED_DIR", REPO / "data" / "processed")                # the two merged tables
DATACENTER = _folder("GRID_STRESS_DATACENTER_DIR", REPO / "data" / "raw" / "datacenter")     # the two data center lists
PUBLIC = REPO / "data" / "raw" / "public"                  # public files the scripts download once (U.S. Census)
INTERIM = REPO / "data" / "interim" / "visualization"      # small tables the scripts build on the way
FIGURES = REPO / "reports" / "figures"
REFERENCE = HERE / "reference"                             # small reference tables kept in the repo

DAILY = PROCESSED / "pjm_weather_datacenter_daily_2020_2024.csv"
HOURLY = PROCESSED / "pjm_weather_datacenter_hourly_2020_2024.csv"
SITES_VIRGINIA = DATACENTER / "cleanview-sample-virginia-data-centers.csv"
SITES_US = DATACENTER / "datacentermap.csv"


def need(path):
    """The path, or a message that says which input is missing and where it is expected."""
    if not Path(path).exists():
        raise SystemExit(f"Missing input file: {path}\nSee docs/weather_and_figures.md for where each input goes.")
    return path
