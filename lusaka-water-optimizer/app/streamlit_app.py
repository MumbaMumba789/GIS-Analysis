import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
import streamlit as st

BASE_DIR = r"C:\Users\Mumba Mumba\Desktop\lusaka-water-optimizer"
SUIT_NPZ = os.path.join(BASE_DIR, "outputs", "suitability_lusaka.npz")
SITES_CSV = os.path.join(BASE_DIR, "outputs", "selected_water_sites.csv")
FEATURES_NPZ = os.path.join(BASE_DIR, "data", "processed", "features_lusaka.npz")

st.set_page_config(
    page_title="Greater Lusaka Water Site Optimizer",
    page_icon="💧",
    layout="wide",
)


@st.cache_data
def load_outputs(suit_path: str, sites_path: str, feat_path: str):
    suit_data = np.load(suit_path, allow_pickle=True)
    kiosk_map = suit_data["kiosk_suitability"].astype(np.float32)
    borehole_map = suit_data["borehole_suitability"].astype(np.float32)
    aoi_mask = suit_data["aoi_mask"].astype(bool)
    gt = suit_data["geotransform"].astype(np.float64)

    a, b, c, d, e, f = gt
    rows, cols = np.where(aoi_mask)
    x_min = float(c + 0.5 * a)
    x_max = float(c + (kiosk_map.shape[1] - 0.5) * a)
    y_min = float(f + (kiosk_map.shape[0] - 0.5) * e)
    y_max = float(f + 0.5 * e)
    extent = (x_min, x_max, min(y_min, y_max), max(y_min, y_max))

    sites_df = pd.read_csv(sites_path) if os.path.exists(sites_path) else pd.DataFrame()

    raw_tensor = None
    feature_names = []
    if os.path.exists(feat_path):
        fdata = np.load(feat_path, allow_pickle=True)
        raw_tensor = fdata["raw_tensor"].astype(np.float32)
        feature_names = [str(x) for x in fdata["feature_names"]]

    return {
        "kiosk_map": kiosk_map,
        "borehole_map": borehole_map,
        "aoi_mask": aoi_mask,
        "extent": extent,
        "rows": rows,
        "cols": cols,
        "sites_df": sites_df,
        "raw_tensor": raw_tensor,
        "feature_names": feature_names,
    }


def compute_min_spacing_m(df: pd.DataFrame) -> float | None:
    if df is None or len(df) < 2:
        return None
    coords = df[["utm_x", "utm_y"]].to_numpy()
    dmat = cdist(coords, coords)
    np.fill_diagonal(dmat, np.inf)
    return float(dmat.min())


