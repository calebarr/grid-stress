"""Outlines for the map: EPA's PJM regions, split into the 20 PJM zones along county lines.

PJM does not distribute its zone boundaries. Three public sources stand in for them:
    1. EPA's power-sector model regions (IPM v6), nine of them in PJM. Five are single zones; four group
       several zones (PJM_West, PJM_EMAC, PJM_SMAC, PJM_WMAC). The outer edge of every zone comes from here.
    2. Census county lines. Inside a grouped region, the lines between zones follow them.
    3. Electric Retail Service Territories (Oak Ridge National Laboratory for DHS's HIFLD program; snapshot of
       21 Aug 2025), which maps each utility's territory. Each county goes to the zone whose utilities cover
       most of it. Duquesne, which EPA does not draw, is the counties Duquesne Light mostly covers.
A county that no listed utility covers takes the zone of its neighbours. Because whole counties are assigned,
the lines inside a grouped region are approximate: a county split between two zones goes entirely to one.

The built outlines are kept in the repo (src/visualization/reference/), so the figures do not need this script
to run. Running it downloads the three sources into data/raw/public/ and rebuilds:
    reference/pjm_zones_by_county.geojson     the 20 zones
    reference/county_zone_assignment.csv      every county piece, its zone, and how it was decided
    data/interim/visualization/epa_pjm_regions.geojson    EPA's nine regions, thinned (a working copy)

Usage, from the repo root:
    python src/visualization/zone_outlines.py
"""
import pandas as pd

import paths

RAW = paths.PUBLIC
MAP_CRS = "+proj=aea +lat_1=37 +lat_2=42 +lat_0=39.5 +lon_0=-81.5 +datum=NAD83 +units=m"

EPA_URL = "https://www.epa.gov/sites/default/files/2019-08/ipm_v6_regions.zip"
EPA_ZIP = RAW / "epa_ipm_v6" / "ipm_v6_regions.zip"
TERRITORIES_URL = ("https://services3.arcgis.com/OYP7N6mAJJCyH6hd/arcgis/rest/services/"
                   "Electric_Retail_Service_Territories_HIFLD/FeatureServer/0/query")
TERRITORIES_FILE = RAW / "hifld" / "retail_service_territories_pjm.geojson"
COUNTIES_ZIP = RAW / "cb_2023_us_county_5m.zip"
COUNTIES_URL = "https://www2.census.gov/geo/tiger/GENZ2023/shp/cb_2023_us_county_5m.zip"
REGIONS_FILE = paths.INTERIM / "epa_pjm_regions.geojson"
ZONES_FILE = paths.REFERENCE / "pjm_zones_by_county.geojson"
ASSIGNMENT_FILE = paths.REFERENCE / "county_zone_assignment.csv"

SINGLE = {"PJM_Dom": "DOM", "PJM_AP": "AP", "PJM_ATSI": "ATSI", "PJM_COMD": "CE", "PJM_PENE": "PN"}
MEMBERS = {"PJM_West": ["AEP", "DAY", "DEOK", "EKPC"], "PJM_EMAC": ["AE", "DPL", "JC", "PE", "PS", "RECO"],
           "PJM_SMAC": ["BC", "PEP"], "PJM_WMAC": ["ME", "PL"]}
# Utilities as the territory layer names them (matched from the start of the name) and the zone they belong to.
# Cooperatives and city utilities are listed only where they are part of a zone's own footprint.
UTILITY_ZONE = [
    # PJM_West
    ("APPALACHIAN POWER", "AEP"), ("OHIO POWER", "AEP"), ("INDIANA MICHIGAN POWER", "AEP"), ("KENTUCKY POWER", "AEP"),
    ("WHEELING POWER", "AEP"), ("KINGSPORT POWER", "AEP"), ("DAYTON POWER", "DAY"),
    ("DUKE ENERGY OHIO", "DEOK"), ("DUKE ENERGY KENTUCKY", "DEOK"),
    # East Kentucky Power Cooperative's sixteen member cooperatives
    ("BIG SANDY RURAL", "EKPC"), ("BLUE GRASS ENERGY", "EKPC"), ("CLARK ENERGY COOP INC - (KY)", "EKPC"),
    ("CUMBERLAND VALLEY ELECTRIC", "EKPC"), ("FARMERS RURAL ELECTRIC COOP CORP - (KY)", "EKPC"), ("FLEMING-MASON", "EKPC"),
    ("GRAYSON RURAL", "EKPC"), ("INTER COUNTY ENERGY", "EKPC"), ("JACKSON ENERGY COOP CORP - (KY)", "EKPC"),
    ("LICKING VALLEY", "EKPC"), ("NOLIN RURAL", "EKPC"), ("OWEN ELECTRIC COOP", "EKPC"), ("SALT RIVER ELECTRIC", "EKPC"),
    ("SHELBY ENERGY", "EKPC"), ("SOUTH KENTUCKY RURAL", "EKPC"), ("TAYLOR COUNTY RURAL", "EKPC"),
    # PJM_EMAC
    ("PUBLIC SERVICE ELEC & GAS", "PS"), ("JERSEY CENTRAL", "JC"), ("ATLANTIC CITY ELECTRIC", "AE"),
    ("CITY OF VINELAND", "AE"), ("ROCKLAND ELECTRIC", "RECO"), ("PECO ENERGY", "PE"), ("DELMARVA POWER", "DPL"),
    ("CHOPTANK ELECTRIC", "DPL"), ("DELAWARE ELECTRIC COOP", "DPL"), ("A & N ELECTRIC", "DPL"), ("EASTON UTILITIES", "DPL"),
    # PJM_SMAC
    ("BALTIMORE GAS & ELECTRIC", "BC"), ("POTOMAC ELECTRIC POWER", "PEP"), ("SOUTHERN MARYLAND ELEC", "PEP"),
    # PJM_WMAC
    ("PPL ELECTRIC", "PL"), ("UGI UTILITIES", "PL"), ("METROPOLITAN EDISON", "ME"),
    # Duquesne, carved out of the Allegheny Power and FirstEnergy Ohio regions
    ("DUQUESNE LIGHT", "DUQ"),
]
MIN_COVER = 0.05     # a zone must cover at least this share of a county piece to claim it


