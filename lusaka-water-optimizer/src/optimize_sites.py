import os
import time
import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.spatial import cKDTree

BASE_DIR = r"C:\Users\Mumba Mumba\Desktop\lusaka-water-optimizer"
FEATURES_PATH = os.path.join(BASE_DIR, "data", "processed", "features_lusaka.npz")
SUIT_PATH = os.path.join(BASE_DIR, "outputs", "suitability_lusaka.npz")
OUT_CSV = os.path.join(BASE_DIR, "outputs", "selected_water_sites.csv")
OUT_NPZ = os.path.join(BASE_DIR, "outputs", "optimized_sites_lusaka.npz")

# Tunable planning parameters (UTM meters)
N_KIOSKS = 40
N_BOREHOLES = 35
MIN_KIOSK_DIST_M = 1200.0
MIN_BOREHOLE_DIST_M = 1500.0
MIN_CROSS_DIST_M = 600.0

# Speed controls
MAX_CANDIDATES_PER_TYPE = 700
CANDIDATE_PREFILTER_DIST_M = 300.0
MILP_TIME_LIMIT_SEC = 15.0


def pixel_to_utm(rows: np.ndarray, cols: np.ndarray, gt: np.ndarray):
    # Affine transform: x = c + col * a + row * b; y = f + col * d + row * e
    a, b, c, d, e, f = gt
    x_utm = c + (cols + 0.5) * a + (rows + 0.5) * b
    y_utm = f + (cols + 0.5) * d + (rows + 0.5) * e
    return x_utm, y_utm


def prefilter_candidates(aoi_rows: np.ndarray, aoi_cols: np.ndarray,
                       scores: np.ndarray, gt: np.ndarray,
                       max_count: int, min_sep_m: float):
    order = np.argsort(-scores)
    kept_indices = []
    kept_coords = []

    xs, ys = pixel_to_utm(aoi_rows[order], aoi_cols[order], gt)
    coords_sorted = np.column_stack([xs, ys])

    for pos, idx in enumerate(order):
        pt = coords_sorted[pos]
        if kept_coords:
            dists = np.linalg.norm(np.array(kept_coords) - pt, axis=1)
            if np.any(dists < min_sep_m):
                continue
        kept_indices.append(int(idx))
        kept_coords.append(pt)
        if len(kept_indices) >= max_count:
            break

    kept_arr = np.array(kept_indices, dtype=int)
    kx, ky = pixel_to_utm(aoi_rows[kept_arr], aoi_cols[kept_arr], gt)
    return kept_arr, np.column_stack([kx, ky])


def greedy_fallback(coords: np.ndarray, scores: np.ndarray, k_target: int, min_self_dist: float,
                    blocked_coords: np.ndarray | None = None, min_cross_dist: float = 0.0):
    order = np.argsort(-scores)
    selected_idx = []
    for idx in order:
        pt = coords[idx]
        if selected_idx:
            sel_pts = coords[selected_idx]
            dists = np.linalg.norm(sel_pts - pt, axis=1)
            if np.any(dists < min_self_dist):
                continue
        if blocked_coords is not None and len(blocked_coords) > 0:
            cdists = np.linalg.norm(blocked_coords - pt, axis=1)
            if np.any(cdists < min_cross_dist):
                continue
        selected_idx.append(int(idx))
        if len(selected_idx) >= k_target:
            break
    return np.array(selected_idx, dtype=int)


def solve_milp_two_type(k_coords, k_scores, b_coords, b_scores,
                        n_k, n_b, d_kk, d_bb, d_kb, time_limit_sec=15.0):
    nk = len(k_scores)
    nb = len(b_scores)
    n_vars = nk + nb

    c = np.concatenate([-k_scores, -b_scores])
    integrality = np.ones(n_vars, dtype=int)
    bounds = Bounds(lb=np.zeros(n_vars), ub=np.ones(n_vars))

    rows_list = []
    lbs = []
    ubs = []

    row_k = np.zeros(n_vars)
    row_k[:nk] = 1.0
    rows_list.append(row_k)
    lbs.append(0.0)
    ubs.append(float(n_k))

    row_b = np.zeros(n_vars)
    row_b[nk:] = 1.0
    rows_list.append(row_b)
    lbs.append(0.0)
    ubs.append(float(n_b))

    tree_k = cKDTree(k_coords)
    for i, j in tree_k.query_pairs(r=d_kk):
        r = np.zeros(n_vars)
        r[i] = 1.0
        r[j] = 1.0
        rows_list.append(r)
        lbs.append(0.0)
        ubs.append(1.0)

    tree_b = cKDTree(b_coords)
    for i, j in tree_b.query_pairs(r=d_bb):
        r = np.zeros(n_vars)
        r[nk + i] = 1.0
        r[nk + j] = 1.0
        rows_list.append(r)
        lbs.append(0.0)
        ubs.append(1.0)

    tree_kb = cKDTree(b_coords)
    neighbors = tree_kb.query_ball_point(k_coords, r=d_kb)
    for i, j_list in enumerate(neighbors):
        for j in j_list:
            r = np.zeros(n_vars)
            r[i] = 1.0
            r[nk + j] = 1.0
            rows_list.append(r)
            lbs.append(0.0)
            ubs.append(1.0)

    A = np.vstack(rows_list)
    print(f"MILP built: {n_vars} binary variables, {A.shape[0]} constraints.")

    res = milp(
        c=c,
        integrality=integrality,
        bounds=bounds,
        constraints=LinearConstraint(A, lbs, ubs),
        options={"time_limit": float(time_limit_sec)},
    )
    if not res.success or res.x is None:
        return None, None

    x = res.x
    k_sel = np.where(x[:nk] > 0.5)[0]
    b_sel = np.where(x[nk:] > 0.5)[0]
    return k_sel, b_sel


