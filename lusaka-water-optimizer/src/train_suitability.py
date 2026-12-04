import os
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

BASE_DIR = r"C:\Users\Mumba Mumba\Desktop\lusaka-water-optimizer"
NPZ_PATH = os.path.join(BASE_DIR, "data", "processed", "features_lusaka.npz")
MODEL_PATH = os.path.join(BASE_DIR, "models", "suitability_mlp.pt")
OUT_SUIT_PATH = os.path.join(BASE_DIR, "outputs", "suitability_lusaka.npz")


class SuitabilityNet(nn.Module):
    def __init__(self, in_features: int = 6, hidden_dim: int = 64):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(in_features, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 2),
            nn.Sigmoid(),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)


def minmax_01(arr: np.ndarray) -> np.ndarray:
    lo = float(np.min(arr))
    hi = float(np.max(arr))
    if hi - lo < 1e-8:
        return np.zeros_like(arr, dtype=np.float32)
    return ((arr - lo) / (hi - lo)).astype(np.float32)


def build_clean_features_and_targets(data: np.lib.npyio.NpzFile):
    raw_tensor = data["raw_tensor"].astype(np.float64)     # (6, 842, 1016)
    aoi_mask = data["aoi_mask"].astype(bool)               # (842, 1016)
    feature_names = [str(x) for x in data["feature_names"]]

    idx_map = {name: i for i, name in enumerate(feature_names)}
    dem = raw_tensor[idx_map["dem"]]
    slope = raw_tensor[idx_map["slope"]]
    pop = raw_tensor[idx_map["pop"]]
    dist_roads = raw_tensor[idx_map["dist_roads"]]
    dist_hydro = raw_tensor[idx_map["dist_hydro"]]
    bldg = raw_tensor[idx_map["bldg_density"]]

    # Impute NaNs inside AOI safely (e.g., slope/pop/bldg/roads/hydro)
    slope_clean = np.where(np.isfinite(slope), np.maximum(slope, 0.0), np.nanmedian(slope[aoi_mask]))
    pop_clean = np.where(np.isfinite(pop), np.maximum(pop, 0.0), 0.0)
    bldg_clean = np.where(np.isfinite(bldg), np.maximum(bldg, 0.0), 0.0)

    valid_roads = aoi_mask & np.isfinite(dist_roads) & (dist_roads >= 0)
    road_fallback = float(np.median(dist_roads[valid_roads])) if np.any(valid_roads) else 500.0
    roads_clean = np.where(valid_roads, dist_roads, road_fallback)

    valid_hydro = aoi_mask & np.isfinite(dist_hydro) & (dist_hydro >= 0)
    hydro_fallback = float(np.median(dist_hydro[valid_hydro])) if np.any(valid_hydro) else 0.0
    hydro_clean = np.where(valid_hydro, dist_hydro, hydro_fallback)

    clean_bands = np.stack([dem, slope_clean, pop_clean, roads_clean, hydro_clean, bldg_clean], axis=0)

    # Log-transform skewed bands and standardize over AOI cells
    log_indices = {idx_map["pop"], idx_map["dist_roads"], idx_map["dist_hydro"], idx_map["bldg_density"]}
    X_grid = np.zeros_like(clean_bands, dtype=np.float32)

    for i in range(clean_bands.shape[0]):
        band = np.log1p(np.maximum(clean_bands[i], 0.0)) if i in log_indices else clean_bands[i]
        vals = band[aoi_mask]
        mu = float(np.mean(vals))
        sd = float(np.std(vals))
        if sd < 1e-8:
            sd = 1.0
        z = np.zeros_like(band, dtype=np.float32)
        z[aoi_mask] = ((band[aoi_mask] - mu) / sd).astype(np.float32)
        X_grid[i] = z

    # Domain suitability signals over AOI cells
    pop_s = minmax_01(np.log1p(pop_clean[aoi_mask]))
    bldg_s = minmax_01(np.log1p(bldg_clean[aoi_mask]))
    road_acc = 1.0 - minmax_01(np.log1p(roads_clean[aoi_mask]))
    flat_s = 1.0 - minmax_01(slope_clean[aoi_mask])
    low_elev_s = 1.0 - minmax_01(dem[aoi_mask])

    y_kiosk = np.clip(0.45 * bldg_s + 0.30 * pop_s + 0.15 * road_acc + 0.10 * flat_s, 0.0, 1.0).astype(np.float32)
    y_borehole = np.clip(0.35 * flat_s + 0.30 * low_elev_s + 0.20 * pop_s + 0.15 * bldg_s, 0.0, 1.0).astype(np.float32)

    X_valid = X_grid[:, aoi_mask].T  # (N_aoi, 6)
    Y_valid = np.stack([y_kiosk, y_borehole], axis=1)  # (N_aoi, 2)

    return X_grid, X_valid, Y_valid, aoi_mask


