# Lusaka Corridor Airtel 5G Site Suitability & Coverage Gap POC

A multi-criteria GIS site suitability and 750 m coverage gap proof-of-concept (POC) evaluating **Airtel (`MCC 645` / `MNC 1`)** network expansion across the **Lusaka Corridor** (Great East Road, Kabulonga, and Roma; total corridor area **237.00 km²**) in **WGS 1984 UTM Zone 35S (`EPSG:32735`)**.

---

## Map View

![Airtel 5G Site Suitability and Candidate Infill Locations — Lusaka Corridor](Maps/lusaka_5g_suitability_and_sites.png)

---

## Executive Summary

Existing Airtel macro coverage at a **750 m** cell radius already reaches **97.29%** of the corridor's land area (**230.58 km²**) and **99.13%** of its population. Adding all **44 candidate infill sites** (`Suitability >= 7`, zone area `>= 9,000 m²`) increases land coverage to **97.45%** (**230.95 km²**, a **+0.37 km²** net gain) and population coverage to **99.35%** (**+0.22%**).

**Key takeaway:** Macro geographic reach across the corridor is already near-saturated. Candidate sites are best positioned for **5G high-capacity offload and localized dead-zone infill** in dense residential and commercial pockets rather than broad coverage expansion.

---

## Coverage & Zonal Population Tables (750 m Radius)

### 1. Before vs. After Performance Comparison

| Metric                           | Total Study Corridor (`Lusaka_AOI`) | Baseline (Existing Airtel)      | Proposed (+44 Candidate Sites)                      | Net Gain                        |
| :------------------------------- | :---------------------------------- | :------------------------------ | :-------------------------------------------------- | :------------------------------ |
| **Candidate Sites Identified**   | —                                   | —                               | **44 zones / points** (`>= 9,000 m²`, score `>= 7`) | **+44**                         |
| **Raster Cell Count (`30 m`)**   | `263,332`                           | `256,201`                       | `256,607`                                           | **`+406` cells**                |
| **Covered Land Area**            | `237.00 km²` (`236,998,800 m²`)     | `230.58 km²` (`230,580,900 m²`) | `230.95 km²` (`230,946,300 m²`)                     | **`+0.37 km²`** (`+365,400 m²`) |
| **Geographic Area Coverage (%)** | `100.00%`                           | **`97.29%`**                    | **`97.45%`**                                        | **`+0.15%`**                    |
| **WorldPop Zonal Sum (`SUM`)**   | `2,154,203,514`                     | `2,135,467,303`                 | `2,140,275,065`                                     | **`+4,807,762`**                |
| **Population Coverage (%)**      | `100.00%`                           | **`99.13%`**                    | **`99.35%`**                                        | **`+0.22%`**                    |

### 2. Full Zonal Statistics Breakdown

| Dataset                                                   | Cell Count | Area (`m²`)   | Min      | Max         | Range       | Mean       | Std Dev    | Zonal Sum (`SUM`) | Median     | PCT90       |
| :-------------------------------------------------------- | :--------- | :------------ | :------- | :---------- | :---------- | :--------- | :--------- | :---------------- | :--------- | :---------- |
| **Study Corridor (`aoi_zonal_population.csv`)**           | `263,332`  | `236,998,800` | `234.69` | `18,331.86` | `18,097.17` | `8,180.56` | `4,234.04` | `2,154,203,514`   | `8,270.52` | `14,419.30` |
| **Baseline Airtel (`airtel_baseline_population.csv`)**    | `256,201`  | `230,580,900` | `236.33` | `18,331.86` | `18,095.53` | `8,335.12` | `4,150.65` | `2,135,467,303`   | `8,334.77` | `14,489.87` |
| **Proposed +44 Sites (`airtel_proposed_population.csv`)** | `256,607`  | `230,946,300` | `236.33` | `18,331.86` | `18,095.53` | `8,340.67` | `4,151.15` | `2,140,275,065`   | `8,338.79` | `14,501.04` |

---

## Methodology (5-Criteria Weighted Overlay)

Datasets were standardized to `EPSG:32735` at a `30 m` cell resolution, reclassified onto a common suitability scale, and combined in a weighted overlay:

1. **Distance to Existing Airtel Towers (`30%`):** Prioritized coverage gaps and infill spacing (`650–1,300 m`) while avoiding redundant co-location right beside existing sites.
2. **Population Demand (`25%`):** Weighted high-density residential and commuter clusters.
3. **Building Density (`20%`):** Captured urban structure density and localized demand/clutter.
4. **Road Network Proximity (`15%`):** Supported backhaul routing, site accessibility, and road-corridor traffic.
5. **Terrain Slope (`10%`):** Favored flatter terrain (`<= 5°`) to reduce civil works complexity.

---

## Repository Structure & Source Files

```text
Lusaka 5G Suitability Analysis/
├── README.md
├── Maps/
│   └── lusaka_5g_suitability_and_sites.png
└── Outputs/
    ├── airtel_baseline_population.csv
    ├── airtel_proposed_population.csv
    ├── aoi_zonal_population.csv
    ├── candidate sites table.csv
    └── candidate_sites_44.geojson
```

- **Suitability & Candidate Sites Map (PNG):** [`Maps/lusaka_5g_suitability_and_sites.png`](Maps/lusaka_5g_suitability_and_sites.png)
- **Candidate Sites Interactive Map (GeoJSON):** [`Outputs/candidate_sites_44.geojson`](Outputs/candidate_sites_44.geojson)
- **Candidate Sites Attribute Table (CSV):** [`Outputs/candidate sites table.csv`](Outputs/candidate%20sites%20table.csv)
- **Study Corridor Population Table (CSV):** [`Outputs/aoi_zonal_population.csv`](Outputs/aoi_zonal_population.csv)
- **Baseline Airtel Population Table (CSV):** [`Outputs/airtel_baseline_population.csv`](Outputs/airtel_baseline_population.csv)
- **Proposed Airtel Population Table (CSV):** [`Outputs/airtel_proposed_population.csv`](Outputs/airtel_proposed_population.csv)

---

## Data Sources

- **Mobile Network / Cell Tower Records:** Airtel (`MCC 645` / `MNC 1`) tower dataset for the Lusaka study area.
- **Population Data:** WorldPop gridded population dataset.
- **Building Footprints:** OpenBuildings dataset.
- **Road Network:** OpenStreetMap (OSM) road layers.
- **Elevation / Slope:** Digital Elevation Model (DEM) derived slope surface.
- **Study Boundary:** Lusaka Corridor Area of Interest (`Lusaka_AOI`, `237.00 km²`).

---

## Author & Contact

**Mumba Mumba**  
Email: `mumbaap789@gmail.com`

Email me if you have a GIS problem to be solved because anything is spatial.
