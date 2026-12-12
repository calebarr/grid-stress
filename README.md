# Grid Stress and Data Center Growth

University of Michigan
Master of Applied Data Science
SIADS 699 - Capstone Project

## Project Overview

This project investigates the relationship between data
center growth and electrical grid stress, with a focus
on the PJM Interconnection and the Dominion (DOM) region.

The study uses historical electricity demand, generation
outage forecasts, congestion prices, weather, and data
center capacity information to examine grid conditions
from 2020 through 2024.

## Research Questions

1. Can electrical grid stress be measured using publicly
   available electricity data?

2. Does data center growth contribute measurable
   information about grid stress after accounting for
   weather, electricity demand, and other relevant factors?

3. Can periods of high electrical grid stress be predicted?

## Data Sources

### PJM Data Miner 2

The historical electricity data pipeline covers
January 2020 through December 2024.

| Dataset | API Endpoint | Description |
|---|---|---|
| Hourly Metered Load | 'hrl_load_metered' | Hourly electricity demand |
| Generation Outages | 'gen_outages_by_type' | Forecasted generation outages |
| Real-Time Hourly LMP | 'rt_hrl_lmps' | Zone-level electricity prices and congestion components |

Source: https://dataminer2.pjm.com/

### Additional Research Data

- Historical weather observations
- Data center locations
- Data center operational dates
- Reported data center capacity

These additional datasets support the research analysis
and are not currently integrated into the PJM ingestion
pipeline.

### Data Limitations

- Reported data center capacity does not necessarily
  represent actual electricity consumption.
- Data center locations may not align precisely with
  PJM regional boundaries.
- Generation outage forecasts do not necessarily
  represent realized generation outages.
- Statistical associations do not establish causation.

## Datasets
This section provides a detailed description of the
datasets used in this study, including their sources,
temporal and geographic coverage, key variables,
acquisition methods, research applications, and limitations. 

The study covers January 1, 2020, through December 31, 2024, 
and combines historical electricity, weather, 
and data center information to investigate electrical
grid stress within the PJM Interconnection. 

### 1. Hourly Metered Load

The Hourly Metered Load dataset provides historical 
electricity demand measurements across the PJM 
Interconnection. 

- **Source:** PJM Data Miner 2
- **API Endpoint:** `hrl_load_metered`
- **Coverage:** January 2020 - December 2024
- **Frequency:** Hourly
- **Geographic Coverage:** 21 PJM zones and the aggregate RTO
- **Measurement Unit:** Megawatts (MW)
- **Format:** JSON and CSV

The data was collected in monthly intervals using our 
automated Python ingestion pipeline and validated before
being combined for analysis. 

Electricity demand serves as one of the three components 
of the Grid Stress Index (GSI) and supports the statistical 
and predictive analyses. 

### 2. Generation Outages

The Generation Outages dataset provides historical 
forecasts of generation capacity unavailable due to 
planned, maintenance, and forced outages within the PJM Interconnection.

- **Source:** PJM Data Miner 2
- **API Endpoint:** `gen_outages_by_type`
- **Coverage:** January 2020 - December 2024
- **Frequency:** Daily forecasts
- **Geographic Coverage:** PJM regional level
- **Measurement Unit:** Megawatts (MW)
- **Format:** JSON and CSV

The data was collected in monthly intervals using our 
automated Python ingestion pipeline and validated before 
being combined for analysis.

Forced generation outage forecasts serve as the supply 
pressure component of the Grid Stress Index (GSI) and
support the statistical and predictive analyses.

### 3. Real-Time Hourly Locational Marginal Prices

The Real-Time Hourly Locational Marginal Prices (LMP) 
dataset provides historical electricity prices and 
their energy, congestion, and loss components across
the PJM Interconnection. 

- **Source:** PJM Data Miner 2
- **API Endpoint:** `rt_hrl_lmps`
- **Coverage:** January 2020 - December 2024
- **Frequency:** Hourly
- **Geographic Coverage:** 21 PJM zones and the aggregate RTO
- **Measurement Unit:** Dollars per megawatt-hour ($/MWh)
- **Format:** JSON and CSV

