# 💧 Greater Lusaka Water Kiosk & Borehole Site Optimizer

Spatial suitability modeling and distance-constrained optimization for siting **water kiosks** and **boreholes** across **Greater Lusaka, Zambia**. The pipeline scores every location in the study area, selects the best sites under spacing rules, and exports the results to GIS software and an interactive Streamlit app.

> 📐 **Coordinate system:** `EPSG:32735` (WGS 84 / UTM Zone 35S)

![Greater Lusaka Water Kiosk Suitability & Selected Sites](assets/lusaka_water_suitability_map.png)

## 📌 At a Glance

| | |
|---|---|
| **Study grid** | `842 x 1016` cells at `~30.46 m` resolution |
| **Valid area of interest** | `420,517` cells (`49.16%` of the grid) |
| **Sites selected** | **75** total: **40** water kiosks and **35** boreholes |
| **Model** | PyTorch `SuitabilityNet`, producing `0.0–1.0` suitability maps |
| **Optimizer** | `scipy.optimize.milp` with a greedy spatial fallback |
| **Outputs** | GeoTIFFs, GeoPackage, CSV, and a Streamlit app |

## 🔬 Methodology

### Pipeline Overview

| Step | Script | Input | Output |
|---|---|---|---|
| 1. Feature preparation | `src/prepare_features.py` | 6 source rasters | `data/processed/features_lusaka.npz` |
| 2. Suitability modeling | `src/train_suitability.py` | Aligned feature stack | `outputs/suitability_lusaka.npz` |
| 3. Site optimization | `src/optimize_sites.py` | Suitability maps | Selected sites (`outputs/selected_water_sites.csv`) |
| 4. GIS export | `src/export_gis.py` | Selected sites and suitability surfaces | GeoTIFFs and `lusaka_water_sites.gpkg` |
| 5. Visualization | `app/streamlit_app.py` | Pipeline outputs | Interactive dashboard |

### 1. Study Grid & Area of Interest
All layers share a common `842 x 1016` grid at `~30.46 m` resolution in `EPSG:32735`. Of the `855,472` cells, `420,517` (`49.16%`) fall inside the area of interest and are valid candidates.

### 2. Feature Engineering (`src/prepare_features.py`)
Six rasters are aligned to the common grid and stacked into one feature array, saved as `data/processed/features_lusaka.npz`:

| Raster | Represents |
|---|---|
| `dem_utm30m.tif` | Elevation |
| `slope_deg.tif` | Terrain slope (degrees) |
| `pop_lusaka.tif` | Population |
| `dist_roads.tif` | Distance to roads |
| `dist_hydro.tif` | Distance to hydrography |
| `bldg_density_500m.tif` | Building density within 500 m |

### 3. Suitability Modeling (`src/train_suitability.py`)
A PyTorch neural network, `SuitabilityNet`, is trained on the feature stack. It outputs separate suitability surfaces for **kiosks** and **boreholes**, each scaled from `0.0` to `1.0`, and saves them to `outputs/suitability_lusaka.npz`.

### 4. Site Optimization (`src/optimize_sites.py`)
Site selection is a constrained optimization problem:

- **Spatial queries:** `scipy.spatial.cKDTree` finds neighboring candidates efficiently.
- **Solver:** `scipy.optimize.milp` (mixed-integer linear programming) selects **40 water kiosks** and **35 boreholes**.
- **Spacing rules:** a minimum distance between sites of the same type (**self-spacing**) and between kiosks and boreholes (**cross-spacing**).
- **Fallback:** if the MILP solve is not available, a greedy spatial heuristic returns a feasible selection.

### 5. GIS Export & Dashboard (`src/export_gis.py`, `app/streamlit_app.py`)
- Exports suitability GeoTIFFs and a GeoPackage (`lusaka_water_sites.gpkg`) for **ArcGIS Pro** and **QGIS**.
- The Streamlit app provides filters, CSV export, and direct PNG download.

## 🚀 Usage

**Browse without cloning:** open the map above, `outputs/selected_water_sites.csv`, and the results below.

**Clone and run the app:**

```powershell
git clone https://github.com/MumbaMumba789/GIS-Analysis.git
cd GIS-Analysis\lusaka-water-optimizer
streamlit run app\streamlit_app.py
```

**Regenerate outputs from the source rasters** (run in order):

```powershell
python src\prepare_features.py
python src\train_suitability.py
python src\optimize_sites.py
python src\export_gis.py
```

## 📊 Results (75 Selected Sites)

**Suitability score**

| Type | Count | Min | Median | Mean | Max | Std |
|---|---:|---:|---:|---:|---:|---:|
| Water Kiosk | 40 | 0.8844 | 0.9226 | 0.9189 | 0.9502 | 0.0199 |
| Borehole | 35 | 0.8331 | 0.8894 | 0.8813 | 0.9251 | 0.0291 |

**Estimated population served (`pop_est`)**

| Type | Min | Median | Mean | Max | Sum |
|---|---:|---:|---:|---:|---:|
| Water Kiosk | 2,386.7 | 11,078.5 | 11,255.9 | 17,240.1 | 450,234.0 |
| Borehole | 3,299.8 | 10,332.3 | 10,631.2 | 17,956.6 | 372,092.1 |

## ⚠️ Limitations

- **Data coverage:** relies on available raster layers, including coarse population cells and sparse road and hydrography coverage in parts of the grid. It does not use hydrogeological logs, borehole yields, or water-table depth.
- **Spatial clustering:** pure score maximization concentrates sites in high-score northern areas.
- **Missing checks:** parcel ownership, contamination setbacks, and permitting are not considered.
- **Solution quality:** fallback mode returns feasible solutions, not proven global optima.

## 🌍 Real-World Applications

- Pre-field screening of candidate kiosk and borehole locations for **utilities, municipalities, and NGOs** in peri-urban and fast-growing areas.
- Works best when combined with ground-truth water points, hydrogeology data, and demand or network layers.

## 📬 Contact

- 📧 **Email:** [mumbaap789@gmail.com](mailto:mumbaap789@gmail.com)
- 💼 **LinkedIn:** [Mumba Mumba](https://www.linkedin.com/in/mumba-mumba-393a2737a/)
