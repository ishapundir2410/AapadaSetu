"""
DisasterMind AI — Typhoon Damage Prediction Model (Model 3)
============================================================
Architecture: Dual-branch CNN (ResNet50 image backbone) + MLP auxiliary branch
              fused at penultimate layer for multi-task output.

Inputs:
  - Branch A: GeoTIFF satellite image (H×W×C rasterized to 224×224×3)
  - Branch B: Auxiliary tabular vector [rainfall_mm, elevation_m, slope_deg,
              lat, lon, wind_speed_kmh, distance_to_coast_km]

Outputs (multi-task):
  - severity_class : 0=Low | 1=Medium | 2=High | 3=Catastrophic
  - damage_type    : 0=Flood | 1=Landslide | 2=Storm Surge | 3=Wind Damage

Labels: COCO-style JSON  →  parsed to per-image severity + damage_type

FastAPI:
  - Router included at bottom of this file (no separate router file needed)
  - Member 3: from typhoon_damage_model import router
              app.include_router(router)
"""

# ─── Imports ──────────────────────────────────────────────────────────────────
import os
import re
import json
import glob
import warnings
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Tuple, Optional

import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
from torchvision import models, transforms

import rasterio
from rasterio.errors import NotGeoreferencedWarning
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score
)
import matplotlib.pyplot as plt
import seaborn as sns
import joblib

warnings.filterwarnings("ignore", category=NotGeoreferencedWarning)

# ─── Configuration ────────────────────────────────────────────────────────────
class Config:
    # Paths  (update to match your directory layout)
    DATA_ROOT        = Path(r"D:\JAVA\projects\project japan\Damage_disaster_New\train_sample_2000")
    IMAGES_DIR       = DATA_ROOT / "images"
    LABELS_DIR       = DATA_ROOT / "labels"
    TARGETS_DIR      = DATA_ROOT / "targets"
    SRTM_DIR         = Path(r"D:\JAVA\projects\project japan\SRTM_NEW\SRTM")
    CHIRPS_DIR       = Path(r"D:\JAVA\projects\project japan\New_Chirps")
    CHIRPS_CSV       = Path("chirps_rainfall.csv")
    OUTPUT_DIR       = Path("typhoon_model_output")

    # Image
    IMG_SIZE         = 224
    IMG_CHANNELS     = 3    # will normalise multi-band GeoTIFF → 3 ch

    # Auxiliary feature vector length
    AUX_FEATURES     = 7    # rainfall, elevation, slope, lat, lon, wind, coast_dist

    # Training
    BATCH_SIZE       = 16
    EPOCHS           = 40
    LR               = 1e-4
    WEIGHT_DECAY     = 1e-4
    PATIENCE         = 8
    SEED             = 42
    DEVICE           = "cuda" if torch.cuda.is_available() else "cpu"

    # Class definitions
    SEVERITY_LABELS  = ["Low", "Medium", "High", "Catastrophic"]
    DAMAGE_LABELS    = ["Flood", "Landslide", "Storm Surge", "Wind Damage"]

    # COCO category → damage type index mapping
    # Adjust keys to match your actual annotation category names
    CATEGORY_MAP: Dict[str, int] = {
        "flood":        0,
        "landslide":    1,
        "storm_surge":  2,
        "storm surge":  2,
        "wind_damage":  3,
        "wind damage":  3,
        "damage":       0,   # generic fallback → flood
    }

    # Damage area (px²) → severity thresholds (relative to image area)
    # Tune after EDA on your dataset
    SEV_THRESHOLDS   = [0.05, 0.20, 0.45]  # <5% Low, 5-20% Med, 20-45% High, >45% Cat

cfg = Config()
cfg.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
torch.manual_seed(cfg.SEED)
np.random.seed(cfg.SEED)

# ─── 1. Label Parsing (xBD format) ───────────────────────────────────────────

# xBD subtype → severity index
XBD_SEVERITY_MAP = {
    "no-damage":     0,
    "minor-damage":  1,
    "major-damage":  2,
    "destroyed":     3,
    "un-classified": 0,
}

# xBD disaster_type → damage_type index
XBD_DISASTER_MAP = {
    "fire":       3,
    "wind":       3,
    "flooding":   0,
    "flood":      0,
    "tsunami":    2,
    "earthquake": 1,
    "volcano":    1,
    "tornado":    3,
    "hurricane":  2,
    "typhoon":    2,
}


