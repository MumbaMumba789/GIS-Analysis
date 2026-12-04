import os

try:
    import pyproj

    proj_dir = pyproj.datadir.get_data_dir()
    if proj_dir and os.path.isdir(proj_dir):
        os.environ["PROJ_LIB"] = proj_dir
        os.environ["PROJ_DATA"] = proj_dir
except Exception:
    pass

import numpy as np
import rasterio
from rasterio.warp import Resampling, reproject

BASE_DIR = r"C:\Users\Mumba Mumba\Desktop\lusaka-water-optimizer"
PROCESSED_DIR = os.path.join(BASE_DIR, "data", "processed")
ALIGNED_DIR = os.path.join(PROCESSED_DIR, "aligned_30m")
os.makedirs(ALIGNED_DIR, exist_ok=True)

REF_DEM = os.path.join(PROCESSED_DIR, "dem_utm30m.tif")
OUT_NPZ = os.path.join(PROCESSED_DIR, "features_lusaka.npz")

FEATURE_SPECS = [
    ("dem", "dem_utm30m.tif", Resampling.nearest, False),
    ("slope", "slope_deg.tif", Resampling.bilinear, False),
    ("pop", "pop_lusaka.tif", Resampling.bilinear, True),
    ("dist_roads", "dist_roads.tif", Resampling.bilinear, True),
    ("dist_hydro", "dist_hydro.tif", Resampling.bilinear, True),
    ("bldg_density", "bldg_density_500m.tif", Resampling.bilinear, True),
]

OUT_NODATA = -9999.0


def read_clean_source(path):
    with rasterio.open(path) as src:
        arr = src.read(1).astype(np.float64)
        nodata = src.nodata
        transform = src.transform
        crs = src.crs

    valid = np.isfinite(arr) & (arr > -1e20) & (arr < 1e20)
    if nodata is not None and np.isfinite(nodata):
        valid &= ~np.isclose(arr, nodata, rtol=1e-5, atol=1e-5)

    clean = np.where(valid, arr, np.nan)
    return clean, valid, transform, crs


def main():
    with rasterio.open(REF_DEM) as ref:
        dst_shape = (ref.height, ref.width)
        dst_transform = ref.transform
        dst_crs = ref.crs

    raw_stack = []
    valid_stack = []
    feature_names = []

    print("=== Reprojecting & Aligning to Reference DEM Grid ===")
    for feat_name, fname, resampling_method, use_log1p in FEATURE_SPECS:
        src_path = os.path.join(PROCESSED_DIR, fname)
        if not os.path.exists(src_path):
            raise FileNotFoundError(f"Missing source raster: {src_path}")

        src_clean, src_valid, src_transform, src_crs = read_clean_source(src_path)

        nz = src_clean[src_valid & (src_clean != 0)]
        nz_info = (
            f"nonzero={nz.size} (min={nz.min():.3f}, max={nz.max():.3f})"
            if nz.size > 0
            else "all-zero-or-nodata"
        )

        dst_arr = np.full(dst_shape, np.nan, dtype=np.float64)
        reproject(
            source=src_clean,
            destination=dst_arr,
            src_transform=src_transform,
            src_crs=src_crs,
            src_nodata=np.nan,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            dst_nodata=np.nan,
            resampling=resampling_method,
        )

        aligned_path = os.path.join(ALIGNED_DIR, fname)
        profile = {
            "driver": "GTiff",
            "dtype": "float32",
            "width": dst_shape[1],
            "height": dst_shape[0],
            "count": 1,
            "crs": dst_crs,
            "transform": dst_transform,
            "nodata": OUT_NODATA,
            "compress": "lzw",
        }
        with rasterio.open(aligned_path, "w", **profile) as dst:
            to_write = np.where(np.isfinite(dst_arr), dst_arr, OUT_NODATA).astype(np.float32)
            dst.write(to_write, 1)

        is_valid = np.isfinite(dst_arr)
        raw_stack.append(dst_arr)
        valid_stack.append(is_valid)
        feature_names.append(feat_name)

        print(f"  {fname:22s} | aligned_valid={is_valid.sum():7d}/{dst_arr.size} | {nz_info}")

    raw_tensor = np.stack(raw_stack, axis=0)
    per_band_valid = np.stack(valid_stack, axis=0)

    aoi_mask = per_band_valid[0]
    all_bands_valid = np.all(per_band_valid, axis=0)

    print(f"\nDEM AOI valid cells: {aoi_mask.sum()} / {aoi_mask.size} ({100.0 * aoi_mask.mean():.2f}%)")
    print(
        f"All-6-bands valid cells: {all_bands_valid.sum()} / {all_bands_valid.size} "
        f"({100.0 * all_bands_valid.mean():.2f}%)"
    )

    norm_tensor = np.zeros_like(raw_tensor, dtype=np.float32)
    means = np.zeros(len(FEATURE_SPECS), dtype=np.float32)
    stds = np.ones(len(FEATURE_SPECS), dtype=np.float32)

    print("\n=== Feature Statistics Over AOI ===")
    for idx, (feat_name, _, _, use_log1p) in enumerate(FEATURE_SPECS):
        band = raw_tensor[idx].copy()
        mask = aoi_mask & np.isfinite(band)

        if use_log1p:
            band_pos = np.where(np.isfinite(band), np.maximum(band, 0.0), np.nan)
            transformed = np.log1p(band_pos)
        else:
            transformed = band

        vals = transformed[mask]
        mu = float(np.mean(vals))
        sd = float(np.std(vals))
        if sd < 1e-8:
            sd = 1.0

        means[idx] = mu
        stds[idx] = sd

        z_band = np.zeros(dst_shape, dtype=np.float32)
        z_band[mask] = ((transformed[mask] - mu) / sd).astype(np.float32)
        norm_tensor[idx] = z_band

        raw_vals = raw_tensor[idx][mask]
        print(
            f"  {feat_name:14s} | raw=[{raw_vals.min():9.2f}, {raw_vals.max():9.2f}] | "
            f"log1p={str(use_log1p):5s} | mean={mu:8.3f} | std={sd:8.3f}"
        )

    gt_tuple = tuple(
        float(x)
        for x in (
            dst_transform.a,
            dst_transform.b,
            dst_transform.c,
            dst_transform.d,
            dst_transform.e,
            dst_transform.f,
        )
    )
    crs_wkt = dst_crs.to_wkt() if dst_crs else ""

    np.savez_compressed(
        OUT_NPZ,
        raw_tensor=raw_tensor.astype(np.float32),
        norm_tensor=norm_tensor,
        aoi_mask=aoi_mask.astype(np.uint8),
        all_bands_valid=all_bands_valid.astype(np.uint8),
        feature_names=np.array(feature_names),
        means=means,
        stds=stds,
        geotransform=np.array(gt_tuple, dtype=np.float64),
        crs_wkt=np.array(crs_wkt),
    )
    print(f"\nSaved Step 1 feature dataset to: {OUT_NPZ}")


if __name__ == "__main__":
    main()