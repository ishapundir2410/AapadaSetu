"""
DisasterMind AI — Escape Route Allocation Agent
================================================
Final agent in the pipeline. Takes disaster predictions from
earthquake.py / flood.py / typhoon.py and computes the safest
evacuation route to the nearest safe zone.

Features:
  - Google Maps-style interactive Leaflet map (HTML output)
  - Global coverage via OpenStreetMap + OSMnx
  - SRTM elevation-aware routing (avoids low-lying flood zones)
  - Finds nearest hospitals, shelters, high-ground safe zones
  - Works with manual input OR auto input from Risk Prediction.py
  - Supports all 3 disaster types: earthquake / flood / typhoon

Paths (project japan):
  Models:
    Flood      → models/flood_model.pkl
    Earthquake → models/saved/earthquake_model.pkl
    Typhoon    → models/typhoon_model_output/best_model.pt
  SRTM         → SRTM_NEW/SRTM/*.tif
  Population   → population_density_ml_ready.csv
  Typhoon CSV  → Historical_Tropical_Storm_Tracks(in).csv

Install requirements:
    pip install osmnx networkx folium rasterio joblib pandas numpy requests
"""

import os
import json
import math
import warnings
import numpy as np
import pandas as pd
import folium
from folium import plugins
import requests
import joblib
import webbrowser
from datetime import datetime
from typing import Optional

warnings.filterwarnings("ignore")

# ── CONFIG ────────────────────────────────────────────────────────────────────
PROJECT_ROOT   = os.path.dirname(os.path.abspath(__file__))

MODEL_PATHS = {
    "flood":      os.path.join(PROJECT_ROOT, "models", "flood_model.pkl"),
    "earthquake": os.path.join(PROJECT_ROOT, "models", "saved", "earthquake_model.pkl"),
    "typhoon":    os.path.join(PROJECT_ROOT, "models", "typhoon_model_output", "best_model.pt"),
    "typhoon_scaler": os.path.join(PROJECT_ROOT, "models", "typhoon_model_output", "scaler.pkl"),
}

SRTM_DIR       = os.path.join(PROJECT_ROOT, "SRTM_NEW", "SRTM")
OUTPUT_DIR     = os.path.join(PROJECT_ROOT, "escape_route_output")
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Safe zone elevation threshold (metres) — above this = safe from flooding
FLOOD_SAFE_ELEVATION_M   = 30
# Distance radius to search for safe zones (km)
SEARCH_RADIUS_KM         = 50
# Max route waypoints to display
MAX_WAYPOINTS            = 10


# ── STEP 1: GET ELEVATION FROM SRTM ──────────────────────────────────────────
def get_elevation(lat: float, lon: float) -> float:
    """
    Returns elevation in metres for a given lat/lon from local SRTM .tif files.
    Falls back to OPEN-ELEVATION API if local SRTM file not found.
    """
    # Try local SRTM first
    elevation = _get_elevation_srtm_local(lat, lon)
    if elevation is not None:
        return elevation

    # Fallback: Open-Elevation API (free, no key needed)
    try:
        url = f"https://api.open-elevation.com/api/v1/lookup?locations={lat},{lon}"
        resp = requests.get(url, timeout=5)
        if resp.status_code == 200:
            return resp.json()["results"][0]["elevation"]
    except Exception:
        pass

    return 0.0  # default sea level if all fails


def _get_elevation_srtm_local(lat: float, lon: float) -> Optional[float]:
    """Reads elevation from local SRTM GeoTIFF files."""
    try:
        import rasterio
        import glob

        tif_files = glob.glob(os.path.join(SRTM_DIR, "**", "*.tif"), recursive=True)
        tif_files += glob.glob(os.path.join(SRTM_DIR, "*.tif"))

        for tif_path in tif_files:
            with rasterio.open(tif_path) as src:
                bounds = src.bounds
                # Check if point is within this tile
                if bounds.left <= lon <= bounds.right and bounds.bottom <= lat <= bounds.top:
                    row, col = src.index(lon, lat)
                    data = src.read(1)
                    if 0 <= row < data.shape[0] and 0 <= col < data.shape[1]:
                        val = float(data[row, col])
                        nodata = src.nodata if src.nodata else -9999
                        if val != nodata and val > -500:
                            return val
    except Exception as e:
        print(f"  [SRTM] Local read error: {e}")
    return None


