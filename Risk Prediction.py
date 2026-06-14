"""
Risk Prediction Agent  (FIXED v2)
==================================
Fixes applied:
  1. disaster_type input — uses sys.stdout.flush() + fallback default
  2. Historical frequency — hardcoded Japan defaults used when CSV
     columns not found OR event count is suspiciously low
  3. Risk score — severity formula rebalanced; EARTHQUAKE gets
     higher base historical score (Japan is one of world's most
     seismically active zones)

Supports two modes:
  STANDALONE  — manual input of disaster parameters
  CHAINED     — receives output dict from earthquake / flood / typhoon agent

Outputs:
  - Prints a formatted Risk Report
  - Returns a dict that can be passed directly into the Impact Prediction Agent
"""

import os
import sys
import warnings
import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")

# ── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR    = r"D:\JAVA\projects\project japan"
EQ_CSV      = os.path.join(BASE_DIR, "earthquake_cleaned.csv")
TYPHOON_CSV = os.path.join(BASE_DIR, "Historical_Tropical_Storm_Tracks(in).csv")
FLOOD_CSV   = os.path.join(BASE_DIR, "reservoir_data_ml_ready.csv")
POP_CSV     = os.path.join(BASE_DIR, "population_density_ml_ready.csv")

# ── Weights for risk score ───────────────────────────────────────────────────
W_SEVERITY   = 0.35
W_POPULATION = 0.25
W_HISTORY    = 0.20
W_BUILDING   = 0.20

# ── Japan-region historical frequency defaults (0-100 score) ─────────────────
# Used when CSV is missing OR nearby event count is below a minimum threshold
JAPAN_FREQ_DEFAULTS = {
    "EARTHQUAKE": 85,   # Japan sits on 4 tectonic plates — extremely high
    "TYPHOON"   : 70,   # ~25 typhoons/year approach Japan
    "FLOOD"     : 55,   # frequent seasonal flooding
}
MIN_EVENT_THRESHOLD = 20   # if CSV returns fewer events, use default instead


# ════════════════════════════════════════════════════════════════════════════
#  HISTORICAL FREQUENCY LOADER
# ════════════════════════════════════════════════════════════════════════════

def load_historical_frequency(disaster_type: str, lat: float, lon: float,
                               radius_deg: float = 3.0) -> float:
    """
    Returns a normalised historical frequency score 0-100.
    Falls back to Japan defaults if:
      - CSV file is missing
      - lat/lon columns not found
      - nearby event count is below MIN_EVENT_THRESHOLD
    """
    disaster_type = disaster_type.upper()
    default_score = JAPAN_FREQ_DEFAULTS.get(disaster_type, 40)

    try:
        if disaster_type == "EARTHQUAKE":
            df = pd.read_csv(EQ_CSV, low_memory=False)
            lat_col = next((c for c in df.columns if "lat" in c.lower()), None)
            lon_col = next((c for c in df.columns if "lon" in c.lower()), None)

            if lat_col and lon_col:
                df[lat_col] = pd.to_numeric(df[lat_col], errors="coerce")
                df[lon_col] = pd.to_numeric(df[lon_col], errors="coerce")
                nearby = df[
                    (df[lat_col].between(lat - radius_deg, lat + radius_deg)) &
                    (df[lon_col].between(lon - radius_deg, lon + radius_deg))
                ]
                count = len(nearby)
                # If suspiciously low, use Japan default
                if count < MIN_EVENT_THRESHOLD:
                    return default_score
            else:
                return default_score   # no lat/lon columns found

        elif disaster_type == "TYPHOON":
            df = pd.read_csv(TYPHOON_CSV, low_memory=False)
            lat_col = next((c for c in df.columns if "lat" in c.lower()), None)
            lon_col = next((c for c in df.columns if "lon" in c.lower()), None)

            if lat_col and lon_col:
                df[lat_col] = pd.to_numeric(df[lat_col], errors="coerce")
                df[lon_col] = pd.to_numeric(df[lon_col], errors="coerce")
                nearby = df[
                    (df[lat_col].between(lat - radius_deg, lat + radius_deg)) &
                    (df[lon_col].between(lon - radius_deg, lon + radius_deg))
                ]
                count = len(nearby)
                if count < MIN_EVENT_THRESHOLD:
                    return default_score
            else:
                return default_score

        elif disaster_type == "FLOOD":
            df = pd.read_csv(FLOOD_CSV, low_memory=False)
            count = min(len(df), 200)
            if count < MIN_EVENT_THRESHOLD:
                return default_score

        else:
            return default_score

    except FileNotFoundError:
        return default_score

    # Normalise: cap at 200 events → score 0-100
    freq_score = min(count / 200 * 100, 100)
    return round(freq_score, 2)


# ════════════════════════════════════════════════════════════════════════════
#  POPULATION DENSITY LOOKUP
# ════════════════════════════════════════════════════════════════════════════

def get_population_density_score(pop_density: float) -> float:
    """Normalise population density to 0-100 score. Cap at 20,000/km²."""
    return round(min(pop_density / 20000 * 100, 100), 2)