def main():
    st.title("Greater Lusaka Water Kiosk & Borehole Site Optimizer")
    st.caption("Projected Grid: WGS 1984 UTM Zone 35S (EPSG:32735) · ~30.46 m cells")

    if not os.path.exists(SUIT_NPZ):
        st.error(f"Suitability file not found at `{SUIT_NPZ}`. Run Step 2 first.")
        return

    data = load_outputs(SUIT_NPZ, SITES_CSV, FEATURES_NPZ)
    sites_df = data["sites_df"]

    # Sidebar controls
    st.sidebar.header("Map & Filter Controls")
    layer_choice = st.sidebar.radio(
        "Suitability Surface",
        options=["Water Kiosk Suitability", "Borehole Suitability"],
        index=0,
    )

    if layer_choice == "Water Kiosk Suitability":
        suit_grid = data["kiosk_map"]
        cmap_name = "YlGnBu"
        score_col = "kiosk_suitability"
    else:
        suit_grid = data["borehole_map"]
        cmap_name = "PuBuGn"
        score_col = "borehole_suitability"

    min_suit_filter = st.sidebar.slider(
        "Minimum Suitability Score Filter",
        min_value=0.0,
        max_value=1.0,
        value=0.50,
        step=0.05,
    )

    site_types_available = (
        sorted(sites_df["site_type"].unique().tolist())
        if not sites_df.empty and "site_type" in sites_df.columns
        else []
    )
    selected_types = st.sidebar.multiselect(
        "Facility Types to Display",
        options=site_types_available,
        default=site_types_available,
    )

    filtered_sites = pd.DataFrame()
    if not sites_df.empty:
        filtered_sites = sites_df.copy()
        if selected_types:
            filtered_sites = filtered_sites[filtered_sites["site_type"].isin(selected_types)]
        if score_col in filtered_sites.columns:
            filtered_sites = filtered_sites[filtered_sites[score_col] >= min_suit_filter]

    # Top KPI cards
    valid_vals = suit_grid[np.isfinite(suit_grid)]
    kiosk_count = int((sites_df["site_type"] == "water_kiosk").sum()) if not sites_df.empty else 0
    bh_count = int((sites_df["site_type"] == "borehole").sum()) if not sites_df.empty else 0

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("AOI Suitability Mean", f"{np.mean(valid_vals):.3f}" if valid_vals.size else "N/A")
    col2.metric("AOI Suitability Max", f"{np.max(valid_vals):.3f}" if valid_vals.size else "N/A")
    col3.metric("Selected Kiosks / Boreholes", f"{kiosk_count} / {bh_count}")
    min_sp = compute_min_spacing_m(filtered_sites)
    col4.metric("Min Pairwise Spacing", f"{min_sp:,.0f} m" if min_sp is not None else "N/A")

    # Map & breakdown tabs
    tab_map, tab_table, tab_features = st.tabs(
        ["Suitability & Sites Map", "Selected Sites Table", "Raster Feature Snapshot"]
    )

    with tab_map:
        masked_grid = np.ma.masked_invalid(suit_grid)
        fig, ax = plt.subplots(figsize=(9, 7))
        im = ax.imshow(
            masked_grid,
            extent=data["extent"],
            origin="upper",
            cmap=cmap_name,
            vmin=0.0,
            vmax=1.0,
        )
        cbar = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
        cbar.set_label(layer_choice)

        if not filtered_sites.empty:
            k_sub = filtered_sites[filtered_sites["site_type"] == "water_kiosk"]
            b_sub = filtered_sites[filtered_sites["site_type"] == "borehole"]

            if not k_sub.empty:
                ax.scatter(
                    k_sub["utm_x"],
                    k_sub["utm_y"],
                    c="#E63946",
                    marker="^",
                    s=70,
                    edgecolors="black",
                    linewidths=0.7,
                    label=f"Water Kiosks (n={len(k_sub)})",
                )
            if not b_sub.empty:
                ax.scatter(
                    b_sub["utm_x"],
                    b_sub["utm_y"],
                    c="#FFB703",
                    marker="o",
                    s=65,
                    edgecolors="black",
                    linewidths=0.7,
                    label=f"Boreholes (n={len(b_sub)})",
                )
            ax.legend(loc="lower right", frameon=True)

        ax.set_title(f"{layer_choice} & Selected Sites (min score >= {min_suit_filter:.2f})")
        ax.set_xlabel("UTM Easting (m, EPSG:32735)")
        ax.set_ylabel("UTM Northing (m, EPSG:32735)")
        ax.ticklabel_format(style="plain", useOffset=False)
        plt.tight_layout()
        st.pyplot(fig, use_container_width=True)

    with tab_table:
        if filtered_sites.empty:
            st.info("No sites match the current filters.")
        else:
            st.dataframe(filtered_sites, use_container_width=True, hide_index=True)
            csv_bytes = filtered_sites.to_csv(index=False).encode("utf-8")
            st.download_button(
                label="Download Filtered Sites CSV",
                data=csv_bytes,
                file_name="filtered_lusaka_water_sites.csv",
                mime="text/csv",
            )

    with tab_features:
        if data["raw_tensor"] is not None and data["feature_names"]:
            feat_choice = st.selectbox("Inspect Input Feature Band", options=data["feature_names"])
            f_idx = data["feature_names"].index(feat_choice)
            band = data["raw_tensor"][f_idx].copy()
            band[~data["aoi_mask"]] = np.nan
            band_valid = band[np.isfinite(band)]

            c_a, c_b, c_c = st.columns(3)
            c_a.metric("Min", f"{np.min(band_valid):.2f}" if band_valid.size else "N/A")
            c_b.metric("Median", f"{np.median(band_valid):.2f}" if band_valid.size else "N/A")
            c_c.metric("Max", f"{np.max(band_valid):.2f}" if band_valid.size else "N/A")

            fig2, ax2 = plt.subplots(figsize=(8, 5.5))
            im2 = ax2.imshow(
                np.ma.masked_invalid(band),
                extent=data["extent"],
                origin="upper",
                cmap="viridis",
            )
            fig2.colorbar(im2, ax=ax2, fraction=0.046, pad=0.04).set_label(feat_choice)
            ax2.set_title(f"Input Feature: {feat_choice}")
            ax2.set_xlabel("UTM Easting (m)")
            ax2.set_ylabel("UTM Northing (m)")
            ax2.ticklabel_format(style="plain", useOffset=False)
            plt.tight_layout()
            st.pyplot(fig2, use_container_width=True)
        else:
            st.info("`features_lusaka.npz` not available for band inspection.")


if __name__ == "__main__":
    main()