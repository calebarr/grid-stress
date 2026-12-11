"""People living in each PJM zone, by year, from U.S. Census Bureau county population estimates (vintage 2024).

A county split between two zones is shared out by area, using the zone outlines from zone_outlines.py.
The Census file is downloaded once into data/raw/public/.
"""
import pandas as pd

import paths
import zone_outlines as zo

URL = "https://www2.census.gov/programs-surveys/popest/datasets/2020-2024/counties/totals/co-est2024-alldata.csv"
FILE = paths.PUBLIC / "co-est2024-alldata.csv"


def zone_population():
    """People in each zone by year (zones as rows, years as columns)."""
    import geopandas as gpd

    zones = zo.split_zones()
    counties = gpd.read_file(zo.download(zo.COUNTIES_URL, zo.COUNTIES_ZIP)).to_crs(zo.MAP_CRS)[["GEOID", "geometry"]]
    pieces = gpd.overlay(counties, zones[["zone", "geometry"]], how="intersection", keep_geom_type=True)
    pieces["share"] = pieces.area / pieces["GEOID"].map(counties.set_index("GEOID").area)

    pop = pd.read_csv(zo.download(URL, FILE), encoding="latin-1", dtype={"STATE": str, "COUNTY": str})
    pop = pop[pop["SUMLEV"] == 50]
    pop["GEOID"] = pop["STATE"] + pop["COUNTY"]
    years = [c for c in pop.columns if c.startswith("POPESTIMATE")]
    pieces = pieces.merge(pop[["GEOID", *years]], on="GEOID", how="left")
    table = pieces[years].multiply(pieces["share"], axis=0).groupby(pieces["zone"]).sum()
    table.columns = [int(c[-4:]) for c in years]
    return table.round(0).astype(int)


if __name__ == "__main__":
    population = zone_population()
    growth = ((population[2024] / population[2020] - 1) * 100).round(1)
    print(pd.DataFrame({"2020": population[2020], "2024": population[2024], "change_pct": growth}).sort_values("change_pct", ascending=False).to_string())
