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

## Repository Structure

```text
grid-stress/
|- data/
|  |-- raw/
|  |-- interim/
|  |-- processed/
|-- docs/
|-- notebooks/
|-- reports/
|   |__ figures/
|-- src/
|   |-- cleaning/
|   |-- ingestion/
|   |-- utils/
|-- .env.example
|-- .gitignore
|-- main.py
|-- README.md
|__ requirements.txt
```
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
- **Geographic Coverage:** 21 PJM zones and aggregate RTO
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
- **Geographic Coverage:** 21 PJM zones and aggregate RTO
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
data center locations, operational dates, and reported 
capacity used to investigate the relationship between
data center growth and electrical grid stress. 

- **Source:** 
- **Coverage:** January 2020 - December 2024
- **Frequency:** Annual 
- **Geographic Coverage:** 
- **Key Variables:** Facility count, location,
  operational date, and reported capacity
- **Measurement Unit:** Megawatts (MW) for capacity
- **Format:**

[Brief description of how the data was collected, processed, and mapped to PJM zones.]

Data center capacity and facility counts are used
to evaluate whether data center growth provides 
additional explanatory and predictive value when
analyzing electrical grid stress. 

### 6. Integrated Hourly Dataset

The Integrated Hourly Dataset combines PJM electricity
data, historical weather observations, and data center 
information into a unified dataset for analysis.

- **Source:** PJM, weather, and data center datasets
- **Coverage:** January 2020 - December 2024
- **Frequency:** Hourly
- **Geographic Coverage:**  21 PJM zones and aggregate RTO
- **Total Observations:** 964,656
- **Format:** CSV
-  **Filename:** `pjm_weather_datacenter_hourly_2020_2024.csv`

[Brief description of how the datasets were cleaned, aligned, merged, and validated.]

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
- **Geographic Coverage:** 21 PJM zones and aggregate RTO
- **Total Observations:** 40,194
- **Format:** CSV
- **Filename:** `pjm_weather_datacenter_daily_2020_2024.csv`

[Brief description of how the datasets were aggregated, aligned , merged, and validated.]

The integrated daily dataset supports the classification 
of high-stress days, statistical analysis of data center  
growth and grid stress, and the development of predictive 
models for identifying future high-stress conditions. 

### Directory Responsibilities

- 'data/raw/' - Original, unmodified source data.
- 'data/interim/' - Intermediate and combined datasets.
- 'data/processed/' - Analysis-ready datasets.
- 'docs/' - Project documentation.
- 'notebooks/' - Exploratory analysis, statistical
  analysis, and predictive modeling.
- 'reports/' - Data audit reports and research results.
- 'reports/figures/' - Project visualizations.
- 'src/ingestion/' - PJM API data acquisition modules.
- 'src/utils/' - Shared utility functions.

### Configuration and Execution

- 'main.py' - Central entry point for the PJM pipeline.
- 'requirements.txt' - Python package dependencies.
- '.env.example' - Environment configuration template.
- '.gitignore' - Excludes credentials, local settings,
   and datasets from version control.

Raw, intermediate, and processed datasets are stored
locally or externally and are not committed to GitHub.
Storage locations are configured through environment
variables.

## Getting Started

### Prerequisites

- Python 3
- Git
- PJM Data Miner 2 API access
- Sufficient storage for historical PJM datasets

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
```

Replace the placeholder values with your own PJM API
key and preferred data storage location.


Never commit the '.env' file or share API credentials
through GitHub.

### 5. Verify Installation

```bash
python main.py --help
```

This displays the available pipeline commands without
downloading or modifying any datasets.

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

