"""
DisasterMind AI — Flood Prediction Agent
Supports CHIRPS data as GeoTIFF images (.tif), NetCDF (.nc), or CSV fallback.

Folder structure expected:
    New_Chirps/
        sample_chirps_2023/   ← .tif or .nc files (one per day/dekad)
        sample_chirps_2024/
        sample_chirps_2025/

Each .tif file is a rainfall raster (lat x lon grid, values in mm).
Output: models/flood_model.pkl  +  predict() for FastAPI backend
"""

import os
import glob
import warnings
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import classification_report, accuracy_score
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

warnings.filterwarnings("ignore")

# ── CONFIG ────────────────────────────────────────────────────────────────────
CHIRPS_BASE_DIR = "New_Chirps"
MODEL_SAVE_PATH = "models/flood_model.pkl"
YEARS           = ["sample_chirps_2023", "sample_chirps_2024", "sample_chirps_2025"]
RANDOM_STATE    = 42

# Spatial extent to crop (set None to use full raster extent)
# South Asia approximate bounding box — adjust to your AOI
LAT_MIN, LAT_MAX = 20.0, 32.0
LON_MIN, LON_MAX = 68.0, 88.0

# ── STEP 1A: LOAD CHIRPS GeoTIFF IMAGES ──────────────────────────────────────
def load_chirps_tif(folder_path: str) -> pd.DataFrame:
    """
    Reads all .tif GeoTIFF files in a folder.
    Each file = one time-step (day / dekad / month) of rainfall.
    Returns a flat DataFrame with columns: date, latitude, longitude, rainfall_mm
    """
    try:
        import rasterio
        from rasterio.windows import from_bounds
    except ImportError:
        raise ImportError(
            "rasterio not installed.\n"
            "Run:  pip install rasterio\n"
            "or:   conda install -c conda-forge rasterio"
        )

    tif_files = sorted(glob.glob(os.path.join(folder_path, "*.tif")))
    if not tif_files:
        tif_files = sorted(glob.glob(os.path.join(folder_path, "*.tiff")))

    all_rows = []
    for fpath in tif_files:
        # Parse date from filename  e.g. chirps-v2.0.2023.01.15.tif
        fname = os.path.basename(fpath)
        date_str = _extract_date_from_filename(fname)

        with rasterio.open(fpath) as src:
            # Optional spatial crop to bounding box
            if all(v is not None for v in [LAT_MIN, LAT_MAX, LON_MIN, LON_MAX]):
                window = from_bounds(LON_MIN, LAT_MIN, LON_MAX, LAT_MAX,
                                     transform=src.transform)
                data = src.read(1, window=window).astype(float)
                transform = src.window_transform(window)
            else:
                data = src.read(1).astype(float)
                transform = src.transform

            nodata = src.nodata if src.nodata is not None else -9999.0

        # Replace NoData / fill values
        data[data == nodata]  = np.nan
        data[data < 0]        = np.nan          # CHIRPS negative = missing

        rows, cols = np.where(~np.isnan(data))  # valid pixels only
        lons = transform.c + cols * transform.a
        lats = transform.f + rows * transform.e

        chunk = pd.DataFrame({
            "date":         date_str,
            "latitude":     lats,
            "longitude":    lons,
            "rainfall_mm":  data[rows, cols]
        })
        all_rows.append(chunk)
        print(f"  [TIF] {fname}  →  {len(chunk):,} pixels")

    if not all_rows:
        return pd.DataFrame()
    return pd.concat(all_rows, ignore_index=True)


def _extract_date_from_filename(fname: str) -> str:
    """
    Tries to extract YYYY-MM-DD from common CHIRPS filename patterns.
    chirps-v2.0.2023.05.15.tif  →  '2023-05-15'
    chirps_2023_145.tif          →  best-effort fallback
    """
    import re
    # Pattern: four-digit year + separators + 2-digit month + 2-digit day
    m = re.search(r"(\d{4})[.\-_](\d{2})[.\-_](\d{2})", fname)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    # Pattern: YYYYDDD  (Julian day)
    m = re.search(r"(\d{4})[.\-_](\d{3})", fname)
    if m:
        year, doy = int(m.group(1)), int(m.group(2))
        from datetime import datetime, timedelta
        dt = datetime(year, 1, 1) + timedelta(days=doy - 1)
        return dt.strftime("%Y-%m-%d")
    return "1900-01-01"   # unknown — won't break the pipeline