def main():
    t0 = time.perf_counter()

    feat_data = np.load(FEATURES_PATH, allow_pickle=True)
    suit_data = np.load(SUIT_PATH, allow_pickle=True)

    raw_tensor = feat_data["raw_tensor"]
    aoi_mask = suit_data["aoi_mask"].astype(bool)
    gt = feat_data["geotransform"]

    kiosk_map = suit_data["kiosk_suitability"]
    borehole_map = suit_data["borehole_suitability"]
    pop_map = np.where(np.isfinite(raw_tensor[2]), np.maximum(raw_tensor[2], 0.0), 0.0)

    aoi_rows, aoi_cols = np.where(aoi_mask)
    k_vals = kiosk_map[aoi_rows, aoi_cols]
    b_vals = borehole_map[aoi_rows, aoi_cols]
    p_vals = pop_map[aoi_rows, aoi_cols]

    p_norm = p_vals / (np.max(p_vals) + 1e-8)
    k_rank_score = k_vals + 0.05 * p_norm
    b_rank_score = b_vals + 0.05 * p_norm

    k_cand_idx, k_coords = prefilter_candidates(
        aoi_rows, aoi_cols, k_rank_score, gt, MAX_CANDIDATES_PER_TYPE, CANDIDATE_PREFILTER_DIST_M
    )
    b_cand_idx, b_coords = prefilter_candidates(
        aoi_rows, aoi_cols, b_rank_score, gt, MAX_CANDIDATES_PER_TYPE, CANDIDATE_PREFILTER_DIST_M
    )

    k_scores = k_rank_score[k_cand_idx]
    b_scores = b_rank_score[b_cand_idx]

    k_sel, b_sel = solve_milp_two_type(
        k_coords, k_scores, b_coords, b_scores,
        N_KIOSKS, N_BOREHOLES, MIN_KIOSK_DIST_M, MIN_BOREHOLE_DIST_M, MIN_CROSS_DIST_M,
        time_limit_sec=MILP_TIME_LIMIT_SEC,
    )

    solver_used = "scipy.optimize.milp"
    if k_sel is None or b_sel is None:
        solver_used = "greedy_spatial_fallback"
        k_sel = greedy_fallback(k_coords, k_scores, N_KIOSKS, MIN_KIOSK_DIST_M)
        b_sel = greedy_fallback(
            b_coords, b_scores, N_BOREHOLES, MIN_BOREHOLE_DIST_M,
            blocked_coords=k_coords[k_sel], min_cross_dist=MIN_CROSS_DIST_M
        )

    records = []
    for rank, idx in enumerate(k_sel, start=1):
        aoi_i = k_cand_idx[idx]
        r_idx = int(aoi_rows[aoi_i])
        c_idx = int(aoi_cols[aoi_i])
        records.append({
            "site_id": f"KIOSK_{rank:02d}",
            "site_type": "water_kiosk",
            "row": r_idx,
            "col": c_idx,
            "utm_x": float(k_coords[idx, 0]),
            "utm_y": float(k_coords[idx, 1]),
            "kiosk_suitability": float(kiosk_map[r_idx, c_idx]),
            "borehole_suitability": float(borehole_map[r_idx, c_idx]),
            "pop_est": float(pop_map[r_idx, c_idx]),
        })

    for rank, idx in enumerate(b_sel, start=1):
        aoi_i = b_cand_idx[idx]
        r_idx = int(aoi_rows[aoi_i])
        c_idx = int(aoi_cols[aoi_i])
        records.append({
            "site_id": f"BH_{rank:02d}",
            "site_type": "borehole",
            "row": r_idx,
            "col": c_idx,
            "utm_x": float(b_coords[idx, 0]),
            "utm_y": float(b_coords[idx, 1]),
            "kiosk_suitability": float(kiosk_map[r_idx, c_idx]),
            "borehole_suitability": float(borehole_map[r_idx, c_idx]),
            "pop_est": float(pop_map[r_idx, c_idx]),
        })

    df = pd.DataFrame(records)
    df.to_csv(OUT_CSV, index=False)
    np.savez_compressed(
        OUT_NPZ,
        selected_rows=df["row"].to_numpy(),
        selected_cols=df["col"].to_numpy(),
        utm_x=df["utm_x"].to_numpy(),
        utm_y=df["utm_y"].to_numpy(),
        site_types=df["site_type"].to_numpy(),
        geotransform=gt,
        crs_wkt=feat_data["crs_wkt"],
    )

    elapsed = time.perf_counter() - t0
    print(f"Finished in {elapsed:.2f}s | Solver used: {solver_used}")
    print(f"Selected {len(k_sel)} water kiosks and {len(b_sel)} boreholes.")
    print(f"Saved site table to: {OUT_CSV}")
    print(f"Saved spatial site data to: {OUT_NPZ}")
    if not df.empty:
        print("\nTop 5 selected rows:")
        print(df.head(5).to_string(index=False))


if __name__ == "__main__":
    main()