def download(url, path):
    if not path.exists():
        import requests

        path.parent.mkdir(parents=True, exist_ok=True)
        response = requests.get(url, timeout=600)
        response.raise_for_status()
        path.write_bytes(response.content)
    return path


def epa_regions():
    """EPA's nine PJM regions in the map projection. Built once from EPA's file, then read from a small copy."""
    import geopandas as gpd
    import shapely

    if not REGIONS_FILE.exists():
        raw = gpd.read_file(f"zip://{download(EPA_URL, EPA_ZIP)}")
        raw = raw[raw["IPM_Region"].str.startswith("PJM")].rename(columns={"IPM_Region": "region"}).to_crs(MAP_CRS)
        raw["geometry"] = raw.geometry.make_valid()
        try:      # thin the lines to about 150 m while keeping the edges two regions share identical
            raw["geometry"] = shapely.coverage_simplify(raw.geometry.values, 150)
        except Exception:
            raw["geometry"] = raw.geometry.simplify(150)
        REGIONS_FILE.parent.mkdir(parents=True, exist_ok=True)
        raw[["region", "geometry"]].to_crs(4326).to_file(REGIONS_FILE, driver="GeoJSON", COORDINATE_PRECISION=5)
    return gpd.read_file(REGIONS_FILE).to_crs(MAP_CRS)


def zone_territories():
    """Each zone's mapped utility territory (columns zone, geometry), from the public territory layer."""
    import geopandas as gpd
    import requests

    if not TERRITORIES_FILE.exists():
        where = " OR ".join("NAME LIKE '{}%'".format(start.replace("'", "''")) for start, _ in UTILITY_ZONE)
        features, offset = [], 0
        while True:
            page = requests.post(TERRITORIES_URL, timeout=600, data={
                "where": where, "outFields": "NAME,ID,STATE,TYPE,SOURCEDATE", "outSR": 4326, "f": "geojson",
                "resultOffset": offset, "resultRecordCount": 50}).json()
            got = page.get("features", [])
            features += got
            if not got or not page.get("properties", {}).get("exceededTransferLimit"):
                break
            offset += len(got)
        TERRITORIES_FILE.parent.mkdir(parents=True, exist_ok=True)
        gpd.GeoDataFrame.from_features(features, crs=4326).to_file(TERRITORIES_FILE, driver="GeoJSON")
    t = gpd.read_file(TERRITORIES_FILE).to_crs(MAP_CRS)
    t["zone"] = [next((zone for start, zone in UTILITY_ZONE if name.startswith(start)), None) for name in t["NAME"]]
    t["geometry"] = t.geometry.make_valid()
    return t.dropna(subset=["zone"]).dissolve("zone").reset_index()[["zone", "geometry"]]