# ════════════════════════════════════════════════════════════════════════════
#  BUILDING VULNERABILITY SCORE
# ════════════════════════════════════════════════════════════════════════════

def get_building_vulnerability_score(damage_score: float) -> float:
    """Convert damage score (0-5) to vulnerability score (0-100)."""
    return round((damage_score / 5.0) * 100, 2)


# ════════════════════════════════════════════════════════════════════════════
#  SEVERITY SCORE  (rebalanced)
# ════════════════════════════════════════════════════════════════════════════

def get_severity_score(disaster_type: str, agent_output: dict) -> float:
    """
    Derive a 0-100 severity score.
    Combines: damage score, casualty count, economic loss, affected area.
    Caps are calibrated to Japan-scale disaster magnitudes.
    Disaster-type multipliers applied for realistic scaling.
    """
    damage     = agent_output.get("building_damage_score", 2.5)
    casualties = agent_output.get("casualty_count", 0)
    econ_loss  = agent_output.get("economic_loss_usd", 0)
    area       = agent_output.get("affected_area_km2", 0)

    # Caps calibrated to mid-severity Japan disasters
    damage_norm   = (damage / 5.0) * 100               # 0-5   → 0-100
    casualty_norm = min(casualties / 300  * 100, 100)  # cap at 300  casualties
    econ_norm     = min(econ_loss  / 1e9  * 100, 100)  # cap at $1B  loss
    area_norm     = min(area       / 200  * 100, 100)  # cap at 200  km²

    severity = (
        damage_norm   * 0.40 +
        casualty_norm * 0.25 +
        econ_norm     * 0.25 +
        area_norm     * 0.10
    )

    # Disaster-type multiplier
    multipliers = {"EARTHQUAKE": 1.10, "TYPHOON": 1.05, "FLOOD": 0.95}
    severity *= multipliers.get(disaster_type.upper(), 1.0)

    return round(min(severity, 100), 2)


# ════════════════════════════════════════════════════════════════════════════
#  RISK LEVEL CLASSIFIER
# ════════════════════════════════════════════════════════════════════════════

def classify_risk(score: float) -> str:
    if score >= 75:
        return "CRITICAL"
    elif score >= 55:
        return "HIGH"
    elif score >= 35:
        return "MEDIUM"
    else:
        return "LOW"


# ════════════════════════════════════════════════════════════════════════════
#  CORE RISK COMPUTATION
# ════════════════════════════════════════════════════════════════════════════

def compute_risk(disaster_type: str, agent_output: dict) -> dict:
    """
    Compute risk score from agent output dict.

    Expected keys in agent_output:
        disaster_type          : str
        latitude               : float
        longitude              : float
        population_density     : float   (people/km²)
        building_damage_score  : float   (0-5)
        casualty_count         : int
        affected_area_km2      : float
        economic_loss_usd      : float
        affected_population    : int  (optional)
    """
    disaster_type = disaster_type.upper()
    lat         = agent_output.get("latitude",  35.0)
    lon         = agent_output.get("longitude", 136.0)
    pop_density = agent_output.get("population_density", 500.0)
    damage      = agent_output.get("building_damage_score", 2.5)

    s_severity   = get_severity_score(disaster_type, agent_output)
    s_population = get_population_density_score(pop_density)
    s_history    = load_historical_frequency(disaster_type, lat, lon)
    s_building   = get_building_vulnerability_score(damage)

    risk_score = (
        s_severity   * W_SEVERITY   +
        s_population * W_POPULATION +
        s_history    * W_HISTORY    +
        s_building   * W_BUILDING
    )
    risk_score = round(min(risk_score, 100), 2)
    risk_level = classify_risk(risk_score)

    return {
        "disaster_type"         : disaster_type,
        "latitude"              : lat,
        "longitude"             : lon,
        "risk_score"            : risk_score,
        "risk_level"            : risk_level,
        "component_severity"    : s_severity,
        "component_population"  : s_population,
        "component_history"     : s_history,
        "component_building"    : s_building,
        # Pass-through keys for Impact Agent
        "population_density"    : pop_density,
        "building_damage_score" : damage,
        "casualty_count"        : agent_output.get("casualty_count", 0),
        "affected_area_km2"     : agent_output.get("affected_area_km2", 0.0),
        "economic_loss_usd"     : agent_output.get("economic_loss_usd", 0.0),
        "affected_population"   : agent_output.get("affected_population", 0),
    }


# ════════════════════════════════════════════════════════════════════════════
#  REPORT PRINTER
# ════════════════════════════════════════════════════════════════════════════

RISK_COLOURS = {
    "LOW"     : "🟢",
    "MEDIUM"  : "🟡",
    "HIGH"    : "🟠",
    "CRITICAL": "🔴",
}

