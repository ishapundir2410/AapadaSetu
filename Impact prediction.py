"""
Impact Prediction Agent — Project Japan  (ALL-IN-ONE FILE)
────────────────────────────────────────────────────────────────────
Contains:
  1. SatelliteDamageEncoder   - ResNet-18 damage classifier
  2. load_population()        - population density CSV loader
  3. build_hazard_features()   - converts EQ/Flood/Typhoon outputs
  4. ImpactRegressionHead      - 4 GBM regressors (the 4 outputs)
  5. generate_synthetic_training_data() - bootstrap training data
  6. ImpactPredictionAgent     - MAIN AGENT CLASS (use this)
  7. Integration helpers       - earthquake_to_impact(), flood_to_impact(),
                                  typhoon_to_impact()
  8. Demo runner               - run this file directly: python impact_agent_combined.py

Inputs : population_density_ml_ready.csv
         Damage_disaster_New/  (satellite damage images)
         hazard outputs from earthquake / flood / typhoon models
Outputs: casualty count, building damage score (0-5),
         economic loss (USD), affected area (km²)
────────────────────────────────────────────────────────────────────
"""

import os
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from pathlib import Path
import torch
import torch.nn as nn
from torchvision import models, transforms
from PIL import Image
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import GradientBoostingRegressor
import joblib

# ─────────────────────────────────────────────
# PATHS  — adjust only these if folders move
# ─────────────────────────────────────────────
BASE_DIR        = Path(r"D:\JAVA\projects\project japan")
POP_CSV         = BASE_DIR / "population_density_ml_ready.csv"
DAMAGE_IMG_DIR  = BASE_DIR / "Damage_disaster_New"
MODELS_DIR      = BASE_DIR / "models" / "saved"
AGENT_MODEL_DIR = BASE_DIR / "models" / "impact_agent"
AGENT_MODEL_DIR.mkdir(parents=True, exist_ok=True)

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")


# ══════════════════════════════════════════════════════════════════
# 1.  SATELLITE IMAGE ENCODER  (pretrained ResNet-18 → 512-d vec)
# ══════════════════════════════════════════════════════════════════
class SatelliteDamageEncoder(nn.Module):
    """
    Encodes a satellite image into a 512-d feature vector.
    Also outputs a raw damage_class (0 = no damage … 4 = destroyed).
    Fine-tune by calling train_image_encoder() if you have labelled images.
    """

    DAMAGE_LABELS = ["no damage", "minor", "moderate", "major", "destroyed"]

    def __init__(self, pretrained=True, seed=42):
        super().__init__()
        weights         = models.ResNet18_Weights.DEFAULT if pretrained else None
        backbone        = models.resnet18(weights=weights)
        self.features   = nn.Sequential(*list(backbone.children())[:-1])  # → (B,512,1,1)

        # NOTE: classifier head is randomly initialised and UNTRAINED.
        # Without labelled damage data we can't learn real weights, but
        # we can at least make the initialisation deterministic so the
        # same image always produces the same damage_label across runs
        # (previously this changed every run because no seed was set).
        gen = torch.Generator().manual_seed(seed)
        self.classifier = nn.Linear(512, 5)   # 5 damage classes
        with torch.no_grad():
            self.classifier.weight.copy_(
                torch.randn(self.classifier.weight.shape, generator=gen) * 0.01)
            self.classifier.bias.zero_()

    def forward(self, x):
        feat  = self.features(x).squeeze(-1).squeeze(-1)   # (B, 512)
        logit = self.classifier(feat)                       # (B, 5)
        return feat, logit

    @torch.no_grad()
    def encode_image(self, img_path: str):
        """Return (feature_vector[512], damage_score 0-4, label str)."""
        tfm = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize([0.485, 0.456, 0.406],
                                 [0.229, 0.224, 0.225]),
        ])
        img   = Image.open(img_path).convert("RGB")
        x     = tfm(img).unsqueeze(0).to(DEVICE)
        feat, logit = self.forward(x)
        score = logit.argmax(dim=1).item()
        return feat.cpu().numpy().squeeze(), score, self.DAMAGE_LABELS[score]

    @torch.no_grad()
    def batch_encode_folder(self, folder: Path):
        """
        Scan every image in folder (recursively).
        Returns DataFrame with columns:
          file, damage_score (0-4), damage_label, feat_0 … feat_511
        """
        exts   = {".jpg", ".jpeg", ".png", ".tif", ".tiff"}
        images = [p for p in folder.rglob("*") if p.suffix.lower() in exts]
        if not images:
            print(f"  [!] No images found in {folder}")
            return pd.DataFrame()

        rows = []
        for p in images:
            try:
                feat, score, label = self.encode_image(str(p))
                row = {"file": str(p), "damage_score": score, "damage_label": label}
                row.update({f"feat_{i}": v for i, v in enumerate(feat)})
                rows.append(row)
            except Exception as e:
                print(f"  [!] Skipping {p.name}: {e}")

        df = pd.DataFrame(rows)
        print(f"  Encoded {len(df)} images from {folder.name}")
        return df


