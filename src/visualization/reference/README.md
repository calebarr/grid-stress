# Reference tables for the figures

Small tables the figure code reads that are not in the team's shared data folder. Each comes from a public source.

| File | What it is | Source |
|---|---|---|
| `pjm_data_center_load.csv` | Data center load at the July peak, in MW, by year for the four zones PJM reports (DOM, AEP, CE, PS) and their total (`RTO`), 2014 to 2025 | PJM, *2026 Data Center Load Forecast Accuracy Report* workbook, "Historical July Peak" on each zone's sheet. Read from an archived copy: `https://web.archive.org/web/20260703050228id_/https://www.pjm.com/-/media/DotCom/planning/res-adeq/load-forecast/2026-accuracy-report.xlsx` |
| `pjm_capacity_costs.csv` | Yearly cost of PJM's capacity market by delivery year (revenue, weighted average price, cleared capacity), the main auction's price for all of PJM and for Dominion's zone, and the market monitor's estimate of what data center load added | Monitoring Analytics (PJM's independent market monitor): *2026 Quarterly State of the Market Report for PJM: January through September*, Section 5, Tables 5-20 and 5-23, and *Analysis of the 2027/2028 RPM Base Residual Auction, Part A* (January 5, 2026), Table 1. Typed in by hand; `make_figures.py` checks every revenue as price × capacity × days. The `data_center_note` column says where each data center amount comes from |
| `pjm_zones_by_county.geojson` | Outlines of the 20 PJM zones, for the maps and for sharing county population out to zones | Built by `../zone_outlines.py` from three public sources: EPA's IPM v6 regions, U.S. Census county lines, and the Electric Retail Service Territories layer (Oak Ridge National Laboratory for DHS's HIFLD program, snapshot of August 21, 2025) |
| `county_zone_assignment.csv` | Every county piece, the zone it was given, and why | Written by `../zone_outlines.py` alongside the outlines |

PJM does not publish its zone boundaries. The outer edge of each zone here follows EPA's regions; where EPA groups
several zones into one region, the lines between them follow county lines and are approximate.