# ── STEP 1B: LOAD CHIRPS NetCDF ───────────────────────────────────────────────
def load_chirps_nc(folder_path: str) -> pd.DataFrame:
    """
    Reads .nc / .nc4 NetCDF files from a folder.
    Typical CHIRPS variable name: 'precip'
    """
    try:
        import netCDF4 as nc4
    except ImportError:
        raise ImportError(
            "netCDF4 not installed.\n"
            "Run:  pip install netCDF4\n"
            "or:   conda install -c conda-forge netCDF4"
        )

    nc_files = sorted(glob.glob(os.path.join(folder_path, "*.nc")))
    nc_files += sorted(glob.glob(os.path.join(folder_path, "*.nc4")))

    all_rows = []
    for fpath in nc_files:
        ds = nc4.Dataset(fpath, "r")

        # Detect variable names
        lat_var  = _find_nc_var(ds, ["latitude",  "lat",  "y"])
        lon_var  = _find_nc_var(ds, ["longitude", "lon",  "x"])
        time_var = _find_nc_var(ds, ["time", "t"])
        rain_var = _find_nc_var(ds, ["precip", "precipitation", "rainfall",
                                      "pr", "rain", "rfe"])

        lats = ds.variables[lat_var][:]
        lons = ds.variables[lon_var][:]

        # Spatial filter
        lat_mask = (lats >= LAT_MIN) & (lats <= LAT_MAX) if LAT_MIN else slice(None)
        lon_mask = (lons >= LON_MIN) & (lons <= LON_MAX) if LON_MIN else slice(None)
        lats_sub = lats[lat_mask]
        lons_sub = lons[lon_mask]

        precip = ds.variables[rain_var][:]           # time x lat x lon
        fill   = ds.variables[rain_var]._FillValue if hasattr(
                  ds.variables[rain_var], "_FillValue") else -9999.0

        # Time axis
        if time_var:
            times = nc4.num2date(ds.variables[time_var][:],
                                  ds.variables[time_var].units)
        else:
            times = [f"t{i}" for i in range(precip.shape[0])]

        for t_idx, t_val in enumerate(times):
            date_str = str(t_val)[:10]
            rain_slice = np.array(precip[t_idx])
            if lat_mask is not None:
                rain_slice = rain_slice[np.ix_(np.where(lat_mask)[0],
                                                np.where(lon_mask)[0])]
            rain_slice = rain_slice.astype(float)
            rain_slice[rain_slice == fill] = np.nan
            rain_slice[rain_slice < 0]     = np.nan

            row_idx, col_idx = np.where(~np.isnan(rain_slice))
            chunk = pd.DataFrame({
                "date":        date_str,
                "latitude":    lats_sub[row_idx],
                "longitude":   lons_sub[col_idx],
                "rainfall_mm": rain_slice[row_idx, col_idx]
            })
            all_rows.append(chunk)

        ds.close()
        print(f"  [NC]  {os.path.basename(fpath)}  →  {sum(len(r) for r in all_rows[-len(times):]):,} rows")

    return pd.concat(all_rows, ignore_index=True) if all_rows else pd.DataFrame()


def _find_nc_var(ds, candidates: list) -> str:
    for name in candidates:
        if name in ds.variables:
            return name
    raise KeyError(f"None of {candidates} found in NetCDF variables: {list(ds.variables.keys())}")


