import random

# REPLACE WITH REAL RISK AGENT HERE
def dummy_risk_agent(prediction_data: dict):
    return {"risk_level": "HIGH", "confidence_score": round(random.uniform(0.7, 0.99), 2)}

# REPLACE WITH REAL IMPACT AGENT HERE
def dummy_impact_agent(risk_data: dict):
    return {
        "estimated_people_affected": random.randint(10000, 100000),
        "infrastructure_damage_level": "SEVERE" if risk_data.get("risk_level") == "HIGH" else "MODERATE"
    }

# REPLACE WITH REAL RESOURCE AGENT HERE
def dummy_resource_agent(impact_data: dict):
    affected = impact_data.get("estimated_people_affected", 0)
    return {
        "medical_kits": int(affected * 0.1),
        "water_liters": affected * 3,
        "food_packets": affected * 2
    }

# REPLACE WITH REAL ESCAPE ROUTE AGENT HERE
def dummy_escape_route_agent(location: str):
    return {
        "primary_route": f"Highway leaving {location} via North Exit",
        "status": "Open",
        "blocked_routes": ["Main Bridge", "Downtown Avenues"]
    }