def main():
    torch.manual_seed(42)
    np.random.seed(42)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Training on device: {device}")

    data = np.load(NPZ_PATH, allow_pickle=True)
    X_grid, X_valid, Y_valid, aoi_mask = build_clean_features_and_targets(data)
    print(f"Valid AOI samples: {X_valid.shape[0]} | Features: {X_valid.shape[1]}")

    n_total = X_valid.shape[0]
    perm = np.random.permutation(n_total)
    n_train = int(0.8 * n_total)
    train_idx = perm[:n_train]
    val_idx = perm[n_train:]

    train_ds = TensorDataset(torch.from_numpy(X_valid[train_idx]), torch.from_numpy(Y_valid[train_idx]))
    val_ds = TensorDataset(torch.from_numpy(X_valid[val_idx]), torch.from_numpy(Y_valid[val_idx]))

    train_loader = DataLoader(train_ds, batch_size=2048, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=4096, shuffle=False)

    model = SuitabilityNet(in_features=X_valid.shape[1], hidden_dim=64).to(device)
    criterion = nn.MSELoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)

    epochs = 15
    for epoch in range(1, epochs + 1):
        model.train()
        train_loss = 0.0
        for bx, by in train_loader:
            bx, by = bx.to(device), by.to(device)
            optimizer.zero_grad()
            pred = model(bx)
            loss = criterion(pred, by)
            loss.backward()
            optimizer.step()
            train_loss += loss.item() * bx.size(0)
        train_loss /= len(train_ds)

        model.eval()
        val_loss = 0.0
        with torch.no_grad():
            for bx, by in val_loader:
                bx, by = bx.to(device), by.to(device)
                pred = model(bx)
                val_loss += criterion(pred, by).item() * bx.size(0)
        val_loss /= len(val_ds)

        if epoch == 1 or epoch % 5 == 0 or epoch == epochs:
            print(f"Epoch {epoch:02d}/{epochs:02d} | train_mse={train_loss:.6f} | val_mse={val_loss:.6f}")

    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    torch.save(model.state_dict(), MODEL_PATH)

    # Predict full 2D suitability surfaces over AOI
    model.eval()
    with torch.no_grad():
        preds_valid = model(torch.from_numpy(X_valid).to(device)).cpu().numpy()

    kiosk_map = np.full(aoi_mask.shape, np.nan, dtype=np.float32)
    borehole_map = np.full(aoi_mask.shape, np.nan, dtype=np.float32)
    kiosk_map[aoi_mask] = preds_valid[:, 0]
    borehole_map[aoi_mask] = preds_valid[:, 1]

    os.makedirs(os.path.dirname(OUT_SUIT_PATH), exist_ok=True)
    np.savez_compressed(
        OUT_SUIT_PATH,
        kiosk_suitability=kiosk_map,
        borehole_suitability=borehole_map,
        aoi_mask=aoi_mask.astype(np.uint8),
        geotransform=data["geotransform"],
        crs_wkt=data["crs_wkt"],
    )

    print(f"Saved model weights to: {MODEL_PATH}")
    print(f"Saved suitability maps to: {OUT_SUIT_PATH}")
    print(
        f"Kiosk suitability (AOI): min={np.nanmin(kiosk_map):.3f}, "
        f"mean={np.nanmean(kiosk_map):.3f}, max={np.nanmax(kiosk_map):.3f}"
    )
    print(
        f"Borehole suitability (AOI): min={np.nanmin(borehole_map):.3f}, "
        f"mean={np.nanmean(borehole_map):.3f}, max={np.nanmax(borehole_map):.3f}"
    )


if __name__ == "__main__":
    main()