# Greater Lusaka Water Kiosk & Borehole Site Optimizer

End-to-end geospatial modeling, spatial optimization, GIS export, and interactive visualization workflow for siting **water kiosks** and **boreholes** across **Greater Lusaka** (`EPSG:32735` / WGS 1984 UTM Zone 35S).

## Grid & Spatial Inputs
- **Coordinate Reference System:** `EPSG:32735` (UTM Zone 35S)
- **Raster Grid:** `842 x 1016` cells (`~30.46 m` resolution), with `420,517` valid AOI cells
- **Feature Stack (`data/processed/features_lusaka.npz`):**
  - `dem_utm30m.tif` (elevation)
  - `slope_deg.tif` (terrain slope in degrees)
  - `pop_lusaka.tif` (population)
  - `dist_roads.tif` (distance to roads)
  - `dist_hydro.tif` (distance to hydrography/waterways)
  - `bldg_density_500m.tif` (500 m building density)

## Pipeline Structure
1. **Feature Preparation (`src/prepare_features.py`):** Aligns and reprojects all six rasters onto the reference DEM grid and saves `features_lusaka.npz`.
2. **Suitability Modeling (`src/train_suitability.py`):** Trains a PyTorch MLP (`SuitabilityNet`) to predict kiosk and borehole suitability surfaces (`outputs/suitability_lusaka.npz`) and saves weights (`models/suitability_mlp.pt`).
3. **Spatial Optimization (`src/optimize_sites.py`):** Uses `scipy.spatial.cKDTree` and `scipy.optimize.milp` (with spatial fallback) to select candidate kiosks and boreholes under minimum spacing rules, writing `outputs/selected_water_sites.csv` and `outputs/optimized_sites_lusaka.npz`.
4. **GIS Export (`src/export_gis.py`):** Exports georeferenced suitability GeoTIFFs and a site GeoPackage (`outputs/gis/lusaka_water_sites.gpkg`) in `EPSG:32735` for ArcGIS Pro / QGIS.
5. **Interactive Dashboard (`app/streamlit_app.py`):** Streamlit web app for exploring suitability maps, filtering selected sites, and inspecting raster bands.

## Running the App
```powershell
streamlit run app\streamlit_app.py