# ══════════════════════════════════════════════════════════════════
# 2.  POPULATION DENSITY LOADER  (global, country-level, by year)
# ══════════════════════════════════════════════════════════════════
import datetime
import reverse_geocoder as rg
import pycountry

CURRENT_YEAR = str(datetime.datetime.now().year)

def load_population(csv_path: Path) -> pd.DataFrame:
    """
    Loads population_density_ml_ready.csv — a GLOBAL, country-level
    dataset with columns: Country Name, Country Code, region, 2010..2100
    (population density in people/km² per country per year).

    Returns the DataFrame indexed by Country Code (alpha-3, e.g. JPN, USA).
    """
    df = pd.read_csv(csv_path)
    df.columns = [c.strip() for c in df.columns]

    if "Country Code" not in df.columns:
        print(f"  [!] Unexpected columns: {list(df.columns)[:5]} ...")
        return df

    df = df.set_index("Country Code")
    print(f"  Loaded global population density data: {len(df):,} countries, "
          f"years {df.columns[2]}–{df.columns[-1]}")
    return df


# ── Major-city density overrides (people/km²) ──────────────────────
# Country-level averages flatten out huge urban/rural differences.
# When reverse-geocoding resolves to one of these known cities, use
# the city-specific density instead of the national average.
# Sources: rough city-proper density figures (urban core, not metro).
CITY_DENSITY = {
    # Japan
    "tokyo":      6400,
    "osaka":      12000,
    "yokohama":   8500,
    "nagoya":     7100,
    "naha":       8000,    # Okinawa
    "naha-shi":   8000,
    "sapporo":    1700,
    "kyoto":      1800,
    "fukuoka":    4700,
    "kobe":       2800,
    "kawasaki":   10900,
    # Global megacities (illustrative — extend as needed)
    "new york city": 10800,
    "new york":   10800,
    "london":     5700,
    "paris":      20700,
    "mumbai":     20700,
    "delhi":      11300,
    "manila":     43000,
    "dhaka":      23000,
    "jakarta":    15400,
    "seoul":      16000,
    "singapore":  8000,
    "sydney":     2100,
    "los angeles": 3200,
    "mexico city": 6000,
    "cairo":      19000,
    "lagos":      6900,
    "shanghai":   3800,
    "beijing":    1300,
}


def _country_density(pop_df: pd.DataFrame, lat: float, lon: float,
                      year: str = CURRENT_YEAR) -> float:
    """
    Given lat/lon:
      1. Reverse-geocode to find the nearest city + country (offline).
      2. If the city is in CITY_DENSITY, use that (captures urban density).
      3. Otherwise, fall back to the country's average density for `year`
         from pop_df.
      4. If nothing matches, return a global default (60 people/km²).
    """
    DEFAULT_DENSITY = 60.0

    try:
        result = rg.search([(lat, lon)])[0]
        city_name = result.get("name", "").strip().lower()
        cc2       = result["cc"]                          # alpha-2, e.g. "JP"
        country   = pycountry.countries.get(alpha_2=cc2)
        cc3       = country.alpha_3 if country else None  # alpha-3, e.g. "JPN"
    except Exception as e:
        print(f"  [!] Reverse geocoding failed: {e}")
        return DEFAULT_DENSITY

    # 1) City-level override
    if city_name in CITY_DENSITY:
        return float(CITY_DENSITY[city_name])

    # 2) Country-level average
    if cc3 is None or pop_df is None or cc3 not in pop_df.index:
        return DEFAULT_DENSITY

    year_cols = [c for c in pop_df.columns if c.isdigit()]
    use_year  = year if year in year_cols else year_cols[-1]

    try:
        density = float(pop_df.loc[cc3, use_year])
        if pd.isna(density):
            return DEFAULT_DENSITY
        return density
    except Exception:
        return DEFAULT_DENSITY


