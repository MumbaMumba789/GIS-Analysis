import os

try:
    import pyproj

    proj_dir = pyproj.datadir.get_data_dir()
    if proj_dir and os.path.isdir(proj_dir):
        os.environ["PROJ_LIB"] = proj_dir
        os.environ["PROJ_DATA"] = proj_dir
except Exception:
    pass

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.crs import CRS
from rasterio.transform import Affine

BASE_DIR = r"C:\Users\Mumba Mumba\Desktop\lusaka-water-optimizer"
SUIT_NPZ = os.path.join(BASE_DIR, "outputs", "suitability_lusaka.npz")
SITES_CSV = os.path.join(BASE_DIR, "outputs", "selected_water_sites.csv")
GIS_OUT_DIR = os.path.join(BASE_DIR, "outputs", "gis")
os.makedirs(GIS_OUT_DIR, exist_ok=True)

OUT_NODATA = -9999.0


def write_raster(path: str, arr: np.ndarray, transform: Affine, crs: CRS):
    height, width = arr.shape
    profile = {
        "driver": "GTiff",
        "dtype": "float32",
        "width": width,
        "height": height,
        "count": 1,
        "crs": crs,
        "transform": transform,
        "nodata": OUT_NODATA,
        "compress": "lzw",
    }
    clean = np.where(np.isfinite(arr), arr, OUT_NODATA).astype(np.float32)
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(clean, 1)


def main():
    suit_data = np.load(SUIT_NPZ, allow_pickle=True)
    gt = suit_data["geotransform"]
    transform = Affine(gt[0], gt[1], gt[2], gt[3], gt[4], gt[5])

    crs_wkt = str(suit_data["crs_wkt"])
    crs = CRS.from_wkt(crs_wkt) if crs_wkt else CRS.from_epsg(32735)

    kiosk_tif = os.path.join(GIS_OUT_DIR, "kiosk_suitability_30m.tif")
    borehole_tif = os.path.join(GIS_OUT_DIR, "borehole_suitability_30m.tif")

    write_raster(kiosk_tif, suit_data["kiosk_suitability"], transform, crs)
    write_raster(borehole_tif, suit_data["borehole_suitability"], transform, crs)
    print(f"Exported GeoTIFFs:\n  - {kiosk_tif}\n  - {borehole_tif}")

    if os.path.exists(SITES_CSV):
        df = pd.read_csv(SITES_CSV)
        gdf = gpd.GeoDataFrame(
            df,
            geometry=gpd.points_from_xy(df["utm_x"], df["utm_y"]),
            crs=crs,
        )
        gpkg_path = os.path.join(GIS_OUT_DIR, "lusaka_water_sites.gpkg")
        gdf.to_file(gpkg_path, layer="selected_sites", driver="GPKG")
        print(f"Exported vector layer:\n  - {gpkg_path} (layer='selected_sites', count={len(gdf)})")
    else:
        print(f"Sites CSV not found at {SITES_CSV}; skipped vector export.")


if __name__ == "__main__":
    main()