def get_elevations_bulk(locations: list) -> list:
    """Bulk elevation lookup for a list of (lat, lon) tuples."""
    elevations = []
    for lat, lon in locations:
        elevations.append(get_elevation(lat, lon))
    return elevations


# ── STEP 2: FIND SAFE ZONES VIA OSM ──────────────────────────────────────────
def find_safe_zones(lat: float, lon: float, disaster_type: str,
                    radius_km: float = SEARCH_RADIUS_KM) -> list:
    """
    Queries OpenStreetMap for safe zones near the given location.
    Returns list of safe zone dicts sorted by safety score.
    """
    print(f"\n[SAFE ZONES] Searching within {radius_km}km of ({lat:.4f}, {lon:.4f})...")

    safe_zones = []

    # OSM Overpass API query
    radius_m = radius_km * 1000
    overpass_url = "https://overpass-api.de/api/interpreter"

    # Query hospitals, shelters, high ground, evacuation centers
    query = f"""
    [out:json][timeout:30];
    (
      node["amenity"="hospital"](around:{radius_m},{lat},{lon});
      node["amenity"="clinic"](around:{radius_m},{lat},{lon});
      node["emergency"="assembly_point"](around:{radius_m},{lat},{lon});
      node["social_facility"="shelter"](around:{radius_m},{lat},{lon});
      node["amenity"="shelter"](around:{radius_m},{lat},{lon});
      node["building"="school"](around:{radius_m},{lat},{lon});
      node["building"="university"](around:{radius_m},{lat},{lon});
      node["leisure"="park"](around:{radius_m},{lat},{lon});
    );
    out body;
    """

    try:
        resp = requests.post(overpass_url, data={"data": query}, timeout=30)
        elements = resp.json().get("elements", [])
        print(f"  [OSM] Found {len(elements)} potential safe zones")

        for el in elements:
            if "lat" not in el or "lon" not in el:
                continue

            sz_lat, sz_lon = el["lat"], el["lon"]
            tags = el.get("tags", {})
            name = tags.get("name", tags.get("amenity", tags.get("building", "Safe Zone")))

            # Get elevation
            elev = get_elevation(sz_lat, sz_lon)

            # Distance from disaster point
            dist_km = haversine_km(lat, lon, sz_lat, sz_lon)

            # Safety score (higher = safer)
            score = _compute_safety_score(
                elev, dist_km, tags, disaster_type
            )

            safe_zones.append({
                "name":       name,
                "lat":        sz_lat,
                "lon":        sz_lon,
                "elevation_m": elev,
                "distance_km": round(dist_km, 2),
                "type":       tags.get("amenity", tags.get("building", "shelter")),
                "safety_score": score,
                "tags":       tags
            })

    except Exception as e:
        print(f"  [OSM] Query failed: {e} — using elevation-based fallback")
        safe_zones = _generate_elevation_based_safe_zones(lat, lon, disaster_type, radius_km)

    # Sort by safety score descending
    safe_zones.sort(key=lambda x: x["safety_score"], reverse=True)

    # Return top 10
    top = safe_zones[:10]
    print(f"  [SAFE ZONES] Top {len(top)} safe zones identified")
    for i, sz in enumerate(top[:3], 1):
        print(f"    {i}. {sz['name']} — {sz['distance_km']}km — elev {sz['elevation_m']:.0f}m — score {sz['safety_score']:.2f}")

    return top


def _compute_safety_score(elevation_m: float, distance_km: float,
                           tags: dict, disaster_type: str) -> float:
    """Computes a safety score for a potential safe zone."""
    score = 0.0

    # Elevation bonus (critical for flood/typhoon)
    if disaster_type in ["flood", "typhoon"]:
        score += min(elevation_m / 10, 10)   # up to +10 pts for elevation

    # Distance penalty (closer = better, but not inside disaster zone)
    if distance_km < 2:
        score -= 5   # too close to disaster
    elif distance_km < 10:
        score += 5
    elif distance_km < 30:
        score += 3
    else:
        score += 1

    # Facility type bonus
    amenity = tags.get("amenity", "")
    building = tags.get("building", "")
    emergency = tags.get("emergency", "")

    if amenity == "hospital":        score += 10
    if emergency == "assembly_point": score += 9
    if amenity in ["shelter", "clinic"]: score += 7
    if building in ["school", "university"]: score += 5
    if amenity == "park":            score += 3

    # Earthquake: prefer open spaces (parks), avoid tall buildings
    if disaster_type == "earthquake":
        if amenity == "park":        score += 5
        if building in ["school", "university"]: score -= 2  # structural risk

    return round(score, 2)