# ══════════════════════════════════════════════════════════════════
# 3.  HAZARD FEATURE BUILDER
#     Accepts outputs from your existing 3 models
# ══════════════════════════════════════════════════════════════════
def build_hazard_features(
    disaster_type : str,           # "earthquake" | "flood" | "typhoon"
    hazard_params : dict,          # see examples below
) -> dict:
    """
    Converts raw hazard model outputs into normalised features
    used by the impact regression head.

    earthquake  hazard_params:
        magnitude (Richter), depth_km, pga (g), shaking_intensity (0-10)

    flood       hazard_params:
        water_depth_m, flow_velocity_ms, flood_extent_km2, duration_hours

    typhoon     hazard_params:
        wind_speed_kmh, storm_surge_m, rainfall_mm, track_distance_km
    """
    feat = {"disaster_type": disaster_type}

    if disaster_type == "earthquake":
        m   = hazard_params.get("magnitude", 0)
        pga = hazard_params.get("pga", 0)
        feat["hazard_intensity"]  = min(m / 9.0, 1.0)
        feat["hazard_secondary"]  = min(pga / 2.0, 1.0)
        feat["hazard_duration"]   = 0.0   # earthquakes are short
        feat["hazard_area_factor"]= min(10 ** (m - 4) / 1000, 1.0)

    elif disaster_type == "flood":
        depth    = hazard_params.get("water_depth_m", 0)
        velocity = hazard_params.get("flow_velocity_ms", 0)
        duration = hazard_params.get("duration_hours", 0)
        feat["hazard_intensity"]  = min(depth / 10.0, 1.0)
        feat["hazard_secondary"]  = min(velocity / 5.0, 1.0)
        feat["hazard_duration"]   = min(duration / 168.0, 1.0)   # cap at 1 week
        feat["hazard_area_factor"]= min(hazard_params.get("flood_extent_km2", 0) / 500, 1.0)

    elif disaster_type == "typhoon":
        wind  = hazard_params.get("wind_speed_kmh", 0)
        surge = hazard_params.get("storm_surge_m", 0)
        rain  = hazard_params.get("rainfall_mm", 0)
        feat["hazard_intensity"]  = min(wind / 300.0, 1.0)
        feat["hazard_secondary"]  = min(surge / 10.0, 1.0)
        feat["hazard_duration"]   = min(rain / 1000.0, 1.0)
        feat["hazard_area_factor"]= min(hazard_params.get("track_distance_km", 0) / 1000, 1.0)

    return feat


