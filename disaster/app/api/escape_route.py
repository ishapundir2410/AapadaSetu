import subprocess
import sys
import json
import os
import glob
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter()

class EscapeRouteRequest(BaseModel):
    lat: float
    lon: float
    disaster_type: str = "flood"  # flood or typhoon

@router.post("/escape-route")
def get_escape_route(request: EscapeRouteRequest):
    """
    Get AI-computed escape route for a given location and disaster type.
    Uses pre-computed escape route JSON files from the ML model.
    """
    try:
        # Path to escape route output folder
        output_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "../../../../escape_route_output")
        )

        # Find latest JSON file matching disaster type
        pattern = os.path.join(output_dir, f"escape_route_{request.disaster_type}_*.json")
        files = sorted(glob.glob(pattern), reverse=True)  # latest first

        if not files:
            raise HTTPException(
                status_code=404,
                detail=f"No escape route data found for disaster type: {request.disaster_type}"
            )

        # Load the latest escape route file
        latest_file = files[0]
        with open(latest_file, "r") as f:
            route_data = json.load(f)

        # Return clean response
        return {
            "status": "success",
            "disaster_type": request.disaster_type,
            "risk_level": route_data.get("risk_level", "High"),
            "origin": route_data.get("origin"),
            "best_safe_zone": route_data.get("best_safe_zone"),
            "all_safe_zones": route_data.get("all_safe_zones", [])[:5],  # top 5
            "estimated_drive_min": route_data.get("estimated_drive_min"),
            "estimated_walk_min": route_data.get("estimated_walk_min"),
            "source_file": os.path.basename(latest_file)
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Escape route error: {str(e)}")


@router.post("/earthquake-risk")
def get_earthquake_risk(lat: float, lon: float, depth: float = 10.0, mag: float = 5.0):
    """
    Predict earthquake severity using trained XGBoost model.
    """
    try:
        import joblib
        import numpy as np

        model_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "../../../../models/saved/earthquake_model.pkl")
        )
        scaler_path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "../../../../models/saved/earthquake_scaler.pkl")
        )

        model = joblib.load(model_path)
        scaler = joblib.load(scaler_path)

        from datetime import datetime
        now = datetime.now()

        # Features: latitude, longitude, depth, mag, gap, month, hour
        features = np.array([[lat, lon, depth, mag, 45, now.month, now.hour]])
        features_scaled = scaler.transform(features)

        prediction = model.predict(features_scaled)[0]
        probabilities = model.predict_proba(features_scaled)[0]

        severity_map = {0: "Medium", 1: "High", 2: "Critical"}
        severity = severity_map.get(int(prediction), "Unknown")

        return {
            "status": "success",
            "location": {"lat": lat, "lon": lon},
            "magnitude": mag,
            "depth_km": depth,
            "predicted_severity": severity,
            "confidence": float(max(probabilities)) * 100,
            "probabilities": {
                "Medium": float(probabilities[0]) * 100,
                "High": float(probabilities[1]) * 100,
                "Critical": float(probabilities[2]) * 100,
            }
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Earthquake prediction error: {str(e)}")