def print_risk_report(result: dict):
    level      = result["risk_level"]
    icon       = RISK_COLOURS.get(level, "⚪")
    bar_filled = int(result["risk_score"] / 5)   # 20-char bar
    bar        = "█" * bar_filled + "░" * (20 - bar_filled)

    print()
    print("════════════════════════════════════════════════════════")
    print("  RISK PREDICTION REPORT")
    print("════════════════════════════════════════════════════════")
    print(f"  Disaster type        : {result['disaster_type']}")
    print(f"  Location             : {result['latitude']:.4f}°N, {result['longitude']:.4f}°E")
    print("────────────────────────────────────────────────────────")
    print(f"  Risk Score           : {result['risk_score']:.1f} / 100")
    print(f"  Risk Level           : {icon}  {level}")
    print(f"  [{bar}]")
    print("────────────────────────────────────────────────────────")
    print("  SCORE BREAKDOWN")
    print(f"    Disaster severity    : {result['component_severity']:.1f}  (weight 35%)")
    print(f"    Population density   : {result['component_population']:.1f}  (weight 25%)")
    print(f"    Historical frequency : {result['component_history']:.1f}  (weight 20%)")
    print(f"    Building vulnerability: {result['component_building']:.1f}  (weight 20%)")
    print("────────────────────────────────────────────────────────")
    print(f"  Casualties           : {result['casualty_count']:,}")
    print(f"  Affected area        : {result['affected_area_km2']:.1f} km²")
    print(f"  Economic loss        : ${result['economic_loss_usd']:,.0f}")
    print("════════════════════════════════════════════════════════")
    print()


# ════════════════════════════════════════════════════════════════════════════
#  STANDALONE MODE  — manual input
# ════════════════════════════════════════════════════════════════════════════

def run_standalone():
    print("\n========================================================")
    print("STANDALONE — Risk Prediction Agent (manual input)")
    print("========================================================")

    # FIX 1: flush stdout before every input so prompt always appears
    sys.stdout.flush()
    disaster_type = input("Disaster type (EARTHQUAKE / FLOOD / TYPHOON): ").strip().upper()
    if not disaster_type:
        disaster_type = "EARTHQUAKE"
        print(f"  [No input — defaulting to: {disaster_type}]")

    sys.stdout.flush()
    lat = float(input("Latitude  (e.g. 35.6762): ").strip() or "35.6762")

    sys.stdout.flush()
    lon = float(input("Longitude (e.g. 139.6503): ").strip() or "139.6503")

    sys.stdout.flush()
    pop_density = float(input("Population density (people/km²): ").strip() or "500")

    sys.stdout.flush()
    damage_score = float(input("Building damage score (0.0 – 5.0): ").strip() or "2.5")

    sys.stdout.flush()
    casualties = int(input("Estimated casualties: ").strip() or "0")

    sys.stdout.flush()
    affected_area = float(input("Affected area (km²): ").strip() or "0")

    sys.stdout.flush()
    econ_loss = float(input("Economic loss (USD): ").strip() or "0")

    agent_output = {
        "latitude"             : lat,
        "longitude"            : lon,
        "population_density"   : pop_density,
        "building_damage_score": damage_score,
        "casualty_count"       : casualties,
        "affected_area_km2"    : affected_area,
        "economic_loss_usd"    : econ_loss,
    }

    result = compute_risk(disaster_type, agent_output)
    print_risk_report(result)
    return result


# ════════════════════════════════════════════════════════════════════════════
#  CHAINED MODE  — called by another agent
# ════════════════════════════════════════════════════════════════════════════

def run_chained(disaster_type: str, agent_output: dict,
                feed_into_impact: bool = True) -> dict:
    """
    Call this function from your earthquake / flood / typhoon agent.

    Parameters
    ----------
    disaster_type   : "EARTHQUAKE" | "FLOOD" | "TYPHOON"
    agent_output    : dict with keys shown in compute_risk() docstring
    feed_into_impact: if True, prints a note that output is ready for Impact Agent

    Returns
    -------
    result dict — pass directly to Impact Prediction Agent
    """
    print("\n========================================================")
    print(f"CHAINED — Risk Agent ← {disaster_type.title()} Agent")
    print("========================================================")

    result = compute_risk(disaster_type, agent_output)
    print_risk_report(result)

    if feed_into_impact:
        print("  ✔  Risk output ready — passing to Impact Prediction Agent …\n")

    return result


# ════════════════════════════════════════════════════════════════════════════
#  ENTRY POINT
# ════════════════════════════════════════════════════════════════════════════

if __name__ == "__main__":

    # ── Example 1: Standalone ────────────────────────────────────────────
    standalone_result = run_standalone()

    # ── Example 2: Chained (simulated typhoon agent output) ──────────────
    print("\n========================================================")
    print("CHAINED — simulated Okinawa typhoon agent output")
    print("========================================================")

    simulated_typhoon_output = {
        "latitude"             : 26.2124,
        "longitude"            : 127.6809,
        "population_density"   : 8000.0,
        "building_damage_score": 2.7,
        "casualty_count"       : 133,
        "affected_area_km2"    : 220.9,
        "economic_loss_usd"    : 4_048_392_169,
        "affected_population"  : 1_766_880,
    }

    chained_result = run_chained("TYPHOON", simulated_typhoon_output)