# ══════════════════════════════════════════════════════════════════
# 4.  IMPACT REGRESSION HEAD
#     GBM that maps (hazard features + pop density + damage score)
#     → 4 impact outputs
# ══════════════════════════════════════════════════════════════════
class ImpactRegressionHead:
    """
    Four separate GBM regressors (one per output).
    Call .fit() once you have training data, or .load() to reload saved models.
    """

    OUTPUTS = ["casualty_count", "building_damage_score",
               "economic_loss_usd", "affected_area_km2"]

    def __init__(self):
        self.models  = {k: GradientBoostingRegressor(
                            n_estimators=200,
                            max_depth=5,
                            learning_rate=0.05,
                            subsample=0.8,
                            random_state=42)
                        for k in self.OUTPUTS}
        self.scaler  = StandardScaler()
        self.fitted  = False

    # ── feature vector used by all 4 regressors ──────────────────
    @staticmethod
    def _to_feature_vector(hazard_feat: dict, pop_density: float,
                           damage_score: float, image_feat: np.ndarray) -> np.ndarray:
        scalar_feats = np.array([
            hazard_feat.get("hazard_intensity",  0),
            hazard_feat.get("hazard_secondary",  0),
            hazard_feat.get("hazard_duration",   0),
            hazard_feat.get("hazard_area_factor",0),
            pop_density / 10_000.0,   # normalise
            damage_score / 4.0,       # normalise to 0-1
        ], dtype=np.float32)
        # Optionally append first 32 dims of image embedding
        img_summary = image_feat[:32] if image_feat is not None and len(image_feat) >= 32 \
                      else np.zeros(32, dtype=np.float32)
        return np.concatenate([scalar_feats, img_summary])

    def fit(self, X: np.ndarray, Y: pd.DataFrame):
        Xs = self.scaler.fit_transform(X)
        for k in self.OUTPUTS:
            if k in Y.columns:
                self.models[k].fit(Xs, Y[k].values)
                print(f"  Trained regressor: {k}")
        self.fitted = True

    def predict(self, x: np.ndarray) -> dict:
        """x: single feature vector (1-D)."""
        xs = self.scaler.transform(x.reshape(1, -1))
        return {k: float(max(0, self.models[k].predict(xs)[0]))
                for k in self.OUTPUTS}

    def save(self, folder: Path):
        folder.mkdir(parents=True, exist_ok=True)
        for k, m in self.models.items():
            joblib.dump(m, folder / f"{k}.pkl")
        joblib.dump(self.scaler, folder / "scaler.pkl")
        print(f"  Saved regression models → {folder}")

    def load(self, folder: Path):
        for k in self.OUTPUTS:
            p = folder / f"{k}.pkl"
            if p.exists():
                self.models[k] = joblib.load(p)
        sc = folder / "scaler.pkl"
        if sc.exists():
            self.scaler = joblib.load(sc)
        self.fitted = True
        print(f"  Loaded regression models from {folder}")


# ══════════════════════════════════════════════════════════════════
# 5.  SYNTHETIC TRAINING DATA GENERATOR
#     Replace with real labelled data when available
# ══════════════════════════════════════════════════════════════════
def generate_synthetic_training_data(n=3000, seed=42):
    """
    Generates plausible (X, Y) pairs for bootstrapping.

    KEY FIX: pop_density (people/km²) is now correctly multiplied by
    affected_area_km2 to get affected_population BEFORE computing
    casualties / economic loss. Previously density alone was used as
    if it were a population count, which produced numbers ~100x too
    small for real-world country densities (0–2000 range).

    Heuristics:
      affected_population = pop_density × affected_area_km2
      casualty_count       ≈ affected_population × hazard × damage × rate
      building_damage_score≈ hazard_intensity × (1 + damage_fraction)
      economic_loss_usd    ≈ affected_population × cost_per_capita × (damage/5)
                             + casualty_count × cost_per_fatality
      affected_area_km2    ≈ hazard_area_factor × base_scale
    """
    rng = np.random.default_rng(seed)
    N   = n

    hi   = rng.uniform(0, 1, N)    # hazard_intensity
    hs   = rng.uniform(0, 1, N)    # hazard_secondary
    hd   = rng.uniform(0, 1, N)    # hazard_duration
    ha   = rng.uniform(0, 1, N)    # hazard_area_factor

    # Real-world population densities span ~1 (Mongolia) to ~8000+ (Monaco,
    # Singapore, dense cities). Sample log-uniform to cover this range.
    pop_density = np.exp(rng.uniform(np.log(1), np.log(8000), N))  # people/km²
    pop_norm    = pop_density / 10_000.0   # normalised feature (0-0.8)

    dmg  = rng.uniform(0, 1, N)    # damage_score normalised (0-1)
    img  = rng.standard_normal((N, 32)).astype(np.float32) * 0.1

    X = np.column_stack([hi, hs, hd, ha, pop_norm, dmg, img])

    noise = lambda scale, n=N: rng.normal(0, scale, n)

    # ── affected area (km²) ────────────────────────────────────────
    area = np.clip(ha * 500 + hd * 100 + noise(20), 0.1, None)

    # ── affected population (people) ───────────────────────────────
    affected_population = pop_density * area

    # ── casualty count ───────────────────────────────────────────────
    # max ~1% of affected population at peak hazard+damage severity
    casualty_rate = 0.01
    casualty = np.clip(
        affected_population * hi * dmg * casualty_rate
        + noise(np.maximum(affected_population * 0.001, 1)),
        0, None
    ).astype(int)

    # ── building damage score (0-5) ──────────────────────────────────
    bldg_score = np.clip(
        hi * (1 + dmg) * 2.5 + noise(0.3), 0, 5
    )

    # ── economic loss (USD) ───────────────────────────────────────────
    cost_per_capita_at_full_damage = 50_000   # USD, scaled by damage/5
    cost_per_fatality              = 100_000  # USD

    econ_loss = np.clip(
        affected_population * cost_per_capita_at_full_damage * (bldg_score / 5.0)
        + casualty * cost_per_fatality
        + noise(affected_population * 1000 + 1),
        0, None
    )

    Y = pd.DataFrame({
        "casualty_count":       casualty,
        "building_damage_score": bldg_score,
        "economic_loss_usd":    econ_loss,
        "affected_area_km2":    area,
    })

    return X, Y


