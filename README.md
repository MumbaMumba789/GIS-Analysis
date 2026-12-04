# GIS Analysis & Spatial Optimization Portfolio

A geospatial data science, spatial modeling, and infrastructure site-selection portfolio focused on **Greater Lusaka, Zambia** (`EPSG:32735` / WGS 1984 UTM Zone 35S). This repository brings together spatial suitability analysis, mathematical site optimization, GIS layer exports, and interactive visualization workflows.

## Portfolio Projects

### 1. Greater Lusaka Water Kiosk & Borehole Site Optimizer (`lusaka-water-optimizer/`)
An end-to-end spatial modeling and optimization pipeline for siting **water kiosks** and **boreholes** across Greater Lusaka:
- **Spatial Grid:** `842 x 1016` cells (`~30.46 m` resolution), `420,517` valid AOI cells in `EPSG:32735`.
- **Feature Pipeline (`src/prepare_features.py`):** Aligns DEM elevation, slope, population, road distance, hydrography distance, and 500 m building density rasters into a unified feature stack.
- **Suitability Model (`src/train_suitability.py`):** Trains a PyTorch neural network (`SuitabilityNet`) to generate kiosk and borehole suitability surfaces.
- **Spatial Optimizer (`src/optimize_sites.py`):** Uses `scipy.spatial.cKDTree` and `scipy.optimize.milp` (with spatial fallback) to select candidate kiosks and boreholes under minimum self-spacing and cross-spacing rules.
- **GIS Export & App (`src/export_gis.py`, `app/streamlit_app.py`):** Exports GeoTIFFs and a GeoPackage for ArcGIS Pro / QGIS and provides an interactive Streamlit dashboard for filtering and inspecting sites.

### 2. Lusaka Corridor Airtel 5G Site Suitability & Coverage Gap POC (`lusaka network(5G) optimizer/`)
A multi-criteria GIS site suitability and coverage gap proof-of-concept evaluating **Airtel** network suitability and site placement across the Lusaka corridor in `EPSG:32735` using ArcGIS Pro / QGIS spatial layers and analytical outputs.

## Core Tools & Stack
- **Languages & Libraries:** Python, NumPy, Pandas, SciPy, PyTorch, GeoPandas, Rasterio, Matplotlib, Streamlit
- **GIS & Analytics:** ArcGIS Pro, QGIS, PostgreSQL / PostGIS, Microsoft Excel, Power BI

## Contact & Links
- **Email:** mumbaap789@gmail.com
- **LinkedIn:** https://www.linkedin.com/in/mumba-mumba-393a2737a/
- **GitHub:** https://github.com/MumbaMumba789/GIS-Analysis