def split_zones(rebuild=False):
    """The 20 zones (columns zone, region, geometry) in the map projection."""
    import geopandas as gpd

    if ZONES_FILE.exists() and not rebuild:
        return gpd.read_file(ZONES_FILE).to_crs(MAP_CRS)

    regions = epa_regions()
    counties = gpd.read_file(download(COUNTIES_URL, COUNTIES_ZIP)).to_crs(MAP_CRS)[["GEOID", "NAME", "STUSPS", "geometry"]]
    territories = zone_territories()

    pieces = gpd.overlay(counties, regions, how="intersection", keep_geom_type=True)
    pieces = pieces[pieces.area > 1e6].reset_index(drop=True)                    # drop slivers under 1 sq km
    pieces["piece"] = pieces.index

    # How much of each county piece each zone's utilities cover.
    covered = gpd.overlay(pieces[["piece", "geometry"]], territories, how="intersection", keep_geom_type=True)
    covered["cover"] = covered.area / covered["piece"].map(pieces.area)
    cover = covered.pivot_table(index="piece", columns="zone", values="cover", aggfunc="sum").reindex(pieces.index).fillna(0)

    zone, how = {}, {}
    for i, row in pieces.iterrows():
        if row.region in ("PJM_AP", "PJM_ATSI") and cover.loc[i].get("DUQ", 0) > 0.5:
            zone[i], how[i] = "DUQ", f"Duquesne Light covers {cover.loc[i, 'DUQ']:.0%} of it"
        elif row.region in SINGLE:
            zone[i], how[i] = SINGLE[row.region], "EPA draws this zone on its own"
        else:
            shares = cover.loc[i, MEMBERS[row.region]].sort_values(ascending=False)
            if shares.iloc[0] >= MIN_COVER:
                runner_up = f"; {shares.index[1]} covers {shares.iloc[1]:.0%}" if shares.iloc[1] >= MIN_COVER else ""
                zone[i], how[i] = shares.index[0], f"{shares.index[0]} utilities cover {shares.iloc[0]:.0%} of it{runner_up}"
            else:
                zone[i], how[i] = None, None                                     # settled below

    # A county piece that none of the region's utilities covers takes the zone of its settled neighbours.
    open_rows = [i for i in pieces.index if zone[i] is None]
    while open_rows:
        best = None
        for i in open_rows:
            row = pieces.loc[i]
            near = pieces[(pieces["region"] == row.region) & pieces.index.map(lambda j: zone[j] is not None)]
            near = near[near.intersects(row.geometry.buffer(200))]
            if near.empty:
                continue
            border = near.geometry.buffer(200).intersection(row.geometry.buffer(200)).area
            score = border.groupby(near.index.map(zone)).sum()
            if best is None or score.max() > best[2]:
                best = (i, score.idxmax(), score.max())
        if best is None:                                                         # cut off from every settled piece
            for i in open_rows:
                row = pieces.loc[i]
                settled = pieces[(pieces["region"] == row.region) & pieces.index.map(lambda j: zone[j] is not None)]
                nearest = settled.distance(row.geometry).idxmin()
                zone[i], how[i] = zone[nearest], f"no listed utility covers it; nearest settled county is {zone[nearest]}"
            break
        i, choice, _ = best
        zone[i], how[i] = choice, f"no listed utility covers it; most of its neighbours are {choice}"
        open_rows.remove(i)

    pieces["zone"], pieces["decided_by"] = pd.Series(zone), pd.Series(how)
    zones = pieces.dissolve("zone").reset_index()[["zone", "geometry"]]

    # Water and edge slivers that belong to a region but to no county go to the zone they touch most.
    rest = gpd.overlay(regions, zones, how="difference", keep_geom_type=True).explode(index_parts=False).reset_index(drop=True)
    rest = rest[rest.area > 1e4]
    for part in rest.itertuples():
        allowed = MEMBERS.get(part.region, [SINGLE.get(part.region)]) + ["DUQ"]
        touching = zones[zones["zone"].isin(allowed)]
        overlap = touching.geometry.intersection(part.geometry.buffer(1500)).area
        target = touching.loc[overlap.idxmax(), "zone"] if overlap.max() > 0 else touching.loc[touching.distance(part.geometry).idxmin(), "zone"]
        k = zones.index[zones["zone"] == target][0]
        zones.loc[k, "geometry"] = zones.loc[k, "geometry"].union(part.geometry)
    zones["geometry"] = zones.geometry.buffer(0)
    region_of = {z: reg for reg, members in MEMBERS.items() for z in members} | {z: reg for reg, z in SINGLE.items()} | {"DUQ": "PJM_AP"}
    zones["region"] = zones["zone"].map(region_of)

    ZONES_FILE.parent.mkdir(parents=True, exist_ok=True)
    zones.to_crs(4326).to_file(ZONES_FILE, driver="GeoJSON", COORDINATE_PRECISION=5)
    table = pieces[["STUSPS", "NAME", "GEOID", "region", "zone", "decided_by"]].copy()
    table["sq_km"] = (pieces.area / 1e6).round(0)
    table.sort_values(["region", "STUSPS", "NAME"]).to_csv(ASSIGNMENT_FILE, index=False)
    return zones


if __name__ == "__main__":
    built = split_zones(rebuild=True)
    table = pd.read_csv(ASSIGNMENT_FILE)
    print(f"wrote {ZONES_FILE.name} ({len(built)} zones) and {ASSIGNMENT_FILE.name} ({len(table)} county pieces)")
    grouped = table[table["region"].isin(MEMBERS)]

    def kind(reason):
        if reason.startswith("no listed utility"):
            return "no listed utility covers it: took its neighbours' zone"
        return "two zones' utilities cover it: the larger share won" if ";" in reason else "one zone's utilities cover it"

    print("\nhow county pieces in the four grouped regions were decided:")
    print(grouped["decided_by"].map(kind).value_counts().to_string())
    close = grouped[grouped["decided_by"].str.contains(";")].copy()
    shares = close["decided_by"].str.extractall(r"(\d+)%").astype(int).unstack()
    print("of the two-zone pieces, those where the runner-up covers at least half as much as the winner:",
          int((shares.iloc[:, 1] >= shares.iloc[:, 0] / 2).sum()))
    print("\nzone areas (sq km):", (built.set_index("zone").area / 1e6).round(0).astype(int).sort_values(ascending=False).to_dict())