# ══════════════════════════════════════════════════════════════════
# 6.  MAIN AGENT CLASS
# ══════════════════════════════════════════════════════════════════
class ImpactPredictionAgent:
    """
    Full Impact Prediction Agent.

    Usage:
        agent = ImpactPredictionAgent()
        agent.setup()          # loads data, trains models
        result = agent.predict(
            disaster_type = "earthquake",
            hazard_params = {"magnitude": 7.2, "depth_km": 15, "pga": 0.4},
            latitude      = 35.6762,
            longitude     = 139.6503,
            image_path    = r"D:/JAVA/projects/project japan/Damage_disaster_New/sample.jpg"
        )
        agent.report(result)
    """

    def __init__(self):
        self.encoder    = SatelliteDamageEncoder(pretrained=True).to(DEVICE).eval()
        self.regressor  = ImpactRegressionHead()
        self.pop_df     = None

    # ── 6.1  setup ───────────────────────────────────────────────
    def setup(self, force_retrain=False):
        print("\n[1/4] Loading population density data …")
        self.pop_df = load_population(POP_CSV)

        model_path = AGENT_MODEL_DIR / "casualty_count.pkl"
        if model_path.exists() and not force_retrain:
            print("[2/4] Loading saved regression models …")
            self.regressor.load(AGENT_MODEL_DIR)
        else:
            print("[2/4] Training regression models on synthetic data …")
            print("      (replace with real labelled data for production)")
            X, Y = generate_synthetic_training_data(n=3000)
            self.regressor.fit(X, Y)
            self.regressor.save(AGENT_MODEL_DIR)

        print("[3/4] Image encoder ready (ResNet-18 pretrained)")
        print("[4/4] Impact Prediction Agent ready\n")

    # ── 6.2  get population density for any lat/lon (global) ──────
    def _nearest_pop_density(self, lat: float, lon: float) -> float:
        return _country_density(self.pop_df, lat, lon)

    # ── 6.3  single prediction ────────────────────────────────────
    def predict(
        self,
        disaster_type : str,
        hazard_params : dict,
        latitude      : float,
        longitude     : float,
        image_path    : str  = None,
    ) -> dict:

        # a) hazard features
        hf = build_hazard_features(disaster_type, hazard_params)

        # b) population
        pop_density = self._nearest_pop_density(latitude, longitude)

        # c) image encoding
        if image_path and Path(image_path).exists():
            img_feat, dmg_score, dmg_label = self.encoder.encode_image(image_path)
            print(f"  Image damage class: {dmg_label} (score {dmg_score})")
        else:
            img_feat  = np.zeros(512, dtype=np.float32)
            dmg_score = int(hf["hazard_intensity"] * 4)   # estimate from hazard
            dmg_label = SatelliteDamageEncoder.DAMAGE_LABELS[dmg_score]

        # d) feature vector
        x = ImpactRegressionHead._to_feature_vector(hf, pop_density, dmg_score, img_feat)

        # e) regression
        impact = self.regressor.predict(x)

        return {
            "disaster_type"        : disaster_type,
            "location"             : {"latitude": latitude, "longitude": longitude},
            "hazard_params"        : hazard_params,
            "population_density"   : round(pop_density, 1),
            "image_damage_score"   : dmg_score,
            "image_damage_label"   : dmg_label,
            **{k: round(v, 2) for k, v in impact.items()},
        }

    # ── 6.4  batch scan of damage image folder ───────────────────
    def scan_damage_folder(self) -> pd.DataFrame:
        """Encode all images in Damage_disaster_New and return summary DataFrame."""
        print(f"\nScanning: {DAMAGE_IMG_DIR}")
        df = self.encoder.batch_encode_folder(DAMAGE_IMG_DIR)
        if df.empty:
            return df
        summary = df[["file", "damage_score", "damage_label"]].copy()
        out = AGENT_MODEL_DIR / "damage_scan_results.csv"
        summary.to_csv(out, index=False)
        print(f"  Saved scan → {out}")
        return summary

    # ── 6.5  pretty report ───────────────────────────────────────
    @staticmethod
    def report(result: dict):
        sep = "─" * 52
        print(f"\n{'═'*52}")
        print(f"  IMPACT PREDICTION REPORT")
        print(f"{'═'*52}")
        print(f"  Disaster   : {result['disaster_type'].upper()}")
        print(f"  Location   : {result['location']['latitude']:.4f}°N, "
              f"{result['location']['longitude']:.4f}°E")
        print(f"  Pop density: {result['population_density']:,.1f} people/km²")
        print(f"  Img damage : {result['image_damage_label']} "
              f"(score {result['image_damage_score']}/4)")
        print(sep)
        print(f"  Casualty count       : {int(result['casualty_count']):,} people")
        print(f"  Building damage score: {result['building_damage_score']:.1f} / 5.0")
        print(f"  Economic loss        : ${result['economic_loss_usd']:,.0f}")
        print(f"  Affected area        : {result['affected_area_km2']:,.1f} km²")
        print(f"{'═'*52}\n")


