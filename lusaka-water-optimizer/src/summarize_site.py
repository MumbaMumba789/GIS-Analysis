import os
import numpy as np
import pandas as pd
from scipy.spatial.distance import pdist, cdist

BASE_DIR = r"C:\Users\Mumba Mumba\Desktop\lusaka-water-optimizer"
SITES_CSV = os.path.join(BASE_DIR, "outputs", "selected_water_sites.csv")


def main():
    df = pd.read_csv(SITES_CSV)
    kiosks = df[df["site_type"] == "water_kiosk"].copy()
    boreholes = df[df["site_type"] == "borehole"].copy()

    print("=== 1. PORTFOLIO OVERVIEW ===")
    summary_rows = []
    for label, sub, suit_col in [
        ("Water Kiosks", kiosks, "kiosk_suitability"),
        ("Boreholes", boreholes, "borehole_suitability"),
    ]:
        coords = sub[["utm_x", "utm_y"]].to_numpy()
        dmat = cdist(coords, coords)
        np.fill_diagonal(dmat, np.inf)
        nn_dists = dmat.min(axis=1)

        summary_rows.append({
            "Facility Type": label,
            "Count": len(sub),
            "Min Suit.": round(sub[suit_col].min(), 3),
            "Mean Suit.": round(sub[suit_col].mean(), 3),
            "Max Suit.": round(sub[suit_col].max(), 3),
            "Mean Pop/Cell": round(sub["pop_est"].mean(), 1),
            "Total Cell Pop": round(sub["pop_est"].sum(), 0),
            "Min Spacing (m)": round(nn_dists.min(), 1),
            "Mean NN Dist (m)": round(nn_dists.mean(), 1),
        })

    print(pd.DataFrame(summary_rows).to_string(index=False))

    # Cross-type spacing check (kiosk to nearest borehole)
    k_coords = kiosks[["utm_x", "utm_y"]].to_numpy()
    b_coords = boreholes[["utm_x", "utm_y"]].to_numpy()
    cross_dmat = cdist(k_coords, b_coords)
    print(
        f"\nCross-type spacing (Kiosk <-> Borehole): "
        f"min={cross_dmat.min():.1f} m | median={np.median(cross_dmat):.1f} m"
    )

    print("\n=== 2. TOP 5 WATER KIOSKS ===")
    print(
        kiosks.sort_values("kiosk_suitability", ascending=False)
        .head(5)[["site_id", "utm_x", "utm_y", "kiosk_suitability", "pop_est"]]
        .to_string(index=False)
    )

    print("\n=== 3. TOP 5 BOREHOLES ===")
    print(
        boreholes.sort_values("borehole_suitability", ascending=False)
        .head(5)[["site_id", "utm_x", "utm_y", "borehole_suitability", "pop_est"]]
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()