The data was collected in monthly intervals using our 
automated Python ingestion pipeline and validated before 
being combined for analysis.

Absolute real-time congestion prices serve as the 
transmission pressure component of the Grid Stress
Index (GSI) and support the statistical and predictive 
analyses.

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

### 5. Data Center Data

The Data Center dataset provides information about 
data center locations, operational years, and reported 
IT capacity used to investigate the relationship between
data center growth and electrical grid stress. 

- **Source:** Cleanview data center dataset
- **Coverage:** January 2020 - December 2024
- **Frequency:** Annual (processed data)
- **Geographic Coverage:** Virginia, with the main
  analysis focused on the PJM Dominion (DOM) zone
- **Key Variables:** Facility count, location,
  operating years, and reported IT capacity
- **Measurement Unit:** Megawatts (MW) for capacity
- **Format:** CSV
- **Filename:** `cleanview-sample-virginia-data-centers.csv`

Facility-level records were cleaned and mapped to PJM
zones using utility information. Historical annual
facility counts, capacity, and data center growth
were estimated using reported operational years
and facility capacities.

Annual data center capacity was integrated into 
the daily and hourly PJM-weather datasets using 
zone and year.

Data center capacity and facility counts are used
to evaluate whether data center growth provides 
additional explanatory and predictive value when
analyzing electrical grid stress. 

Reported IT capacity represents estimated facility
capacity rather than actual electricity consumption. 

### 6. Integrated Hourly Dataset

The Integrated Hourly Dataset combines PJM electricity
data, historical weather observations, and data center 
information into a unified dataset for analysis.

- **Source:** PJM, weather, and data center datasets
- **Coverage:** January 2020 - December 2024
- **Frequency:** Hourly
- **Geographic Coverage:** 21 PJM zones and the aggregate RTO
- **Total Observations:** 964,656
- **Format:** CSV
- **Filename:** `pjm_weather_datacenter_hourly_2020_2024.csv`

PJM electricity datasets were standardized and merged 
using geographic identifiers and timestamps. Daily
weather observations were matched using zone and 
calendar date, while annual data center capacity 
was integrated using zone and year.

The resulting dataset was validated for missing data,
duplicate records, and consistency across the integrated
variables. 

The integrated hourly dataset supports the construction 
of the Grid Stress Index (GSI), exploratory analysis,
and the investigation of historical grid stress patterns. 

### 7. Integrated Daily Dataset

The Integrated Daily Dataset combines PJM electricity
data, historical weather observations, and data center 
information at a daily resolution for analysis.

- **Source:** PJM, weather, and data center datasets
- **Coverage:** January 2020 - December 2024
- **Frequency:** Daily
- **Geographic Coverage:** 21 PJM zones and the aggregate RTO
- **Total Observations:** 40,194
- **Format:** CSV
- **Filename:** `pjm_weather_datacenter_daily_2020_2024.csv`

PJM electricity data was aggregated into daily 
observations for each zone. Historical weather
observations were merged using zone and calendar
date, while annual data center capacity was 
integrated using zone and year.

The resulting dataset was validated for missing data,
duplicate records, and consistency with the 
integrated hourly dataset.

The integrated daily dataset supports the classification 
of high-stress days, statistical analysis of data center  
growth and grid stress, and the development of predictive 
models for identifying future high-stress conditions. 

## Repository Structure

```text
grid-stress/
|-- data/
|   |-- raw/
|   |-- interim/
|   |-- processed/
|-- docs/
|   |-- weather_and_figures.md
|-- notebooks/
|   |-- PJM_Data_Merging.ipynb
|   |-- PJM_Weather_Merging.ipynb
|   |-- PJM_Weather_Hourly_Merging.ipynb
|   |-- PJM_DataCenter_Merging.ipynb
|   |-- Capstone_Project_Data_Analysis.ipynb
|-- reports/
|   |-- figures/
|-- src/
|   |-- cleaning/
|   |-- ingestion/
|   |-- utils/
|   |-- weather/
|   |-- visualization/
|-- .env.example
|-- .gitignore
|-- main.py
|-- README.md
|-- requirements.txt
```
### Directory Responsibilities

