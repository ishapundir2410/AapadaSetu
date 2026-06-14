# REPLACE WITH REAL EARTHQUAKE AGENT HERE
def dummy_earthquake_agent(location: str, details: dict):
    return {
        "magnitude": details.get("magnitude", 6.5),
        "epicenter": location,
        "affected_radius_km": 150
    }

# REPLACE WITH REAL FLOOD AGENT HERE
def dummy_flood_agent(location: str, details: dict):
    return {
        "water_level_meters": details.get("water_level", 4.0),
        "inundation_area": location,
        "flow_rate": "high"
    }

# REPLACE WITH REAL TYPHOON AGENT HERE
def dummy_typhoon_agent(location: str, details: dict):
    return {
        "wind_speed_kmh": details.get("wind_speed", 180),
        "landfall_zone": location,
        "category": 3
    }