def parse_coco_labels(labels_dir: Path) -> pd.DataFrame:
    """
    Parse xBD-format JSON label files.
    features.xy[].properties.subtype → damage level per building
    metadata.disaster_type           → type of disaster
    Only _post_disaster files are used (pre-disaster have no damage labels).
    """
    records = []
    json_files = sorted(labels_dir.glob("*_post_disaster.json"))
    if not json_files:
        json_files = sorted(labels_dir.glob("*.json"))

    for jf in json_files:
        try:
            with open(jf, encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            continue

        metadata = data.get("metadata", {})
        xy_feats = data.get("features", {}).get("xy", [])

        # ── Image path ──
        img_name = metadata.get("img_name", jf.stem + ".png")
        img_path = cfg.IMAGES_DIR / img_name
        if not img_path.exists():
            for ext in [".png", ".tif", ".tiff", ".jpg"]:
                candidate = cfg.IMAGES_DIR / (Path(img_name).stem + ext)
                if candidate.exists():
                    img_path = candidate
                    break

        # ── Damage type from disaster metadata ──
        disaster_type = metadata.get("disaster_type", "fire").lower()
        damage_type   = XBD_DISASTER_MAP.get(disaster_type, 3)

        # ── Severity: worst building damage in the image ──
        if not xy_feats:
            severity = 0
        else:
            sev_scores = [
                XBD_SEVERITY_MAP.get(
                    f.get("properties", {}).get("subtype", "no-damage").lower(), 0
                )
                for f in xy_feats
            ]
            severity = max(sev_scores)

        records.append({
            "image_id":    jf.stem,
            "image_file":  str(img_path),
            "severity":    severity,
            "damage_type": damage_type,
        })

    df = pd.DataFrame(records)
    print(f"[Labels] Parsed {len(df)} post-disaster images.")
    if not df.empty:
        print(df[["severity", "damage_type"]].value_counts().sort_index().to_string())
    return df


# ─── 2. Auxiliary Feature Builder (SRTM GeoTIFF) ─────────────────────────────

# SRTM tile filename format: n10_e072_1arc_v3.tif
# Tile covers 1°x1° starting at (lat, lon) in filename
_SRTM_CACHE: Dict[str, np.ndarray] = {}   # path → elevation array

def _parse_srtm_tile_bounds(filename: str):
    """Extract (lat, lon) origin from SRTM tile filename like n10_e072_1arc_v3"""
    import re
    m = re.match(r'([ns])(\d+)_([ew])(\d+)', Path(filename).stem.lower())
    if not m:
        return None
    lat = int(m.group(2)) * (1 if m.group(1) == 'n' else -1)
    lon = int(m.group(4)) * (1 if m.group(3) == 'e' else -1)
    return lat, lon


def _load_srtm_tiles(srtm_dir: Path) -> list:
    """Load all SRTM .tif tiles, return list of (lat, lon, filepath)."""
    tiles = []
    for tif in sorted(srtm_dir.glob("*.tif")):
        bounds = _parse_srtm_tile_bounds(tif.name)
        if bounds:
            tiles.append((bounds[0], bounds[1], tif))
    print(f"[SRTM] Found {len(tiles)} tiles in {srtm_dir}")
    return tiles


def _get_elevation_slope(lat: float, lon: float, tiles: list) -> Tuple[float, float]:
    """
    Look up elevation and compute slope at (lat, lon) from SRTM tiles.
    Returns (elevation_m, slope_deg).
    """
    # Find tile that covers this point (each tile covers 1°x1°)
    best = None
    for tlat, tlon, tpath in tiles:
        if tlat <= lat < tlat + 1 and tlon <= lon < tlon + 1:
            best = tpath
            break

    if best is None:
        return 0.0, 0.0

    # Cache tile data
    key = str(best)
    if key not in _SRTM_CACHE:
        with rasterio.open(best) as src:
            _SRTM_CACHE[key] = src.read(1).astype(np.float32)

    elev_arr = _SRTM_CACHE[key]
    h, w = elev_arr.shape

    # Convert lat/lon to pixel coords
    # SRTM tiles: origin at top-left (lat+1, lon), 1 arc-second resolution
    row = int((tlat + 1 - lat) / 1.0 * h)
    col = int((lon - tlon)     / 1.0 * w)
    row = max(1, min(row, h - 2))
    col = max(1, min(col, w - 2))

    elevation = float(elev_arr[row, col])

    # Slope from 3x3 neighbourhood (Horn's method)
    patch = elev_arr[row-1:row+2, col-1:col+2]
    if patch.shape == (3, 3):
        # pixel size in metres (approx at given lat)
        px = 30.0  # ~30m for SRTM 1-arc-second
        dzdx = ((patch[0,2] + 2*patch[1,2] + patch[2,2]) -
                (patch[0,0] + 2*patch[1,0] + patch[2,0])) / (8 * px)
        dzdy = ((patch[2,0] + 2*patch[2,1] + patch[2,2]) -
                (patch[0,0] + 2*patch[0,1] + patch[0,2])) / (8 * px)
        slope = float(np.degrees(np.arctan(np.sqrt(dzdx**2 + dzdy**2))))
    else:
        slope = 0.0

    return elevation, slope


def _extract_lat_lon_from_json(json_path: str) -> Tuple[float, float]:
    """Extract centroid lat/lon from xBD JSON lng_lat features."""
    try:
        with open(json_path, encoding="utf-8") as f:
            data = json.load(f)
        feats = data.get("features", {}).get("lng_lat", [])
        if feats:
            # Parse first WKT polygon centroid
            wkt = feats[0].get("wkt", "")
            coords = re.findall(r'([-\d.]+)\s+([-\d.]+)', wkt)
            if coords:
                lons = [float(c[0]) for c in coords]
                lats = [float(c[1]) for c in coords]
                return float(np.mean(lats)), float(np.mean(lons))
        # Fallback: parse from metadata id or filename
        meta = data.get("metadata", {})
        return 0.0, 0.0
    except Exception:
        return 0.0, 0.0


# ─── CHIRPS Reader ────────────────────────────────────────────────────────────

_CHIRPS_INDEX: Optional[list] = None   # list of (date, filepath)
_CHIRPS_CACHE: Dict[str, object] = {}  # path → rasterio dataset


def _build_chirps_index(chirps_dir: Path) -> list:
    """Scan all CHIRPS subfolders and index (date, filepath) pairs."""
    from datetime import datetime
    index = []
    for tif in sorted(chirps_dir.rglob("*.tif")):
        # Filename: chirps-v3.0.rnl.YYYY.MM.DD.tif
        m = re.search(r'(\d{4})\.(\d{2})\.(\d{2})', tif.name)
        if m:
            try:
                dt = datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                index.append((dt, tif))
            except ValueError:
                continue
    index.sort(key=lambda x: x[0])
    print(f"[CHIRPS] Found {len(index)} rainfall tiles across all years.")
    return index


def _get_rainfall(lat: float, lon: float, capture_date: str, index: list) -> float:
    """
    Extract rainfall (mm) at (lat, lon) from CHIRPS tile nearest to capture_date.
    """
    from datetime import datetime
    if not index:
        return 0.0
    try:
        dt = datetime.fromisoformat(capture_date[:10])
    except Exception:
        return 0.0

    # Find nearest date
    best = min(index, key=lambda x: abs((x[0] - dt).days))
    tif_path = str(best[1])

    try:
        with rasterio.open(tif_path) as src:
            # Sample at lat/lon
            row_px, col_px = src.index(lon, lat)
            row_px = max(0, min(row_px, src.height - 1))
            col_px = max(0, min(col_px, src.width - 1))
            val = src.read(1)[row_px, col_px]
            return float(val) if val > -9000 else 0.0  # nodata = -9999
    except Exception:
        return 0.0


def _extract_capture_date(json_path: str) -> str:
    """Extract capture_date from xBD JSON metadata."""
    try:
        with open(json_path, encoding="utf-8") as f:
            data = json.load(f)
        return data.get("metadata", {}).get("capture_date", "")
    except Exception:
        return ""


def build_aux_features(df: pd.DataFrame) -> np.ndarray:
    """
    Build auxiliary feature matrix using SRTM + CHIRPS GeoTIFF data.
    Features: [elevation_m, slope_deg, lat, lon, rainfall_mm, 0, 0]
    """
    global _CHIRPS_INDEX
    aux = np.zeros((len(df), cfg.AUX_FEATURES), dtype=np.float32)

    # ── SRTM ──
    srtm_tiles = []
    if cfg.SRTM_DIR.exists():
        srtm_tiles = _load_srtm_tiles(cfg.SRTM_DIR)
    else:
        print(f"[Aux] SRTM dir not found — elevation will be 0.")

    # ── CHIRPS ──
    if _CHIRPS_INDEX is None:
        if cfg.CHIRPS_DIR.exists():
            _CHIRPS_INDEX = _build_chirps_index(cfg.CHIRPS_DIR)
        else:
            print(f"[Aux] CHIRPS dir not found — rainfall will be 0.")
            _CHIRPS_INDEX = []

    labels_dir = cfg.LABELS_DIR
    srtm_found = chirps_found = 0

    for i, row in df.iterrows():
        json_path = labels_dir / f"{row['image_id']}.json"
        if not json_path.exists():
            json_path = labels_dir / f"{Path(row['image_file']).stem}.json"

        lat, lon = _extract_lat_lon_from_json(str(json_path))
        if lat == 0.0 and lon == 0.0:
            continue

        # Elevation + slope from SRTM
        elevation, slope = 0.0, 0.0
        if srtm_tiles:
            elevation, slope = _get_elevation_slope(lat, lon, srtm_tiles)
            if elevation != 0.0:
                srtm_found += 1

        # Rainfall from CHIRPS
        rainfall = 0.0
        if _CHIRPS_INDEX:
            capture_date = _extract_capture_date(str(json_path))
            rainfall = _get_rainfall(lat, lon, capture_date, _CHIRPS_INDEX)
            if rainfall > 0.0:
                chirps_found += 1

        aux[i] = [elevation, slope, lat, lon, rainfall, 0.0, 0.0]

    print(f"[Aux] SRTM elevation extracted for {srtm_found}/{len(df)} images.")
    print(f"[Aux] CHIRPS rainfall extracted for {chirps_found}/{len(df)} images.")
    return aux


def _nearest(df: pd.DataFrame, lat: float, lon: float) -> dict:
    dists = np.hypot(df["lat"] - lat, df["lon"] - lon)
    return df.iloc[dists.idxmin()].to_dict()


# ─── 3. Dataset ───────────────────────────────────────────────────────────────

class TyphoonDamageDataset(Dataset):
    def __init__(
        self,
        df: pd.DataFrame,
        aux_features: np.ndarray,
        scaler: Optional[StandardScaler] = None,
        fit_scaler: bool = False,
        augment: bool = False,
    ):
        self.df    = df.reset_index(drop=True)
        self.aux   = aux_features.copy()
        self.augment = augment

        # Fit / apply scaler
        if fit_scaler:
            self.scaler = StandardScaler()
            self.aux = self.scaler.fit_transform(self.aux)
        else:
            self.scaler = scaler
            if scaler:
                self.aux = scaler.transform(self.aux)

        # Image transforms
        base_tf = [
            transforms.Resize((cfg.IMG_SIZE, cfg.IMG_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406],
                                  [0.229, 0.224, 0.225]),
        ]
        if augment:
            aug_tf = [
                transforms.RandomHorizontalFlip(),
                transforms.RandomVerticalFlip(),
                transforms.RandomRotation(15),
                transforms.ColorJitter(brightness=0.3, contrast=0.3),
            ]
            self.tf = transforms.Compose(aug_tf + base_tf)
        else:
            self.tf = transforms.Compose(base_tf)

    def __len__(self):
        return len(self.df)

    def __getitem__(self, idx):
        row = self.df.iloc[idx]
        img_path = str(row["image_file"])

        # ── Load GeoTIFF → 3-channel PIL-like tensor ──
        img_tensor = self._load_geotiff(img_path)

        aux_tensor = torch.tensor(self.aux[idx], dtype=torch.float32)
        sev_label  = int(row["severity"])
        dmg_label  = int(row["damage_type"])

        return img_tensor, aux_tensor, sev_label, dmg_label

    def _load_geotiff(self, path: str) -> torch.Tensor:
        """
        Read GeoTIFF with rasterio, normalise to uint8-equivalent range,
        pick/stack 3 channels, apply transforms.
        """
        try:
            with rasterio.open(path) as src:
                data = src.read().astype(np.float32)   # (bands, H, W)

            # Band selection: prefer RGB bands, else replicate first band
            if data.shape[0] >= 3:
                rgb = data[:3]                          # first 3 bands
            else:
                rgb = np.repeat(data[:1], 3, axis=0)   # greyscale → 3ch

            # Per-channel min-max normalise to [0, 1]
            for b in range(3):
                mn, mx = rgb[b].min(), rgb[b].max()
                rgb[b] = (rgb[b] - mn) / max(mx - mn, 1e-6)

            # Convert to uint8 PIL image for torchvision transforms
            rgb_uint8 = (rgb * 255).astype(np.uint8).transpose(1, 2, 0)
            from PIL import Image
            pil_img = Image.fromarray(rgb_uint8)
            return self.tf(pil_img)

        except Exception as e:
            print(f"[WARN] Could not load {path}: {e}  — using blank tensor")
            return torch.zeros(3, cfg.IMG_SIZE, cfg.IMG_SIZE)


# ─── 4. Model Architecture ────────────────────────────────────────────────────

class TyphoonDamageNet(nn.Module):
    """
    Dual-branch fusion network:
      Branch A: ResNet-50 (pretrained ImageNet) image encoder  → 512-d
      Branch B: 3-layer MLP on auxiliary features              → 128-d
      Fusion  : concat → shared FC layers → two classification heads
    """
    def __init__(self, aux_dim: int = cfg.AUX_FEATURES, dropout: float = 0.4):
        super().__init__()

        # ── Image branch (ResNet-50 truncated before avgpool) ──
        backbone = models.resnet50(weights=models.ResNet50_Weights.DEFAULT)
        # Replace final FC with identity; use global avg pool output (2048-d)
        self.cnn = nn.Sequential(*list(backbone.children())[:-1])  # → (B, 2048, 1, 1)
        self.cnn_proj = nn.Sequential(
            nn.Flatten(),
            nn.Linear(2048, 512),
            nn.BatchNorm1d(512),
            nn.ReLU(),
            nn.Dropout(dropout),
        )

        # ── Auxiliary branch ──
        self.aux_mlp = nn.Sequential(
            nn.Linear(aux_dim, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Linear(64, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(dropout * 0.5),
        )

        # ── Fusion ──
        fusion_in = 512 + 128
        self.fusion = nn.Sequential(
            nn.Linear(fusion_in, 256),
            nn.BatchNorm1d(256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, 128),
            nn.ReLU(),
        )

        # ── Output heads ──
        self.head_severity    = nn.Linear(128, 4)   # Low/Med/High/Catastrophic
        self.head_damage_type = nn.Linear(128, 4)   # Flood/Landslide/Storm/Wind

    def forward(self, img: torch.Tensor, aux: torch.Tensor):
        img_feat = self.cnn_proj(self.cnn(img))
        aux_feat = self.aux_mlp(aux)
        fused    = self.fusion(torch.cat([img_feat, aux_feat], dim=1))
        return self.head_severity(fused), self.head_damage_type(fused)


# ─── 5. Training ──────────────────────────────────────────────────────────────

class Trainer:
    def __init__(self, model: nn.Module, device: str):
        self.model  = model.to(device)
        self.device = device

        self.opt = torch.optim.AdamW(
            model.parameters(), lr=cfg.LR, weight_decay=cfg.WEIGHT_DECAY
        )
        self.scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
            self.opt, T_max=cfg.EPOCHS
        )
        self.criterion = nn.CrossEntropyLoss(label_smoothing=0.1)

        self.history: Dict[str, list] = {k: [] for k in
            ["train_loss", "val_loss", "sev_acc", "dmg_acc"]}
        self.best_val_loss = float("inf")
        self.patience_ctr  = 0

    def _step(self, loader: DataLoader, train: bool):
        self.model.train(train)
        total_loss = 0.0
        sev_correct = dmg_correct = total = 0

        ctx = torch.enable_grad() if train else torch.no_grad()
        with ctx:
            for imgs, aux, sev_lbl, dmg_lbl in loader:
                imgs    = imgs.to(self.device)
                aux     = aux.to(self.device)
                sev_lbl = sev_lbl.to(self.device)
                dmg_lbl = dmg_lbl.to(self.device)

                sev_pred, dmg_pred = self.model(imgs, aux)

                loss = (self.criterion(sev_pred, sev_lbl) +
                        self.criterion(dmg_pred, dmg_lbl))

                if train:
                    self.opt.zero_grad()
                    loss.backward()
                    nn.utils.clip_grad_norm_(self.model.parameters(), 1.0)
                    self.opt.step()

                total_loss  += loss.item() * imgs.size(0)
                sev_correct += (sev_pred.argmax(1) == sev_lbl).sum().item()
                dmg_correct += (dmg_pred.argmax(1) == dmg_lbl).sum().item()
                total       += imgs.size(0)

        return total_loss / total, sev_correct / total, dmg_correct / total

    def train(self, train_loader: DataLoader, val_loader: DataLoader):
        print(f"\n[Train] Starting on {self.device} | {cfg.EPOCHS} epochs\n")

        for epoch in range(1, cfg.EPOCHS + 1):
            tr_loss, tr_sev, tr_dmg = self._step(train_loader, train=True)
            vl_loss, vl_sev, vl_dmg = self._step(val_loader,   train=False)
            self.scheduler.step()

            self.history["train_loss"].append(tr_loss)
            self.history["val_loss"].append(vl_loss)
            self.history["sev_acc"].append(vl_sev)
            self.history["dmg_acc"].append(vl_dmg)

            print(f"Epoch {epoch:03d}/{cfg.EPOCHS} | "
                  f"Loss {tr_loss:.4f}/{vl_loss:.4f} | "
                  f"SevAcc {vl_sev:.3f} | DmgAcc {vl_dmg:.3f}")

            # Early stopping + checkpointing
            if vl_loss < self.best_val_loss:
                self.best_val_loss = vl_loss
                self.patience_ctr  = 0
                torch.save(self.model.state_dict(),
                           cfg.OUTPUT_DIR / "best_model.pt")
                print(f"  ✓ Saved best model (val_loss={vl_loss:.4f})")
            else:
                self.patience_ctr += 1
                if self.patience_ctr >= cfg.PATIENCE:
                    print(f"  Early stopping at epoch {epoch}")
                    break

        print("\n[Train] Done.")


# ─── 6. Evaluation ────────────────────────────────────────────────────────────

def evaluate(model: nn.Module, loader: DataLoader, device: str):
    model.eval()
    sev_preds, sev_true = [], []
    dmg_preds, dmg_true = [], []

    with torch.no_grad():
        for imgs, aux, sev_lbl, dmg_lbl in loader:
            imgs = imgs.to(device)
            aux  = aux.to(device)
            sp, dp = model(imgs, aux)
            sev_preds.extend(sp.argmax(1).cpu().numpy())
            sev_true.extend(sev_lbl.numpy())
            dmg_preds.extend(dp.argmax(1).cpu().numpy())
            dmg_true.extend(dmg_lbl.numpy())

    print("\n=== SEVERITY ===")
    print(classification_report(sev_true, sev_preds,
                                 target_names=cfg.SEVERITY_LABELS, zero_division=0))
    print("=== DAMAGE TYPE ===")
    print(classification_report(dmg_true, dmg_preds,
                                 target_names=cfg.DAMAGE_LABELS, zero_division=0))

    _plot_confusion(sev_true, sev_preds, cfg.SEVERITY_LABELS, "Severity")
    _plot_confusion(dmg_true, dmg_preds, cfg.DAMAGE_LABELS,   "Damage Type")

    return accuracy_score(sev_true, sev_preds), accuracy_score(dmg_true, dmg_preds)


def _plot_confusion(true, pred, labels, title):
    cm = confusion_matrix(true, pred)
    fig, ax = plt.subplots(figsize=(6, 5))
    sns.heatmap(cm, annot=True, fmt="d", xticklabels=labels,
                yticklabels=labels, cmap="Blues", ax=ax)
    ax.set_title(f"Confusion Matrix — {title}")
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual")
    plt.tight_layout()
    fig.savefig(cfg.OUTPUT_DIR / f"confusion_{title.lower().replace(' ', '_')}.png",
                dpi=150)
    plt.close(fig)
    print(f"[Plot] Saved confusion_{title.lower()}.png")


def _plot_history(history: dict):
    fig, axes = plt.subplots(1, 3, figsize=(15, 4))

    axes[0].plot(history["train_loss"], label="Train")
    axes[0].plot(history["val_loss"],   label="Val")
    axes[0].set_title("Loss"); axes[0].legend()

    axes[1].plot(history["sev_acc"])
    axes[1].set_title("Val Severity Accuracy")

    axes[2].plot(history["dmg_acc"])
    axes[2].set_title("Val Damage Type Accuracy")

    plt.tight_layout()
    fig.savefig(cfg.OUTPUT_DIR / "training_history.png", dpi=150)
    plt.close(fig)
    print("[Plot] Saved training_history.png")


# ─── 7. Inference API (for FastAPI integration) ───────────────────────────────

class TyphoonPredictor:
    """
    Thin wrapper for Member 3's FastAPI backend.

    Usage:
        predictor = TyphoonPredictor.load("typhoon_model_output/best_model.pt",
                                           "typhoon_model_output/scaler.pkl")

        result = predictor.predict(
            image_path   = "path/to/image.tif",
            rainfall_mm  = 220.5,
            elevation_m  = 45.0,
            slope_deg    = 12.3,
            lat          = 14.5995,
            lon          = 120.9842,
            wind_speed   = 185.0,
            dist_coast   = 3.2,
        )
        # → {"severity": "High", "damage_type": "Storm Surge",
        #    "severity_probs": {...}, "damage_type_probs": {...}}
    """

    def __init__(self, model: nn.Module, scaler: StandardScaler, device: str):
        self.model  = model.eval().to(device)
        self.scaler = scaler
        self.device = device
        self._tf = transforms.Compose([
            transforms.Resize((cfg.IMG_SIZE, cfg.IMG_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406],
                                  [0.229, 0.224, 0.225]),
        ])

    @classmethod
    def load(cls, model_path: str, scaler_path: str) -> "TyphoonPredictor":
        device = cfg.DEVICE
        model  = TyphoonDamageNet()
        model.load_state_dict(torch.load(model_path, map_location=device))
        scaler = joblib.load(scaler_path)
        return cls(model, scaler, device)

    def predict(
        self,
        image_path: str,
        rainfall_mm: float,
        elevation_m: float,
        slope_deg: float,
        lat: float,
        lon: float,
        wind_speed: float,
        dist_coast: float,
    ) -> dict:
        # ── Image ──
        dummy_ds = TyphoonDamageDataset.__new__(TyphoonDamageDataset)
        dummy_ds.tf = self._tf
        img_tensor = dummy_ds._load_geotiff(image_path).unsqueeze(0).to(self.device)

        # ── Aux ──
        aux_raw = np.array([[rainfall_mm, elevation_m, slope_deg,
                              lat, lon, wind_speed, dist_coast]], dtype=np.float32)
        aux_scaled = self.scaler.transform(aux_raw)
        aux_tensor = torch.tensor(aux_scaled, dtype=torch.float32).to(self.device)

        # ── Forward ──
        with torch.no_grad():
            sev_logits, dmg_logits = self.model(img_tensor, aux_tensor)
            sev_probs = F.softmax(sev_logits, dim=1).cpu().numpy()[0]
            dmg_probs = F.softmax(dmg_logits, dim=1).cpu().numpy()[0]

        sev_idx = int(sev_probs.argmax())
        dmg_idx = int(dmg_probs.argmax())

        return {
            "severity":      cfg.SEVERITY_LABELS[sev_idx],
            "damage_type":   cfg.DAMAGE_LABELS[dmg_idx],
            "severity_probs": dict(zip(cfg.SEVERITY_LABELS, sev_probs.tolist())),
            "damage_type_probs": dict(zip(cfg.DAMAGE_LABELS, dmg_probs.tolist())),
        }


# ─── 8. Main pipeline ─────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  DisasterMind AI — Typhoon Damage Prediction Model")
    print("=" * 60)

    # ── Parse labels ──
    df = parse_coco_labels(cfg.LABELS_DIR)
    if df.empty:
        raise RuntimeError("No labels parsed. Check LABELS_DIR path.")

    # ── Load auxiliary features ──
    aux = build_aux_features(df)

    # ── Train/val/test split ──
    idx = np.arange(len(df))
    tr_idx, test_idx = train_test_split(idx, test_size=0.15, random_state=cfg.SEED,
                                         stratify=df["severity"])
    tr_idx, val_idx  = train_test_split(tr_idx, test_size=0.15, random_state=cfg.SEED,
                                         stratify=df.iloc[tr_idx]["severity"])

    print(f"\n[Split] Train {len(tr_idx)} | Val {len(val_idx)} | Test {len(test_idx)}")

    # ── Datasets ──
    train_ds = TyphoonDamageDataset(df.iloc[tr_idx], aux[tr_idx],
                                     fit_scaler=True, augment=True)
    val_ds   = TyphoonDamageDataset(df.iloc[val_idx], aux[val_idx],
                                     scaler=train_ds.scaler, augment=False)
    test_ds  = TyphoonDamageDataset(df.iloc[test_idx], aux[test_idx],
                                     scaler=train_ds.scaler, augment=False)

    # Save scaler for inference
    joblib.dump(train_ds.scaler, cfg.OUTPUT_DIR / "scaler.pkl")
    print("[Scaler] Saved to typhoon_model_output/scaler.pkl")

    train_loader = DataLoader(train_ds, batch_size=cfg.BATCH_SIZE,
                               shuffle=True,  num_workers=4, pin_memory=True)
    val_loader   = DataLoader(val_ds,   batch_size=cfg.BATCH_SIZE,
                               shuffle=False, num_workers=4)
    test_loader  = DataLoader(test_ds,  batch_size=cfg.BATCH_SIZE,
                               shuffle=False, num_workers=4)

    # ── Build model ──
    model   = TyphoonDamageNet(aux_dim=cfg.AUX_FEATURES)
    trainer = Trainer(model, cfg.DEVICE)

    # ── Train ──
    trainer.train(train_loader, val_loader)
    _plot_history(trainer.history)

    # ── Evaluate on test set ──
    print("\n[Eval] Loading best checkpoint for test evaluation...")
    model.load_state_dict(torch.load(cfg.OUTPUT_DIR / "best_model.pt",
                                      map_location=cfg.DEVICE))
    sev_acc, dmg_acc = evaluate(model, test_loader, cfg.DEVICE)
    print(f"\n[Result] Test Severity Accuracy  : {sev_acc:.4f}")
    print(f"[Result] Test Damage Type Accuracy: {dmg_acc:.4f}")

    print("\n[Done] All outputs saved to:", cfg.OUTPUT_DIR)
    print("       best_model.pt + scaler.pkl → hand to Member 3 for FastAPI")


if __name__ == "__main__":
    main()


# ─── 9. FastAPI Router (Member 3 — drop-in) ───────────────────────────────────
# Usage in main.py:
#   from typhoon_damage_model import router as typhoon_router
#   app.include_router(typhoon_router)

from fastapi import APIRouter, File, Form, UploadFile, HTTPException
from pydantic import BaseModel
import tempfile, shutil

router = APIRouter(prefix="/predict", tags=["Typhoon Damage"])

_PREDICTOR: Optional[TyphoonPredictor] = None

def get_predictor() -> TyphoonPredictor:
    global _PREDICTOR
    if _PREDICTOR is None:
        _PREDICTOR = TyphoonPredictor.load(
            model_path  = "typhoon_model_output/best_model.pt",
            scaler_path = "typhoon_model_output/scaler.pkl",
        )
    return _PREDICTOR


class TyphoonPredictionResponse(BaseModel):
    severity:          str
    damage_type:       str
    severity_probs:    dict
    damage_type_probs: dict
    location:          dict


@router.post("/typhoon", response_model=TyphoonPredictionResponse)
async def predict_typhoon_damage(
    image:          UploadFile = File(...,  description="GeoTIFF satellite image (.tif)"),
    lat:            float      = Form(...,  description="Latitude"),
    lon:            float      = Form(...,  description="Longitude"),
    rainfall_mm:    float      = Form(0.0, description="CHIRPS rainfall (mm)"),
    elevation_m:    float      = Form(0.0, description="SRTM elevation (m)"),
    slope_deg:      float      = Form(0.0, description="Terrain slope (degrees)"),
    wind_speed_kmh: float      = Form(0.0, description="Wind speed (km/h)"),
    dist_coast_km:  float      = Form(0.0, description="Distance to coastline (km)"),
):
    """Predict typhoon damage severity and type for a given location + satellite image."""
    suffix = os.path.splitext(image.filename)[-1] or ".tif"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        shutil.copyfileobj(image.file, tmp)
        tmp_path = tmp.name

    try:
        result = get_predictor().predict(
            image_path=tmp_path, rainfall_mm=rainfall_mm, elevation_m=elevation_m,
            slope_deg=slope_deg, lat=lat, lon=lon,
            wind_speed=wind_speed_kmh, dist_coast=dist_coast_km,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")
    finally:
        os.unlink(tmp_path)

    return TyphoonPredictionResponse(**result, location={"lat": lat, "lon": lon})


@router.get("/typhoon/health")
def typhoon_health():
    """Confirm the typhoon model is loaded and ready."""
    try:
        get_predictor()
        return {"status": "ok", "model": "TyphoonDamageNet", "loaded": True}
    except Exception as e:
        return {"status": "error", "detail": str(e)}
