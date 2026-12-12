# Weather data and figures

Matthew Zhou's part of the project: the historical weather data (`src/weather/`) and the report figures
(`src/visualization/`, output in `reports/figures/`). This page has the text for the README's weather section
and the steps to run both pieces of code.

## 1. Text for the README's "Historical Weather Data" section

- **Source:** NOAA National Centers for Environmental Information, Global Historical Climatology Network – Daily
  (GHCN-Daily), through the NCEI Access Data Service (https://www.ncei.noaa.gov/access/services/data/v1).
- **Coverage:** January 2020 - December 2024 (the weather file itself runs from January 2018 to November 2026).
- **Frequency:** Daily.
- **Geographic Coverage:** One primary airport weather station for each of 20 PJM load zones. There is no station
  for OVEC or for the RTO total. Dominion has Washington Dulles as its primary station and Richmond as a second
  station that the analysis does not use.
- **Key Variables:** Daily high and low temperature (°F), precipitation (inches), snowfall (inches) and snow depth
  (inches). The integration step derives mean temperature, heating degree days and cooling degree days (base 65 °F)
  from the high and low.
- **Format:** CSV (`weather_daily.csv`, one row per zone, station and day).

Daily observations for each station were downloaded from NOAA with `src/weather/download.py` (no API key is needed)
and combined by `src/weather/build.py` into a single table with one row per zone, station and day. Each zone is
represented by one major airport inside it. Two airports that have no snowfall observer take snowfall and snow depth
from a nearby station. Coverage was checked for every station and year. The integration step keeps each zone's
primary station and joins the table to the PJM data by zone and date.

Citation for the source: Menne, M. J., et al. (2012), *Global Historical Climatology Network – Daily (GHCN-Daily)*,
NOAA National Climatic Data Center. The data is U.S. government work in the public domain.

## 2. Setup

From the repo root, in the project's virtual environment:

```bash
pip install -r requirements.txt
```

All weather and visualization dependencies are included
in the consolidated `requirements.txt`, including
`geopandas` (maps) and `pyarrow` (the hourly weather tablo). 

The weather and visualization code was tested with Python 3.13.

This file lists only what `src/weather/` and `src/visualization/` need. Compared with `requirements.txt` it adds
`geopandas` (maps) and `pyarrow` (the hourly weather table). Tested with Python 3.13.

## 3. Weather data

The built table is already in the shared drive (`data integration/data/weather data/weather_daily.csv`), so these
steps are only needed to rebuild it.

```bash
python src/weather/download.py --start 2018-01-01 --end 2026-11-07
python src/weather/build.py
```

1. `download.py` saves one raw file per station into `data/raw/weather/`. It needs no API key and takes about
   30 minutes. Files that already exist are skipped, so it can be re-run after an interruption. The dates above
   reproduce the file in the shared drive; without them it downloads January 2020 through December 2024.
2. `build.py` reads the raw files and writes three tables into `data/interim/weather/`:

| File | What it is |
|---|---|
| `weather_daily.csv` | One row per zone, station and day. This is the table the integration step uses |
| `weather_hourly.parquet` | One row per zone, station and UTC hour (temperature, humidity, wind, clouds, precipitation, weather type). Collected but not used in the analysis |
| `coverage_by_station_year.csv` | Share of hours and days with data, by station and year |

`src/weather/stations.csv` lists the station chosen for each zone, with its NOAA station ID and the reason.

### Columns of `weather_daily.csv`

| Column | Meaning |
|---|---|
| `zone`, `station`, `station_name` | PJM zone, airport code and airport name |
| `ghcn_id` | NOAA's station ID |
| `snow_ghcn_id` | The station the snowfall and snow depth come from. It is the airport itself except at Morgantown (AP zone), which uses Point Marion Lock 8, PA, and Somerset (JC zone), which uses a volunteer station in Bridgewater Township, NJ |
| `primary` | True for the zone's main station. Only Dominion has a second station |
| `date` | Calendar day in the station's local standard time |
| `precip_in` | Total precipitation that day, inches of liquid |
| `snowfall_in`, `snow_depth_in` | New snow that day and snow on the ground, inches |
| `tmax_f`, `tmin_f` | High and low temperature, °F |

### Things to know

- One airport stands in for a whole zone. That works for compact zones and less well for large ones (Dominion,
  AEP, ComEd). The temperature at Dulles is not the temperature across all of Virginia.
- Daily values use local standard time, while PJM data uses Eastern prevailing time.
- The hourly observations come from a second source, the Iowa Environmental Mesonet ASOS archive
  (https://mesonet.agron.iastate.edu/request/download.phtml), which asks to be credited when its data is used.

## 4. Figures

### Inputs

The figure code reads four files that the team already has. None of them is committed to GitHub.

| File | Where it is in the shared drive | Default location in the repo |
|---|---|---|
| `pjm_weather_datacenter_daily_2020_2024.csv` | `data integration/data/pjm data/merged_outputs/weather_integration/datacenter_integration/` | `data/processed/` |
| `pjm_weather_datacenter_hourly_2020_2024.csv` | same folder | `data/processed/` |
| `cleanview-sample-virginia-data-centers.csv` | `data integration/data/datacenter data/` | `data/raw/datacenter/` |
| `datacentermap.csv` | same folder | `data/raw/datacenter/` |

Either copy the files into the default locations, or leave them where they are and set the two folders in `.env`
(the same way `GRID_STRESS_RAW_DIR` is set for the PJM pipeline):

```dotenv
GRID_STRESS_PROCESSED_DIR=/path/to/Capstone/data integration/data/pjm data/merged_outputs/weather_integration/datacenter_integration
GRID_STRESS_DATACENTER_DIR=/path/to/Capstone/data integration/data/datacenter data
```

Everything else the figures need is in the repo (`src/visualization/reference/`) or is downloaded on the first run
from the U.S. Census Bureau into `data/raw/public/` (state and county outlines, county population; about 5 MB).

### Run

```bash
python src/visualization/stress_model.py
python src/visualization/make_figures.py
```

1. `stress_model.py` rebuilds the Grid Stress Index and the next-day forecast from the method in
   `notebooks/Capstone_Project_Data_Analysis.ipynb` and writes five small tables into `data/interim/visualization/`.
   It stops with an error if any number differs from what the notebook reports, and prints
   `every number matches the team's notebook` when all is well. About one minute.
2. `make_figures.py` draws all twenty-two figures into `reports/figures/`. About two minutes.
   To redraw only some, name them: `python src/visualization/make_figures.py 05 14`.

A missing input stops the run with a message that names the file and where it is expected.

### The figures

| Group | Figures |
|---|---|
| At a glance | `00_at_a_glance` |
| Where demand grew | `01_map`, `02_share_of_growth`, `03_every_zone` |
| What is driving it | `04_by_hour`, `05_added_load`, `06_virginia_capacity`, `07_northern_virginia` |
| What it is not | `08_same_weather`, `09_what_else_changed`, `10_per_resident` |
| What it does to the grid | `11_high_demand_days`, `12_price_spikes`, `13_winter_storm` |
| What it costs | `14_wholesale_prices`, `15_capacity_costs` |
| What the stress index shows | `16_stress_days`, `17_stress_parts`, `18_storm_index` |
| Can stress be explained or predicted | `19_capacity_explains`, `20_model_scores`, `21_forecast_2024` |

Colors mean the same thing in every figure: blue is electricity demand, orange is data centers, red is strain and
cost, and gray is a comparison or everything else.

### Things to know

- **High-demand days and high-stress days are different counts.** Figure 11 counts days when demand alone was very
  high. Figure 16 counts days when the Grid Stress Index was very high.
- **Fonts.** The committed figures were drawn on Windows with the Segoe UI font. On macOS or Linux the code falls
  back to DejaVu Sans, which is slightly wider, so a redrawn figure can look a little different from the committed one.
- **Zone outlines are approximate.** PJM does not publish its zone boundaries. See `src/visualization/reference/README.md`.
- **Figure 15** uses numbers typed in from PJM's independent market monitor's reports, not the team's PJM data.

### Code

| File | What it does |
|---|---|
| `src/visualization/paths.py` | Where inputs are read from and outputs are written to |
| `src/visualization/common.py` | The shared look, drawing helpers, and loaders for the merged tables |
| `src/visualization/stress_model.py` | Rebuilds the Grid Stress Index and forecast for the figures, checked against the notebook |
| `src/visualization/zone_population.py` | People living in each zone, from Census county estimates |
| `src/visualization/zone_outlines.py` | Rebuilds the zone outlines in `reference/` (only needed if they are to be changed) |
| `src/visualization/make_figures.py` | Draws the twenty-two figures |
| `src/visualization/reference/` | Small reference tables, with their sources in its `README.md` |
