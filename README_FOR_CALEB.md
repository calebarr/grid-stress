# README for Caleb: what this branch adds and changes

Branch `matthew-weather-visualizations`, built on `main` at `9271e4f`. It holds my part of the project: the
historical weather data and the report figures. Nothing from `main` was removed or moved.

## 1. Existing files I changed (two)

| File | What changed |
|---|---|
| `README.md` | Filled in section **4. Historical Weather Data**: the five blank fields and the description placeholder. No other part of the README was touched. The section is copied in full in part 3 below |
| `.env.example` | Added two lines, `GRID_STRESS_PROCESSED_DIR` and `GRID_STRESS_DATACENTER_DIR`, so the figure code can read the merged tables and data center lists from the shared drive folder, the same way `GRID_STRESS_RAW_DIR` works for the PJM pipeline |

I left `requirements.txt` alone because `veraswnoh-integration` already edits it. My libraries are in a separate file
(part 2).

## 2. Files I added

| Where | What | Purpose |
|---|---|---|
| `src/weather/` | `download.py`, `build.py`, `stations.csv` | Downloads the weather observations from NOAA and builds `weather_daily.csv`, the table the integration step uses |
| `src/visualization/` | `make_figures.py`, `common.py`, `paths.py`, `stress_model.py`, `zone_population.py`, `zone_outlines.py` | Draws the report figures from the two merged tables and the two data center lists |
| `src/visualization/reference/` | Four small tables and a `README.md` giving their sources | Public numbers and map outlines the figures need that are not in the shared drive |
| `reports/figures/` | 22 PNG files, `00_at_a_glance.png` to `21_forecast_2024.png` | The figures themselves, ready for the report |
| `docs/` | `weather_and_figures.md` | Full step-by-step instructions, column definitions and notes for both pieces of code |
| repo root | `requirements-weather-visualization.txt` | Only the libraries my code needs. Beyond `requirements.txt` it adds `geopandas` and `pyarrow` |
| repo root | `README_FOR_CALEB.md` | This file. It can be deleted once you have what you need |

No data is committed. The repo's `.gitignore` already keeps `data/raw/`, `data/interim/` and `data/processed/` out.

## 3. The README section I filled in

This is section 4 of `README.md` as it now reads on this branch. The first and last paragraphs are yours, unchanged.

```markdown
### 4. Historical Weather Data

The Historical Weather Data dataset provides historical
weather observations used to investigate the relationship
between weather conditions, electricity demand, and
electrical grid stress.

- **Source:** NOAA Global Historical Climatology Network - Daily
  (GHCN-Daily), through the NCEI Access Data Service
- **Coverage:** January 2020 - December 2024
- **Frequency:** Daily
- **Geographic Coverage:** One primary airport weather station
  for each of 20 PJM zones (none for OVEC or the aggregate RTO)
- **Key Variables:** Daily high and low temperature (°F),
  precipitation, snowfall, and snow depth (inches)
- **Format:** CSV

The data was collected for each station from NOAA's NCEI
Access Data Service using `src/weather/download.py`, which
needs no API key, and combined into a single daily table
(`weather_daily.csv`) by `src/weather/build.py`. Each zone is
represented by one major airport inside it, and coverage was
checked for every station and year. The integration step joins
each zone's primary station to the PJM data by zone and date,
and derives mean temperature, heating degree days, and cooling
degree days (base 65 °F) from the daily high and low.

Weather observations are used as explanatory variables
in the statistical and predictive analyses to account
for weather-related variations in electricity demand
and grid stress.
```

## 4. How to run my code

Full instructions are in `docs/weather_and_figures.md`. The short version, from the repo root:

```bash
pip install -r requirements-weather-visualization.txt
```

**Figures.** They need four files the team already has in the shared drive:

| File | Folder in the shared drive |
|---|---|
| `pjm_weather_datacenter_daily_2020_2024.csv` | `data integration/data/pjm data/merged_outputs/weather_integration/datacenter_integration/` |
| `pjm_weather_datacenter_hourly_2020_2024.csv` | same folder |
| `cleanview-sample-virginia-data-centers.csv` | `data integration/data/datacenter data/` |
| `datacentermap.csv` | same folder |

Either copy the first two into `data/processed/` and the last two into `data/raw/datacenter/`, or set
`GRID_STRESS_PROCESSED_DIR` and `GRID_STRESS_DATACENTER_DIR` in `.env` to those two drive folders. Then:

```bash
python src/visualization/stress_model.py
python src/visualization/make_figures.py
```

The first command rebuilds the Grid Stress Index and forecast from the analysis notebook's method and stops if any
number differs from the notebook's. The second writes the 22 figures to `reports/figures/`. Together they take about
three minutes. The first run downloads about 5 MB of U.S. Census files into `data/raw/public/`.

**Weather.** The built table is already in the shared drive, so this is only needed to rebuild it (about 30 minutes,
no API key):

```bash
python src/weather/download.py --start 2018-01-01 --end 2026-11-07
python src/weather/build.py
```

## 5. README parts you may want to update when you merge

I did not edit these, to keep my README change to one section. Suggested lines, if useful:

- **Repository Structure:** add `weather/` and `visualization/` under `src/`.
- **Directory Responsibilities:**
  - `'src/weather/' - Weather data download and build scripts.`
  - `'src/visualization/' - Figure code and its reference tables.`
- **Getting Started, step 3:** note that the weather and figure code also needs
  `pip install -r requirements-weather-visualization.txt`.
- **Getting Started, step 4:** the two new `.env` variables from part 1.
- **A short "Figures" section** that points to `docs/weather_and_figures.md`, or the commands from part 4.

## 6. Things to know

- **Checked before pushing:** run from a clone of this branch, the figure code reproduces all 22 committed figures
  exactly, and the weather build reproduces the `weather_daily.csv` in the shared drive byte for byte.
- **Not checked:** a fresh clone on another computer. The figures use the Segoe UI font, which is on Windows only.
  On macOS or Linux the code falls back to DejaVu Sans, so a redrawn figure can look slightly different from the
  committed one.
- **Two counts with similar names:** figure 11 counts high-demand days (demand alone); figure 16 counts high-stress
  days (the Grid Stress Index). The report should keep the two labels apart.
- **`stress_model.py` does not replace the notebook.** It repeats the notebook's method so the figures can be drawn
  from a script, and checks itself against the notebook's numbers.
