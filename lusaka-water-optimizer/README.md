# Greater Lusaka Water Kiosk & Borehole Site Optimizer

Spatial suitability modeling, distance-constrained site optimization, GIS export, and Streamlit visualization for **water kiosks** and **boreholes** across **Greater Lusaka, Zambia** (`EPSG:32735` / WGS 84 UTM Zone 35S).

![Greater Lusaka Water Kiosk Suitability & Selected Sites](assets/lusaka_water_suitability_map.png)

## Methodology

- **Grid & AOI:** `842 x 1016` grid at `~30.46 m` resolution (`420,517` valid AOI cells, `49.16%`) in `EPSG:32735`.
- **Features (`src/prepare_features.py`):** Aligns 6 rasters (`dem_utm30m.tif`, `slope_deg.tif`, `pop_lusaka.tif`, `dist_roads.tif`, `dist_hydro.tif`, `bldg_density_500m.tif`) into `data/processed/features_lusaka.npz`.
- **Suitability (`src/train_suitability.py`):** Trains a PyTorch `SuitabilityNet` model to generate `0.0–1.0` kiosk and borehole suitability maps (`outputs/suitability_lusaka.npz`).
- **Optimization (`src/optimize_sites.py`):** Uses `scipy.spatial.cKDTree` and `scipy.optimize.milp` (with greedy spatial fallback) to select **40 water kiosks** and **35 boreholes** under minimum self-spacing and cross-spacing rules.
- **GIS & App (`src/export_gis.py`, `app/streamlit_app.py`):** Exports GeoTIFFs and a GeoPackage (`lusaka_water_sites.gpkg`) for ArcGIS Pro / QGIS, and provides a Streamlit app with filters, CSV export, and direct PNG download.

## Usage

- **View on GitHub:** Inspect the map preview, `outputs/selected_water_sites.csv`, and the results below without cloning.
- **Clone & run:**

  ```powershell
  git clone https://github.com/MumbaMumba789/GIS-Analysis.git
  cd GIS-Analysis\lusaka-water-optimizer
  streamlit run app\streamlit_app.py
  ```

- **Regenerate outputs from source rasters** by running these scripts in order:

  ```powershell
  python src\prepare_features.py
  python src\train_suitability.py
  python src\optimize_sites.py
  python src\export_gis.py
  ```

## Results (75 Selected Sites)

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

## Limitations & Real-Data Applications

**Limitations**

- Relies on available raster layers (including coarse population cells and sparse road/hydrography coverage in parts of the grid) rather than hydrogeological logs, borehole yields, or water-table depth.
- Pure score maximization clusters sites in high-score northern areas.
- Omits parcel, contamination-setback, and permitting checks.
- Fallback mode finds feasible solutions, not proven globally optimal ones.

**Useful on real data**

- Effective for pre-field screening of candidate kiosk and borehole locations for utilities, municipalities, and NGOs in peri-urban or growing areas.
- Best paired with ground-truth water points, hydrogeology data, and demand/network layers.

## Contact

- Email: mumbaap789@gmail.com
- LinkedIn: [Mumba Mumba](https://www.linkedin.com/in/mumba-mumba-393a2737a/)