# ======================================================================
# 7.  INTEGRATION HELPERS — connect earthquake.py / flood.py / typhoon.py
# ======================================================================

# ── Initialise once and reuse ─────────────────────────────────────
_agent = None

def get_agent() -> ImpactPredictionAgent:
    global _agent
    if _agent is None:
        _agent = ImpactPredictionAgent()
        _agent.setup()
    return _agent


# ════════════════════════════════════════════════════════════════════
# earthquake.py  →  add this function at the bottom of your file
# ════════════════════════════════════════════════════════════════════
def earthquake_to_impact(eq_prediction: dict, lat: float, lon: float,
                          image_path: str = None) -> dict:
    """
    eq_prediction: whatever your earthquake model returns, e.g.
        {
          "magnitude"        : 6.8,
          "predicted_depth"  : 12.3,
          "pga"              : 0.38,
          "shaking_intensity": 7.9
        }
    """
    # Map your model's key names → what the agent expects
    hazard_params = {
        "magnitude"        : eq_prediction.get("magnitude", 0),
        "depth_km"         : eq_prediction.get("predicted_depth",
                             eq_prediction.get("depth_km", 10)),
        "pga"              : eq_prediction.get("pga", 0),
        "shaking_intensity": eq_prediction.get("shaking_intensity", 0),
    }
    return get_agent().predict(
        disaster_type = "earthquake",
        hazard_params = hazard_params,
        latitude      = lat,
        longitude     = lon,
        image_path    = image_path,
    )


# ════════════════════════════════════════════════════════════════════
# flood.py  →  add this function at the bottom of your file
# ════════════════════════════════════════════════════════════════════
def flood_to_impact(flood_prediction: dict, lat: float, lon: float,
                    image_path: str = None) -> dict:
    """
    flood_prediction: whatever your flood.py / flood_model.pkl returns, e.g.
        {
          "water_depth_m"   : 2.8,
          "flow_velocity"   : 1.5,
          "extent_km2"      : 85,
          "duration_hours"  : 36
        }
    """
    hazard_params = {
        "water_depth_m"   : flood_prediction.get("water_depth_m",
                            flood_prediction.get("depth", 0)),
        "flow_velocity_ms": flood_prediction.get("flow_velocity_ms",
                            flood_prediction.get("flow_velocity", 0)),
        "flood_extent_km2": flood_prediction.get("flood_extent_km2",
                            flood_prediction.get("extent_km2", 0)),
        "duration_hours"  : flood_prediction.get("duration_hours", 24),
    }
    return get_agent().predict(
        disaster_type = "flood",
        hazard_params = hazard_params,
        latitude      = lat,
        longitude     = lon,
        image_path    = image_path,
    )