# ── STEP 1C: ORCHESTRATE LOADING ─────────────────────────────────────────────
def load_chirps_data(base_dir: str, years: list) -> pd.DataFrame:
    """
    Auto-detects .tif / .nc / .csv and loads accordingly.
    Falls back to synthetic data if nothing is found.
    """
    all_dfs = []

    for year_folder in years:
        folder_path = os.path.join(base_dir, year_folder)
        if not os.path.exists(folder_path):
            print(f"[WARNING] Folder not found: {folder_path} — skipping")
            continue

        print(f"\n[LOADING] {folder_path}")

        # Priority: TIF > NC > CSV
        if glob.glob(os.path.join(folder_path, "*.tif")) or \
           glob.glob(os.path.join(folder_path, "*.tiff")):
            df = load_chirps_tif(folder_path)

        elif glob.glob(os.path.join(folder_path, "*.nc")) or \
             glob.glob(os.path.join(folder_path, "*.nc4")):
            df = load_chirps_nc(folder_path)

        elif glob.glob(os.path.join(folder_path, "*.csv")):
            csv_files = glob.glob(os.path.join(folder_path, "*.csv"))
            frames = []
            for f in csv_files:
                try:
                    frames.append(pd.read_csv(f))
                    print(f"  [CSV] {os.path.basename(f)}")
                except Exception as e:
                    print(f"  [ERROR] {f}: {e}")
            df = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        else:
            print(f"  [SKIP] No supported files (.tif/.nc/.csv) found")
            continue

        if not df.empty:
            df["source_year"] = year_folder
            all_dfs.append(df)
            print(f"  → {len(df):,} rows")

    if not all_dfs:
        print("\n[INFO] No data files found — generating synthetic training data.")
        return generate_synthetic_data()

    combined = pd.concat(all_dfs, ignore_index=True)
    print(f"\n[TOTAL] {len(combined):,} rows loaded\n")
    return combined