- `data/raw/` - Original, unmodified source data.
- `data/interim/` - Intermediate and combined datasets.
- `data/processed/` - Analysis-ready datasets.
- `docs/` - Project documentation and execution
  instructions.
- `notebooks/` - Data integration, exploratory analysis,
  statistical analysis, and predictive modeling.
- `reports/` - Data audit reports and research results.
- `reports/figures/` - Generated research visualizations.
- `src/cleaning/` - Data cleaning and preprocessing.
- `src/ingestion/` - PJM API data acquisition modules.
- `src/utils/` - Shared utility functions.
- `src/weather/` - Weather data acquisition and
  processing.
- `src/visualization/` - Generation of research figures
  and geographic visualizations. 

### Configuration and Execution

- `main.py` - Central entry point for the PJM pipeline.
- `requirements.txt` - Python package dependencies.
- `.env.example` - Environment configuration template.
- `.gitignore` - Excludes credentials, local settings,
   and datasets from version control.

Raw, intermediate, and processed datasets are stored
locally or externally and are not committed to GitHub.
Storage locations are configured through environment
variables.

## Getting Started

### Prerequisites

- Python 3
- Git
- Access to the shared project datasets on Google Drive
- Sufficient storage for historical PJM datasets
- PJM Data Miner 2 API access (only required when
  downloading original PJM data)

### Dataset Access

The datasets used in this project are available
through the shared Google Drive folder:

[Download Project Datasets](https://drive.google.com/drive/u/0/folders/1udKzIbHP0UxTMVoeKhfRB7jrDaqzQ3tz)

Access to the shared folder may require permission.

Using the existing datasets allows users to reproduce
the analysis without downloading the original PJM 
data through the Data Miner 2 API. 

```text
data/
|-- raw/
|   |-- pjm_outages/
|   |-- pjm_load_all/
|   |-- pjm_congestion/
|   |-- pjm/
|-- interim/
|   |-- DOM/
|   |-- pjm_outages_2020_2024.csv
|   |-- pjm_hourly_load_2020_2024.csv
|   |-- pjm_congestion_2020_2024.csv
|-- processed/
|-- reports/
|   |-- pjm_load_audit_2020_2024.csv
|-- weather/
|   |-- raw/
|   |-- weather_hourly.parquet
|   |-- weather_daily.csv
|   |-- stations.csv
|   |-- coverage_by_station_year.csv
```
The processed directory is initially empty and will
contain the final datasets generated during the 
data integration process.

#### Data Center Datasets

The data center datasets are stored in a separate
shared Google Drive folder:

[Download Data Center Datasets](https://drive.google.com/drive/folders/1aWYA5H9fQWLXmKwblYiAUncc3HT6cDj6?usp=sharing)

Access to the shared folder may require permission.

```text
Data center dataset/
|-- Raw dataset/
|   |-- cleanview-sample-virginia-data-centers.csv
|-- virginia_year_growth.csv
|-- county_year_growth.csv
|-- cleanview_facilities.csv
```

### 1. Clone the Repository

``` bash
git clone https://github.com/calebarr/grid-stress.git
cd grid-stress
```

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
```

Activate the environment on macOS or Linux:

```bash
source .venv/bin/activate
```

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a local `.env` file using `.env.example`
as a template.

```dotenv
PJM_API_KEY=your_pjm_api_key_here
GRID_STRESS_RAW_DIR=/path/to/grid-stress-data/raw/pjm_load
GRID_STRESS_PROCESSED_DIR=/path/to/processed/datasets
GRID_STRESS_DATACENTER_DIR=/path/to/datacenter/datasets
```

Replace the placeholder values with your own local
or external dataset storage locations.

A PJM API key is only required when downloading
original PJM data through the Data Miner 2 API.

Users with access to the existing historical datasets
do not need to obtain a PJM API key to perform
data integration, analysis, or visualization.

Never commit the `.env` file or share API credentials
through GitHub.

### 5. Verify Installation

```bash
python main.py --help
```

This displays the available pipeline commands without
downloading or modifying any datasets.

## Project Execution Order

The following execution order is recommended to
reproduce the complete project.

1. **Environment Setup**
   - Clone the repository.
   - Create and activate a virtual environment.
   - Install the required dependencies.
   - Configure the local `env` file.

2. **Data Acquisition**
   - Obtain the historical PJM datasets.
   - Obtain the historical weather datasets.
   - Obtain the data center datasets.
   - Configure the required dataset locations.
     
3. **Data Integration**
   - Run `PJM_Data_Merging.ipynb`.
   - Run `PJM_Weather_Merging.ipynb`.
   - Run `PJM_Weather_Hourly_Merging.ipynb`.
   - Run `PJM_DataCenter_Merging.ipynb`.
   - Validate the final daily and hourly datasets.

4. **Data Analysis**
   - Run `Capstone_Project_Data_Analysis.ipynb`.
   - Reproduce the results for all three research
     questions.
     
5. **Visualization**
   - Run `src/visualization/stress_model.py`.
   - Run `src/visualization/make_figures.py`.
   - Verify the generated figures in `reports/figures/`.
  
6. **Results Validation**
   - Compare the reproduced analytical results and
     visualizations against the final capstone report.

Users with access to the existing historical datasets
may skip the original data acquisition scripts.

Detailed instructions for each stage are provided 
in the following sections. 

## Running the Pipeline

Download historical PJM datasets:

```bash
python main.py --download
```

Audit existing datasets:

```bash
python main.py --audit
```

Audit and combine historical datasets:

```bash
python main.py --combine
```

The team stores historical PJM datasets in a shared
University of Michigan Google Drive folder. Storage
paths are configured through the local `.env` file.

Team members with access to the existing datasets
do not need to download them again.

Audit reports are saved in 'reports/'.

The download stage checks existing monthly files before
requesting data. The combination stage requires the
data audits to pass before proceeding.

Running 'python main.py' without arguments displays
the available commands.

## Data Integration Pipeline

The data integration pipeline combines historical PJM electricity load, congestion prices, regional generation outage forecasts, weather observations, and data center capacity information.

The pipeline consists of four Jupyter notebooks and generates daily and hourly analysis-ready datasets covering January 2020 through December 2024.

The integration pipeline is separate from the PJM ingestion pipeline implemented in `main.py`.

### 1. Prerequisites

Before running the integration notebooks:

- Complete the environment setup described in the Getting Started section.
- Install the dependencies listed in `requirements.txt`.
- Complete the PJM data ingestion and combination stages, or obtain the corresponding historical datasets from the team's shared University of Michigan Google Drive folder.
- Obtain the required weather and data center datasets.
- Ensure sufficient local storage for intermediate and processed datasets.

If the required PJM datasets are already available, there is no need to download them again or obtain a new PJM API key solely to execute the integration notebooks.

### 2. Required Input Data

The integration pipeline requires the following source datasets:

| Data Source | Required Input | Location |
|---|---|---|
| PJM | Combined hourly metered load, real-time hourly LMP, and generation outage forecast datasets | PJM data storage location |
| Weather | `weather_daily.csv` | `data/raw/weather/` |
| Weather | `stations.csv` | `data/raw/weather/` |
| Weather | `coverage_by_station_year.csv` | `data/raw/weather/` |
| Data Centers | `cleanview-sample-virginia-data-centers.csv` | `data/raw/datacenter/` |

The PJM input datasets should correspond to the historical files generated or obtained through the existing PJM ingestion pipeline. Ensure that the PJM input filenames and directory configuration in `PJM_Data_Merging.ipynb` match the available files.

Raw, intermediate, and processed datasets are excluded from version control and are stored locally or externally.

The required source datasets are available through the team's shared data storage, subject to access permissions.

### 3. Data Integration Directory Structure

```text
grid-stress/
├── data/
│   ├── raw/
│   │   ├── pjm/
│   │   ├── weather/
│   │   └── datacenter/
│   ├── interim/
│   └── processed/
├── notebooks/
│   ├── PJM_Data_Merging.ipynb
│   ├── PJM_Weather_Merging.ipynb
│   ├── PJM_Weather_Hourly_Merging.ipynb
│   └── PJM_DataCenter_Merging.ipynb
├── reports/
│   └── data_integration/
├── main.py
├── README.md
└── requirements.txt
```

The `data/raw/pjm/` directory represents the default local PJM input location for the integration notebooks. If the historical PJM datasets are stored externally, configure the notebook input path accordingly.

Intermediate datasets are stored in `data/interim/`, final analytical datasets are stored in `data/processed/`, and merge quality reports are stored in `reports/data_integration/`.

The notebooks resolve data paths relative to the project root and automatically create the required output directories.

### 4. Running the Integration Notebooks

Activate the project virtual environment and launch Jupyter Notebook from the repository root:

```bash
python -m notebook
```

Navigate to the `notebooks/` directory and execute the following notebooks in order.

For each notebook, restart the kernel and run all cells from top to bottom. Ensure that all validation checks pass before proceeding to the next notebook.

#### Step 1: PJM Data Integration

**Notebook:** `notebooks/PJM_Data_Merging.ipynb`

Integrates hourly electricity demand, congestion prices, and regional generation outage forecasts. The notebook standardizes geographical identifiers and timestamps, aggregates electricity demand to PJM zones, and constructs daily and hourly panels.

Primary outputs:

- `data/interim/pjm_zone_daily_2020_2024.csv`
- `data/interim/pjm_zone_hourly_2020_2024.csv.gz`

The notebook also generates merge quality reports and documents conflicting congestion records.

#### Step 2: Daily Weather Integration

**Notebook:** `notebooks/PJM_Weather_Merging.ipynb`

Integrates daily weather observations with the daily PJM dataset using zone and Eastern calendar date as merge keys.

Weather station metadata is used to identify primary stations for each PJM zone. Additional weather features include estimated mean temperature, heating degree days, cooling degree days, and daily temperature range.

Primary output:

- `data/interim/pjm_weather_daily_2020_2024.csv`

#### Step 3: Hourly Weather Integration

**Notebook:** `notebooks/PJM_Weather_Hourly_Merging.ipynb`

Integrates daily weather observations with the hourly PJM dataset. Daily weather features are assigned to the corresponding hourly observations within each zone and calendar date.

Weather features are checked for consistency with the daily integrated dataset.

Primary output:

- `data/interim/pjm_weather_hourly_2020_2024.csv`

#### Step 4: Data Center Integration

**Notebook:** `notebooks/PJM_DataCenter_Merging.ipynb`

Cleans facility-level data center records, maps eligible facilities to PJM zones using utility information, and reconstructs historical annual data center capacity based on reported operating years and facility capacities.

Annual capacity features are integrated into both the daily and hourly PJM-weather datasets using zone and year as merge keys.

Primary outputs:

- `data/processed/pjm_weather_datacenter_daily_2020_2024.csv`
- `data/processed/pjm_weather_datacenter_hourly_2020_2024.csv`

Intermediate annual capacity tables and quality-control reports document the geographical mapping, missing capacity information, and excluded facilities.

### 5. Final Analytical Datasets

The following datasets should be used for subsequent exploratory analysis, statistical analysis, and predictive modeling.

| Dataset | Granularity | Expected Rows |
|---|---|---:|
| `pjm_weather_datacenter_daily_2020_2024.csv` | Zone × Day | 40,194 |
| `pjm_weather_datacenter_hourly_2020_2024.csv` | Zone × Hour | 964,656 |

Both datasets are located in `data/processed/` and contain the integrated PJM electricity, weather, and data center capacity variables.

The daily dataset is recommended for explanatory analysis and day-ahead prediction. The hourly dataset supports detailed grid stress measurement, peak demand analysis, and intraday pattern exploration.

The intermediate datasets do not need to be merged again.

### 6. Key Variables for Analysis

| Category | Key Variables |
|---|---|
| Geographical and temporal identifiers | `zone`, `date_ept`, `year`, `timestamp_utc` (hourly only) |
| Electricity demand | `mean_load_mw`, `peak_load_mw`, `load_mwh`, `load_mw` |
| Congestion prices | `mean_abs_congestion_price_rt`, `max_abs_congestion_price_rt`, `congestion_price_rt` |
| Generation outage forecasts | `total_outages_mw_d1`, `forced_outages_mw_d1`, `planned_outages_mw_d1` |
| Weather | `tmax_f`, `tmin_f`, `tmean_proxy_f`, `hdd65_f`, `cdd65_f`, `precip_in` |
| Data center capacity | `dc_capacity_mw_prior`, `dc_capacity_mw_eoy`, `dc_new_capacity_mw` |
| Data center counts | `dc_count_prior`, `dc_count_eoy`, `dc_new_count` |
| Data quality | `weather_matched`, `dc_data_available`, `dc_missing_capacity_count_prior` |

Beginning-of-year data center capacity (`dc_capacity_mw_prior`) is the recommended primary explanatory variable for examining the relationship between data center growth and grid conditions.

Daily peak electricity demand and absolute congestion prices are candidate indicators of grid stress. Weather variables and regional outage forecasts provide additional explanatory and control variables.

### 7. Data Validation

The integration notebooks include validation checks for:

- Preservation of original PJM and weather observations.
- Uniqueness of zone-date and zone-hour identifiers.
- Prevention of unintended row duplication during merging.
- Consistency of annual data center capacity features across daily and hourly datasets.
- Missing data and geographical matching coverage.
- Unmapped and excluded data center facilities.

Quality-control reports are saved in `reports/data_integration/`.

### 8. Integration Limitations

- The current data center dataset covers Virginia rather than the entire PJM region. Missing capacity information for uncovered zones must not be interpreted as zero data center capacity.
- Utility-to-zone mappings require verification.
- Historical data center capacity is reconstructed from reported operating years and facility capacities rather than measured electricity consumption.
- Daily weather and annual data center capacity features are repeated across corresponding hourly observations.
- Regional outage forecasts represent expected rather than realized generation outages.
- Observed weather and realized grid conditions must not be used as future predictive features unless they were available before the prediction cutoff.
- Population and economic indicators are not currently included in the integrated datasets.

Statistical associations identified using the integrated datasets do not, by themselves, establish causation.

# Data Analysis

The full data analysis is available in:

`notebooks/Capstone_Project_Data_Analysis.ipynb`

The notebook covers all three research questions, including statistical analysis, prediction models, sensitivity tests, and additional exploratory analysis.

The main analysis focuses on the PJM Dominion (DOM) zone from 2020 to 2024.

## Required Input Files

The notebook uses two processed datasets:

- `pjm_weather_datacenter_daily_2020_2024.csv`
- `pjm_weather_datacenter_hourly_2020_2024.csv`

These datasets combine PJM electricity data, weather information, and data center information. They are prepared by the team's data preparation process and are not included in the GitHub repository.

## How to Run

1. Complete the data preparation process and obtain the two processed CSV files.
2. Place both CSV files in the notebook's working directory.
3. Open `notebooks/Capstone_Project_Data_Analysis.ipynb` in Jupyter Notebook or Google Colab.
4. Restart the session and run all cells from top to bottom.

The notebook uses results and variables from earlier cells, so the cells must be run in order.

If the CSV files are stored in another folder, update the file paths in the first code cell.

## Analysis Steps

### RQ1: Measuring Electrical Grid Stress

We create an hourly Grid Stress Index (GSI) using three components:

- Electricity demand
- Forced generation outage forecasts
- Absolute real-time congestion prices

We normalize each component using 2020–2023 data and give them equal weights. The GSI ranges from 0 to 100.

We then calculate daily GSI values and define high-stress days using the 95th percentile of daily mean GSI from 2020–2023.

We also test different thresholds and component weights to check how sensitive the results are to our GSI definition.

### RQ2: Data Center Growth and Grid Stress

We study the relationship between data center growth, electricity demand, weather, and grid stress.

The analysis includes:

- Historical data center counts and reported capacity growth
- Historical electricity demand trends
- Data center capacity and electricity demand comparisons
- Weather and electricity demand correlations
- Weather-adjusted electricity demand regression
- Data center capacity and GSI correlations
- Multiple linear regression with weather and calendar controls
- Long-term time trend and multicollinearity checks
- Regression model comparisons, R-squared, and confidence intervals
- Alternative data center growth measures
- Alternative two-component GSI and construct validity checks

We compare models with and without data center capacity to see whether it provides additional information about grid stress.

### RQ3: Predicting High-Stress Days

We predict whether the next day will be a high-stress day.

The models use previous-day grid and weather information, recent GSI values, and calendar features.

We use two machine learning methods:

**Logistic Regression**

- Baseline model: Historical grid, weather, and calendar features
- Extended model: Baseline features plus prior-year data center capacity

**Random Forest**

- Baseline and extended Random Forest models
- Used to check whether nonlinear relationships improve prediction

We train the models using 2020–2023 data and test them using 2024 data.

We compare model performance using:

- PR-AUC (Average Precision)
- Brier Score
- Precision-Recall curves

### Additional Exploratory Analysis

The notebook also includes five additional analyses:

1. **Data Center Growth Structure:** Compare facility count growth with average facility capacity growth.
2. **Data Center Capacity and Electricity Demand:** Test whether capacity helps explain electricity demand after controlling for weather and time trends.
3. **Data Center Capacity and GSI Components:** Examine the relationship between capacity and demand, supply, and transmission pressure separately.
4. **Predictive Value of Weather:** Compare prediction models with and without weather features.
5. **Cross-zone Weather and Grid Stress:** Examine weather and grid stress relationships across different PJM zones.

These analyses help us better understand our findings and check the limits of our models.

## Important Notes

- The GSI measures relative grid stress, not actual grid failures.
- Reported data center capacity does not represent actual electricity consumption.
- Data center capacity changes annually, while PJM and weather data are daily or hourly.
- Data center capacity is strongly related to the long-term time trend, making its separate effect difficult to measure.
- Electricity demand is part of the GSI, so controlling for demand can affect the relationship being studied.
- The prediction models use previous-day weather observations, not next-day weather forecasts.
- Historical data center capacity may not have been available at the original prediction time.
- Prediction performance is evaluated using one test year (2024).
- The analysis identifies statistical relationships and does not establish causation.

## Weather and Visualization Pipeline

### Weather Data Acquisition and Processing

The historical weather dataset is available through the
shared Google Drive folder. The following commands are
only required when rebuilding the weather dataset.

Run the following commands from the repository root:

```bash
python src/weather/download.py --start 2018-01-01 --end 2026-11-07
python src/weather/build.py
```
The weather acquisition process does not require an
API key and takes approximately 30 minutes.

### Visualization Generation

The visualization pipeline requires the following
datasets:

| Dataset | Local Directory |
|---|---|---|
| `pjm_weather_datacenter_daily_2020_2024.csv` | `data/processed/` |
| `pjm_weather_datacenter_hourly_2020_2024.csv` | `data/processed/` |
| `cleanview-sample-virginia-data-centers.csv` | `data/raw/datacenter/` |
| `datacentermap.csv` | `data/raw/datacenter/` |

Alternatively, external dataset locations can be 
configured through the following environment variables
in the local `.env` file:

- `GRID_STRESS_PROCESSED_DIR`
- `GRID_STRESS_DATACENTER_DIR`

Run the following commands from the repository root:

```bash
python src/visualization/stress_model.py
python src/visualization/make_figures.py
```
The first command reproduces the Grid Stress Index
and forecasting methodology used in the analysis
notebook and validates the results against the 
notebook's reported values.

The second command generates the 22 research figures
and saves them in `reports/figures/`.

The initial execution also downloads approximately
5 MB of U.S. Census data into `data/raw/public/`.

### Reproducibility Notes

- Weather and visualization dependencies are included
  in the consolidated `requirements.txt`.
- Figure appearance may vary slightly across operating
  systems due to font availability.
- High-demand days and high-stress days represent
  different measurements.
- The visualization scripts do not replace the
  statistical analysis notebook.

Additional execution instructions, variable definitions,
and implementation details are available in 
[Weather and Figures Documentation](docs/weather_and_figures.md).

 