# ════════════════════════════════════════════════════════════════════
# typhoon.py  →  add this function at the bottom of your file
# ════════════════════════════════════════════════════════════════════
def typhoon_to_impact(typhoon_prediction: dict, lat: float, lon: float,
                      image_path: str = None) -> dict:
    """
    typhoon_prediction: whatever your typhoon model returns, e.g.
        {
          "wind_speed_kmh"   : 185,
          "storm_surge_m"    : 3.2,
          "rainfall_mm"      : 480,
          "track_distance_km": 200
        }
    """
    hazard_params = {
        "wind_speed_kmh"   : typhoon_prediction.get("wind_speed_kmh",
                             typhoon_prediction.get("wind_speed", 0)),
        "storm_surge_m"    : typhoon_prediction.get("storm_surge_m",
                             typhoon_prediction.get("surge", 0)),
        "rainfall_mm"      : typhoon_prediction.get("rainfall_mm",
                             typhoon_prediction.get("rainfall", 0)),
        "track_distance_km": typhoon_prediction.get("track_distance_km", 0),
    }
    return get_agent().predict(
        disaster_type = "typhoon",
        hazard_params = hazard_params,
        latitude      = lat,
        longitude     = lon,
        image_path    = image_path,
    )


# ======================================================================
# 8.  DEMO RUNNER — run this file directly to see example scenarios
# ======================================================================

def main():
    agent = ImpactPredictionAgent()
    agent.setup()

    # ── Example 1: Earthquake near Tokyo ─────────────────────────
    print("=" * 52)
    print("SCENARIO 1 — Earthquake (Tokyo region)")
    result_eq = agent.predict(
        disaster_type = "earthquake",
        hazard_params = {
            "magnitude"        : 7.2,
            "depth_km"         : 15,
            "pga"              : 0.45,     # peak ground acceleration (g)
            "shaking_intensity": 8.5,
        },
        latitude  = 35.6762,
        longitude = 139.6503,
        image_path= None,   # replace with actual image path if available
        # image_path = r"D:\JAVA\projects\project japan\Damage_disaster_New\eq_sample.jpg"
    )
    agent.report(result_eq)

    # ── Example 2: Flood near Osaka ───────────────────────────────
    print("=" * 52)
    print("SCENARIO 2 — Flood (Osaka)")
    result_fl = agent.predict(
        disaster_type = "flood",
        hazard_params = {
            "water_depth_m"     : 3.5,
            "flow_velocity_ms"  : 2.1,
            "flood_extent_km2"  : 120,
            "duration_hours"    : 48,
        },
        latitude  = 34.6937,
        longitude = 135.5023,
    )
    agent.report(result_fl)

    # ── Example 3: Typhoon — Okinawa ─────────────────────────────
    print("=" * 52)
    print("SCENARIO 3 — Typhoon (Okinawa)")
    result_ty = agent.predict(
        disaster_type = "typhoon",
        hazard_params = {
            "wind_speed_kmh"   : 210,
            "storm_surge_m"    : 4.0,
            "rainfall_mm"      : 650,
            "track_distance_km": 320,
        },
        latitude  = 26.2124,
        longitude = 127.6809,
    )
    agent.report(result_ty)

    # ── Bonus: Scan all damage images in folder ───────────────────
    print("=" * 52)
    print("SCANNING damage image folder …")
    df = agent.scan_damage_folder()
    if not df.empty:
        print("\nDamage summary:")
        print(df["damage_label"].value_counts().to_string())


if __name__ == "__main__":
    main()


if __name__ == "__main__":
    main()