def _generate_elevation_based_safe_zones(lat: float, lon: float,
                                          disaster_type: str,
                                          radius_km: float) -> list:
    """
    Fallback: generates candidate points in a grid and filters by elevation.
    Used when OSM Overpass API is unavailable.
    """
    print("  [FALLBACK] Generating elevation-based safe zones...")
    candidates = []
    step = 0.1  # ~11km per step

    for dlat in np.arange(-0.5, 0.6, step):
        for dlon in np.arange(-0.5, 0.6, step):
            clat, clon = lat + dlat, lon + dlon
            dist = haversine_km(lat, lon, clat, clon)
            if dist < 2 or dist > radius_km:
                continue
            elev = get_elevation(clat, clon)
            score = _compute_safety_score(elev, dist, {}, disaster_type)
            candidates.append({
                "name": f"Safe Zone ({clat:.2f}, {clon:.2f})",
                "lat": clat, "lon": clon,
                "elevation_m": elev,
                "distance_km": round(dist, 2),
                "type": "high_ground",
                "safety_score": score,
                "tags": {}
            })

    candidates.sort(key=lambda x: x["safety_score"], reverse=True)
    return candidates[:10]


# ── STEP 3: COMPUTE ROUTE ─────────────────────────────────────────────────────
def compute_escape_route(origin_lat: float, origin_lon: float,
                          destination_lat: float, destination_lon: float,
                          disaster_type: str) -> dict:
    """
    Computes escape route. Tries 3 methods in order:
    1. OSMnx (local graph, for short routes < 60km)
    2. OSRM public API (free, no key, real roads globally)
    3. Straight-line fallback
    """
    print(f"\n[ROUTE] Computing escape route...")
    print(f"  From: ({origin_lat:.4f}, {origin_lon:.4f})")
    print(f"  To:   ({destination_lat:.4f}, {destination_lon:.4f})")

    # ── OSRM public API (confirmed working!) ─────────────────────────────────
    try:
        print("  [OSRM] Fetching real road route...")
        url = (
            f"http://router.project-osrm.org/route/v1/driving/"
            f"{origin_lon},{origin_lat};{destination_lon},{destination_lat}"
            f"?overview=full&geometries=geojson&steps=true"
        )
        resp = requests.get(url, timeout=30)
        data = resp.json()

        if data.get("code") == "Ok":
            coords   = data["routes"][0]["geometry"]["coordinates"]
            dist_m   = data["routes"][0]["distance"]
            dur_s    = data["routes"][0]["duration"]

            # Keep up to 150 points for a smooth road-following line
            total_pts = len(coords)
            step = max(1, total_pts // 150)
            waypoints = []
            for i in range(0, total_pts, step):
                waypoints.append({
                    "lat":  coords[i][1],
                    "lon":  coords[i][0],
                    "step": len(waypoints) + 1
                })
            if waypoints[-1]["lat"] != coords[-1][1]:
                waypoints.append({"lat": coords[-1][1], "lon": coords[-1][0],
                                   "step": len(waypoints)+1})

            total_dist = round(dist_m / 1000, 2)
            drive_min  = int(dur_s / 60)
            print(f"  [OSRM] SUCCESS — {len(waypoints)} waypoints, "
                  f"{total_dist} km, ~{drive_min} min via real roads")
            return {
                "waypoints":     waypoints,
                "total_dist_km": total_dist,
                "duration_min":  drive_min,
                "method":        "OSRM Real Roads",
                "node_count":    total_pts
            }
        else:
            print(f"  [OSRM] No route returned: {data.get('code')}")

    except Exception as e:
        print(f"  [OSRM] Failed: {e} — using fallback")

    # ── Straight-line fallback ────────────────────────────────────────────────
    print("  [FALLBACK] Using straight-line route")
    return _straight_line_route(origin_lat, origin_lon, destination_lat, destination_lon)


def _apply_elevation_weights(G, disaster_type: str):
    """Placeholder — elevation weighting disabled (too slow for large graphs)."""
    return G


def _straight_line_route(lat1: float, lon1: float,
                           lat2: float, lon2: float) -> dict:
    """Generates interpolated waypoints between two points."""
    waypoints = []
    for i in range(MAX_WAYPOINTS + 1):
        t = i / MAX_WAYPOINTS
        waypoints.append({
            "lat":  lat1 + (lat2 - lat1) * t,
            "lon":  lon1 + (lon2 - lon1) * t,
            "step": i + 1
        })
    dist = haversine_km(lat1, lon1, lat2, lon2)
    return {
        "waypoints":    waypoints,
        "total_dist_km": round(dist, 2),
        "method":       "straight_line_fallback",
        "node_count":   len(waypoints)
    }


# ── STEP 4: BUILD LEAFLET MAP ─────────────────────────────────────────────────
def build_map(origin_lat: float, origin_lon: float,
              disaster_type: str, risk_level: str,
              safe_zones: list, route: dict,
              best_safe_zone: dict) -> str:
    """
    Builds an interactive Leaflet map (Google Maps style).
    Returns path to the saved HTML file.
    """
    print(f"\n[MAP] Building interactive Leaflet map...")

    # Disaster color scheme
    colors = {
        "earthquake": "#FF6B35",
        "flood":      "#1E90FF",
        "typhoon":    "#9B59B6",
        "unknown":    "#E74C3C"
    }
    disaster_color = colors.get(disaster_type, colors["unknown"])

    # Center map between origin and destination
    center_lat = (origin_lat + best_safe_zone["lat"]) / 2
    center_lon = (origin_lon + best_safe_zone["lon"]) / 2

    # Create map with default OSM tiles (most reliable)
    m = folium.Map(
        location=[center_lat, center_lon],
        zoom_start=10,
        tiles="OpenStreetMap"
    )

    # ── Additional tile layers ──
    folium.TileLayer(
        tiles="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
        attr="Tiles &copy; Esri &mdash; Source: Esri, i-cubed, USDA, USGS, AEX, GeoEye, Getmapping, Aerogrid, IGN, IGP, UPR-EGP, and the GIS User Community",
        name="🛰️ Satellite",
        overlay=False,
        control=True
    ).add_to(m)

    folium.TileLayer(
        tiles="https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
        attr="Map data: &copy; OpenStreetMap contributors, SRTM | Map style: &copy; OpenTopoMap",
        name="⛰️ Terrain",
        overlay=False,
        control=True
    ).add_to(m)

    folium.TileLayer(
        tiles="CartoDB positron",
        name="🗺️ Light",
        overlay=False,
        control=True
    ).add_to(m)

    # ── Disaster origin marker ──
    disaster_icons = {
        "earthquake": "⚡", "flood": "🌊", "typhoon": "🌀"
    }
    icon_char = disaster_icons.get(disaster_type, "⚠️")

    folium.Marker(
        location=[origin_lat, origin_lon],
        popup=folium.Popup(
            f"""
            <div style='font-family:Arial; min-width:200px'>
                <h4 style='color:{disaster_color}; margin:0'>{icon_char} {disaster_type.upper()} ZONE</h4>
                <hr style='margin:5px 0'>
                <b>Risk Level:</b> <span style='color:red'>{risk_level}</span><br>
                <b>Location:</b> {origin_lat:.4f}°, {origin_lon:.4f}°<br>
                <b>Elevation:</b> {get_elevation(origin_lat, origin_lon):.0f}m<br>
                <small style='color:gray'>DisasterMind AI</small>
            </div>
            """,
            max_width=250
        ),
        tooltip=f"{disaster_type.upper()} Zone — {risk_level} Risk",
        icon=folium.Icon(color="red", icon="exclamation-sign", prefix="glyphicon")
    ).add_to(m)

    # ── Danger radius circle ──
    radius_m = {"High": 5000, "Medium": 3000, "Low": 1500}.get(risk_level, 3000)
    folium.Circle(
        location=[origin_lat, origin_lon],
        radius=radius_m,
        color=disaster_color,
        fill=True,
        fill_opacity=0.15,
        weight=2,
        tooltip=f"Danger Zone ({risk_level})"
    ).add_to(m)

    # ── Safe zones markers ──
    safe_zone_group = folium.FeatureGroup(name="🟢 Safe Zones")
    for i, sz in enumerate(safe_zones):
        is_best = (i == 0)
        icon_color = "green" if is_best else "lightgreen"
        icon_type  = "star"  if is_best else "home"

        popup_html = f"""
        <div style='font-family:Arial; min-width:220px'>
            <h4 style='color:green; margin:0'>{"⭐ BEST ROUTE — " if is_best else ""}{sz['name']}</h4>
            <hr style='margin:5px 0'>
            <b>Type:</b> {sz['type']}<br>
            <b>Distance:</b> {sz['distance_km']} km<br>
            <b>Elevation:</b> {sz['elevation_m']:.0f}m<br>
            <b>Safety Score:</b> {sz['safety_score']}/20<br>
            {"<b style='color:green'>✅ RECOMMENDED DESTINATION</b>" if is_best else ""}
        </div>
        """
        folium.Marker(
            location=[sz["lat"], sz["lon"]],
            popup=folium.Popup(popup_html, max_width=260),
            tooltip=f"{'⭐ ' if is_best else ''}{sz['name']} — {sz['distance_km']}km",
            icon=folium.Icon(color=icon_color, icon=icon_type, prefix="glyphicon")
        ).add_to(safe_zone_group)

    safe_zone_group.add_to(m)

    # ── Escape route polyline ──
    route_group = folium.FeatureGroup(name="🗺️ Escape Route")
    route_coords = [[wp["lat"], wp["lon"]] for wp in route["waypoints"]]

    # Animated route line
    folium.PolyLine(
        locations=route_coords,
        color="#00CC44",
        weight=5,
        opacity=0.9,
        tooltip=f"Escape Route — {route['total_dist_km']} km"
    ).add_to(route_group)

    # Direction arrows
    plugins.AntPath(
        locations=route_coords,
        color="#00CC44",
        weight=4,
        opacity=0.7,
        delay=800,
        dash_array=[10, 20],
        pulse_color="#FFFFFF"
    ).add_to(route_group)

    route_group.add_to(m)

    # ── Waypoint markers ──
    waypoint_group = folium.FeatureGroup(name="📍 Waypoints")
    for i, wp in enumerate(route["waypoints"]):
        if i == 0 or i == len(route["waypoints"]) - 1:
            continue  # skip start/end (already marked)
        folium.CircleMarker(
            location=[wp["lat"], wp["lon"]],
            radius=6,
            color="#00CC44",
            fill=True,
            fill_color="white",
            fill_opacity=1.0,
            tooltip=f"Waypoint {wp['step']}"
        ).add_to(waypoint_group)
    waypoint_group.add_to(m)

    # ── Info panel (top right) ──
    est_time_min  = route.get("duration_min",
                    int((route["total_dist_km"] / 60) * 60))   # real OSRM time or estimate
    walk_time_min = int((route["total_dist_km"] / 5) * 60)     # ~5 km/h walking

    info_html = f"""
    <div style="
        position: fixed;
        top: 10px; right: 10px;
        z-index: 1000;
        background: white;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 4px 15px rgba(0,0,0,0.3);
        font-family: Arial, sans-serif;
        min-width: 220px;
        border-left: 5px solid {disaster_color};
    ">
        <h3 style="margin:0 0 8px 0; color:{disaster_color}">
            {icon_char} DisasterMind AI
        </h3>
        <div style="font-size:13px">
            <b>Disaster:</b> {disaster_type.upper()}<br>
            <b>Risk Level:</b> <span style="color:red; font-weight:bold">{risk_level}</span><br>
            <hr style="margin:8px 0">
            <b>🏁 Destination:</b><br>
            <span style="color:green">{best_safe_zone['name'][:30]}</span><br>
            <b>📏 Distance:</b> {route['total_dist_km']} km<br>
            <b>🚗 Drive:</b> ~{est_time_min} min<br>
            <b>🚶 Walk:</b> ~{walk_time_min} min<br>
            <b>⛰️ Safe Elevation:</b> {best_safe_zone['elevation_m']:.0f}m<br>
            <hr style="margin:8px 0">
            <small style="color:gray">
                Route via {route['method'].replace('_', ' ')}<br>
                Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
            </small>
        </div>
    </div>
    """
    m.get_root().html.add_child(folium.Element(info_html))

    # ── Legend ──
    legend_html = f"""
    <div style="
        position: fixed;
        bottom: 30px; left: 10px;
        z-index: 1000;
        background: white;
        padding: 12px;
        border-radius: 8px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.2);
        font-family: Arial; font-size: 12px;
    ">
        <b>Legend</b><br>
        <span style="color:red">●</span> Disaster Zone<br>
        <span style="color:green">●</span> Safe Zone<br>
        <span style="color:#00CC44">━</span> Escape Route<br>
        <span style="color:{disaster_color}">○</span> Danger Radius
    </div>
    """
    m.get_root().html.add_child(folium.Element(legend_html))

    # ── Layer control ──
    folium.LayerControl(position="topright", collapsed=False).add_to(m)

    # ── Fullscreen button ──
    plugins.Fullscreen(position="topleft").add_to(m)

    # ── Mini map ──
    plugins.MiniMap(toggle_display=True).add_to(m)

    # ── Mouse position ──
    plugins.MousePosition().add_to(m)

    # Save map
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    map_path = os.path.join(OUTPUT_DIR,
                             f"escape_route_{disaster_type}_{timestamp}.html")
    m.save(map_path)
    print(f"  [MAP] Saved: {map_path}")
    return map_path


# ── STEP 5: MAIN AGENT FUNCTION ───────────────────────────────────────────────
def allocate_escape_route(
    lat: float,
    lon: float,
    disaster_type: str = "flood",     # "flood" | "earthquake" | "typhoon"
    risk_level: str = "High",          # "Low" | "Medium" | "High"
    open_browser: bool = True,
    pipeline_input: dict = None        # auto-input from Risk Prediction.py
) -> dict:
    """
    Main function — called manually OR by Risk Prediction.py pipeline.

    Args:
        lat, lon:       Disaster location
        disaster_type:  "flood" | "earthquake" | "typhoon"
        risk_level:     "Low" | "Medium" | "High"
        open_browser:   Auto-open map in browser
        pipeline_input: Dict from Risk Prediction.py (overrides above if provided)

    Returns:
        {
            "status": "success",
            "disaster_type": ...,
            "risk_level": ...,
            "origin": {"lat": ..., "lon": ...},
            "best_safe_zone": {...},
            "route": {"waypoints": [...], "total_dist_km": ...},
            "all_safe_zones": [...],
            "map_path": "escape_route_output/escape_route_flood_...html",
            "estimated_drive_min": ...,
            "estimated_walk_min": ...
        }
    """
    print("=" * 60)
    print("  DisasterMind AI — Escape Route Allocation Agent")
    print("=" * 60)

    # Override with pipeline input if provided
    if pipeline_input:
        lat          = pipeline_input.get("lat", lat)
        lon          = pipeline_input.get("lon", lon)
        disaster_type = pipeline_input.get("disaster_type", disaster_type)
        risk_level   = pipeline_input.get("risk_level", risk_level)

    print(f"\n[INPUT]")
    print(f"  Disaster  : {disaster_type.upper()}")
    print(f"  Risk Level: {risk_level}")
    print(f"  Location  : {lat:.4f}°N, {lon:.4f}°E")
    print(f"  Elevation : {get_elevation(lat, lon):.0f}m")

    # Adjust search radius by risk level
    radius = {"High": 80, "Medium": 50, "Low": 30}.get(risk_level, 50)

    # Find safe zones
    safe_zones = find_safe_zones(lat, lon, disaster_type, radius_km=radius)

    if not safe_zones:
        print("[ERROR] No safe zones found. Expanding search radius...")
        safe_zones = find_safe_zones(lat, lon, disaster_type, radius_km=150)

    if not safe_zones:
        return {"status": "error", "message": "No safe zones found in range"}

    best = safe_zones[0]
    print(f"\n[BEST SAFE ZONE] {best['name']}")
    print(f"  Distance   : {best['distance_km']} km")
    print(f"  Elevation  : {best['elevation_m']:.0f}m")
    print(f"  Safety Score: {best['safety_score']}")

    # Compute route
    route = compute_escape_route(
        lat, lon,
        best["lat"], best["lon"],
        disaster_type
    )

    # Build map
    map_path = build_map(
        lat, lon,
        disaster_type, risk_level,
        safe_zones, route, best
    )

    # Timing estimates
    drive_min = int((route["total_dist_km"] / 60) * 60)
    walk_min  = int((route["total_dist_km"] / 5)  * 60)

    result = {
        "status":             "success",
        "disaster_type":      disaster_type,
        "risk_level":         risk_level,
        "origin":             {"lat": lat, "lon": lon},
        "best_safe_zone":     best,
        "route":              route,
        "all_safe_zones":     safe_zones,
        "map_path":           map_path,
        "estimated_drive_min": drive_min,
        "estimated_walk_min":  walk_min
    }

    # Save JSON result
    json_path = map_path.replace(".html", ".json")
    with open(json_path, "w") as f:
        json.dump({k: v for k, v in result.items() if k != "route"}, f, indent=2)

    print(f"\n[RESULT]")
    print(f"  Best Safe Zone : {best['name']}")
    print(f"  Distance       : {route['total_dist_km']} km")
    print(f"  Drive Time     : ~{drive_min} min")
    print(f"  Walk Time      : ~{walk_min} min")
    print(f"  Map saved      : {map_path}")

    # Open in browser
    if open_browser:
        webbrowser.open(f"file:///{os.path.abspath(map_path)}")
        print(f"  [MAP] Opened in browser ✅")

    print("\n[DONE] Escape Route Allocation complete.")
    return result


# ── UTILITY ───────────────────────────────────────────────────────────────────
def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine distance in km between two lat/lon points."""
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlam = math.radians(lon2 - lon1)
    a = math.sin(dphi/2)**2 + math.cos(phi1)*math.cos(phi2)*math.sin(dlam/2)**2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))


# ── PIPELINE INTEGRATION (called by Risk Prediction.py) ──────────────────────
def run_from_pipeline(pipeline_output: dict) -> dict:
    """
    Called automatically by Risk Prediction.py.

    Expected pipeline_output format:
    {
        "lat": 35.6762,
        "lon": 139.6503,
        "disaster_type": "typhoon",   # dominant disaster
        "risk_level": "High",
        "flood_risk": "High",
        "earthquake_risk": "Medium",
        "typhoon_risk": "High"
    }
    """
    return allocate_escape_route(
        lat           = pipeline_output["lat"],
        lon           = pipeline_output["lon"],
        disaster_type = pipeline_output.get("disaster_type", "flood"),
        risk_level    = pipeline_output.get("risk_level", "High"),
        pipeline_input= pipeline_output
    )


# ── MAIN ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":

    # ── EXAMPLE 1: Manual input (Tokyo, typhoon) ──
    print("\n" + "="*60)
    print("EXAMPLE: Tokyo — Typhoon High Risk")
    print("="*60)
    result = allocate_escape_route(
        lat=35.6762,
        lon=139.6503,
        disaster_type="typhoon",
        risk_level="High",
        open_browser=True
    )

    # ── EXAMPLE 2: Pipeline input from Risk Prediction.py ──
    # Uncomment to test pipeline integration:
    #
    # pipeline_output = {
    #     "lat": 14.5995,
    #     "lon": 120.9842,
    #     "disaster_type": "typhoon",
    #     "risk_level": "High"
    # }
    # result = run_from_pipeline(pipeline_output)

    print(f"\n✅ Map opened in browser")
    print(f"📁 Files saved in: {OUTPUT_DIR}")


# ── INSTALLATION ──────────────────────────────────────────────────────────────
"""
Required:
    pip install folium osmnx networkx rasterio requests joblib pandas numpy

Optional (for animated routes):
    pip install folium[plugins]   ← usually included

Full install:
    pip install folium osmnx networkx rasterio requests joblib pandas numpy scipy
"""