# ── STEP 2: SPATIAL FEATURE AGGREGATION (for pixel-level CHIRPS data) ─────────
def aggregate_chirps_to_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    CHIRPS gives you per-pixel rainfall.
    This aggregates to spatial cells and computes rolling statistics
    needed for flood risk estimation.

    Groups by (lat_bin, lon_bin) → computes:
      - rainfall_mm (latest / mean)
      - prev_7day_rain  (rolling 7-day sum per cell)
      - Other features get placeholder defaults if not in raw CHIRPS
    """
    if "date" not in df.columns or "latitude" not in df.columns:
        return df  # already flat features — skip aggregation

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.sort_values("date")

    # Spatial binning (0.25° grid ~ 25 km)
    df["lat_bin"] = (df["latitude"]  / 0.25).round() * 0.25
    df["lon_bin"] = (df["longitude"] / 0.25).round() * 0.25

    # Rolling 7-day rainfall per cell
    df = df.set_index("date")
    df["prev_7day_rain"] = (
        df.groupby(["lat_bin", "lon_bin"])["rainfall_mm"]
          .transform(lambda x: x.rolling("7D", min_periods=1).sum())
    )
    df = df.reset_index()

    # Keep one row per (date, lat_bin, lon_bin)
    df = df.groupby(["date", "lat_bin", "lon_bin"]).agg(
        rainfall_mm   = ("rainfall_mm",    "mean"),
        prev_7day_rain= ("prev_7day_rain", "max"),
        latitude      = ("latitude",       "mean"),
        longitude     = ("longitude",      "mean"),
    ).reset_index()

    # --- Enrich with placeholder auxiliary features ---
    # In production: merge DEM, river network, population rasters here
    n = len(df)
    np.random.seed(RANDOM_STATE)
    df["river_level_m"]      = np.random.uniform(0.5, 12, n)     # → replace with gauge data
    df["population_density"] = np.random.randint(100, 3000, n)   # → replace with WorldPop
    df["elevation_m"]        = np.random.uniform(0, 300, n)      # → replace with SRTM
    df["slope_deg"]          = np.random.uniform(0, 20, n)       # → replace with SRTM-derived
    df["soil_saturation"]    = np.clip(df["prev_7day_rain"] / 300, 0, 1)  # proxy
    df["distance_to_river"]  = np.random.uniform(0.5, 30, n)    # → replace with HydroSHEDS

    # Derive risk label from domain rules
    risk_score = (
        (df["rainfall_mm"]      / 20) +
        (df["river_level_m"]    / 3) +
        (df["soil_saturation"]  * 3) +
        (df["prev_7day_rain"]   / 40) +
        (df["population_density"] / 2000) -
        (df["elevation_m"]      / 200) -
        (df["distance_to_river"]/ 20)
    )
    df["risk_label"] = np.where(risk_score < 2.5, "Low",
                        np.where(risk_score < 5.0, "Medium", "High"))

    print(f"[AGGREGATED] {len(df):,} spatial cells")
    print(df["risk_label"].value_counts())
    return df


# ── STEP 3: SYNTHETIC DATA FALLBACK ──────────────────────────────────────────
def generate_synthetic_data(n_samples: int = 15000) -> pd.DataFrame:
    np.random.seed(RANDOM_STATE)
    n = n_samples
    rainfall_mm        = np.random.exponential(60,   n)
    river_level_m      = np.random.uniform(0.5, 12,  n)
    population_density = np.random.randint(10, 5000,  n)
    elevation_m        = np.random.uniform(0, 500,   n)
    slope_deg          = np.random.uniform(0, 30,    n)
    soil_saturation    = np.random.uniform(0, 1,     n)
    distance_to_river  = np.random.uniform(0.1, 50,  n)
    prev_7day_rain     = np.random.exponential(80,   n)

    risk_score = (
        (rainfall_mm / 20) + (river_level_m / 3) + (soil_saturation * 3) +
        (prev_7day_rain / 40) + (population_density / 2000) -
        (elevation_m / 200)  - (distance_to_river / 20)
    )
    labels = np.where(risk_score < 2.5, "Low",
              np.where(risk_score < 5.0, "Medium", "High"))

    df = pd.DataFrame({
        "rainfall_mm": rainfall_mm, "river_level_m": river_level_m,
        "population_density": population_density, "elevation_m": elevation_m,
        "slope_deg": slope_deg, "soil_saturation": soil_saturation,
        "distance_to_river": distance_to_river, "prev_7day_rain": prev_7day_rain,
        "risk_label": labels
    })
    print(f"[SYNTHETIC] {n:,} samples  |  {df['risk_label'].value_counts().to_dict()}")
    return df


# ── STEP 4: FEATURE ENGINEERING ──────────────────────────────────────────────
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = df.columns.str.lower().str.replace(" ", "_")

    if "date" in df.columns:
        df["date"]        = pd.to_datetime(df["date"], errors="coerce")
        df["month"]       = df["date"].dt.month
        df["day_of_year"] = df["date"].dt.dayofyear
        df["is_monsoon"]  = df["month"].between(6, 9).astype(int)

    drop_cols = ["date", "source_year", "latitude", "longitude",
                 "lat_bin", "lon_bin", "geometry"]
    df.drop(columns=[c for c in drop_cols if c in df.columns], inplace=True)

    if "rainfall_mm" in df.columns and "soil_saturation" in df.columns:
        df["rain_x_saturation"]     = df["rainfall_mm"] * df["soil_saturation"]
    if "river_level_m" in df.columns and "elevation_m" in df.columns:
        df["river_elevation_ratio"] = df["river_level_m"] / (df["elevation_m"] + 1)
    if "population_density" in df.columns and "rainfall_mm" in df.columns:
        df["exposure_index"]        = df["population_density"] * df["rainfall_mm"] / 1000

    return df


# ── STEP 5: TRAIN MODEL ───────────────────────────────────────────────────────
def train_flood_model(df: pd.DataFrame):
    # Aggregate CHIRPS pixel data if needed
    if "date" in df.columns and "latitude" in df.columns:
        df = aggregate_chirps_to_features(df)

    df = engineer_features(df)

    if "risk_label" not in df.columns:
        raise ValueError("Column 'risk_label' not found after feature engineering.")

    X = df.drop(columns=["risk_label"])
    y = df["risk_label"]

    le = LabelEncoder()
    y_enc = le.fit_transform(y)
    print(f"\n[CLASSES] {dict(zip(le.classes_, le.transform(le.classes_)))}")

    sw = compute_sample_weight("balanced", y=y_enc)
    X_train, X_test, y_train, y_test, sw_train, _ = train_test_split(
        X, y_enc, sw, test_size=0.2, random_state=RANDOM_STATE, stratify=y_enc
    )

    model = XGBClassifier(
        n_estimators=300, max_depth=6, learning_rate=0.05,
        subsample=0.8, colsample_bytree=0.8,
        eval_metric="mlogloss", random_state=RANDOM_STATE, n_jobs=-1
    )

    print("\n[TRAINING] Fitting XGBoost...")
    model.fit(X_train, y_train, sample_weight=sw_train,
              eval_set=[(X_test, y_test)], verbose=False)

    y_pred = model.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    print(f"\n[ACCURACY] {acc * 100:.2f}%")
    print(classification_report(y_test, y_pred, target_names=le.classes_))

    return model, le, list(X.columns), acc


# ── STEP 6: SAVE MODEL ────────────────────────────────────────────────────────
def save_model(model, le, feature_cols, save_path: str = MODEL_SAVE_PATH):
    os.makedirs(os.path.dirname(save_path), exist_ok=True)
    joblib.dump({"model": model, "label_encoder": le,
                 "feature_columns": feature_cols}, save_path)
    print(f"\n[SAVED] {save_path}")


# ── STEP 7: PREDICT (for FastAPI) ─────────────────────────────────────────────
def predict(
    rainfall_mm:        float,
    river_level_m:      float,
    population_density: float,
    elevation_m:        float = 50.0,
    slope_deg:          float = 5.0,
    soil_saturation:    float = 0.5,
    distance_to_river:  float = 5.0,
    prev_7day_rain:     float = 100.0,
    model_path:         str   = MODEL_SAVE_PATH
) -> dict:
    """
    Prediction endpoint for FastAPI.
    Returns risk_level, confidence, and per-class probabilities.
    """
    bundle    = joblib.load(model_path)
    model     = bundle["model"]
    le        = bundle["label_encoder"]
    feat_cols = bundle["feature_columns"]

    inp = {
        "rainfall_mm":           rainfall_mm,
        "river_level_m":         river_level_m,
        "population_density":    population_density,
        "elevation_m":           elevation_m,
        "slope_deg":             slope_deg,
        "soil_saturation":       soil_saturation,
        "distance_to_river":     distance_to_river,
        "prev_7day_rain":        prev_7day_rain,
        "rain_x_saturation":     rainfall_mm * soil_saturation,
        "river_elevation_ratio": river_level_m / (elevation_m + 1),
        "exposure_index":        population_density * rainfall_mm / 1000,
    }

    df_inp = pd.DataFrame([inp])
    for col in feat_cols:
        if col not in df_inp.columns:
            df_inp[col] = 0
    df_inp = df_inp[feat_cols]

    proba    = model.predict_proba(df_inp)[0]
    pred_idx = np.argmax(proba)

    return {
        "risk_level":    le.classes_[pred_idx],
        "confidence":    round(float(proba[pred_idx]), 4),
        "probabilities": {c: round(float(p), 4)
                          for c, p in zip(le.classes_, proba)}
    }


# ── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    print("=" * 60)
    print("  DisasterMind AI — Flood Prediction Agent")
    print("=" * 60)

    df = load_chirps_data(CHIRPS_BASE_DIR, YEARS)
    model, le, feature_cols, acc = train_flood_model(df)
    save_model(model, le, feature_cols)

    print("\n[TEST PREDICTION]")
    result = predict(
        rainfall_mm=180, river_level_m=9.5,
        population_density=3200, elevation_m=20,
        soil_saturation=0.85, prev_7day_rain=320
    )
    print(f"  Risk      : {result['risk_level']}")
    print(f"  Confidence: {result['confidence'] * 100:.1f}%")
    print(f"  Probs     : {result['probabilities']}")
    print("\n[DONE]")


# ── INSTALLATION GUIDE ────────────────────────────────────────────────────────
"""
Required packages:
    pip install xgboost scikit-learn pandas numpy joblib

For GeoTIFF (.tif) CHIRPS files:
    pip install rasterio

For NetCDF (.nc) CHIRPS files:
    pip install netCDF4

For conda users:
    conda install -c conda-forge rasterio netCDF4 xgboost scikit-learn
"""