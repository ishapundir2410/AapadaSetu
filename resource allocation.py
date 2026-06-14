"""
Resource Estimation Agent — Project Japan
────────────────────────────────────────────────────────────────────
Takes disaster impact numbers (from the Impact Prediction Agent, or
manually supplied) and estimates the resources needed to respond:

  1. Medical personnel & supplies
  2. Emergency shelters & beds
  3. Food & water (daily rations)
  4. Search & Rescue (SAR) teams
  5. Relief funds / budget

Formulas are based on widely-used international relief guidelines:
  - Sphere Standards (water, shelter space, food)
  - WHO emergency staffing ratios (doctors/nurses per affected population)
  - UN OCHA per-capita relief cost benchmarks
  - INSARAG-style USAR team sizing

These are reasonable planning defaults — replace constants in
RELIEF_STANDARDS below if your project's PDF (Disaster_Response_Datasets)
specifies different ratios.
────────────────────────────────────────────────────────────────────
"""

import math
import warnings
warnings.filterwarnings("ignore")


# ══════════════════════════════════════════════════════════════════
# 1.  RELIEF STANDARDS  (tweak these constants if needed)
# ══════════════════════════════════════════════════════════════════
RELIEF_STANDARDS = {
    # ── Medical (per affected population) ──────────────────────────
    "doctors_per_capita"        : 1 / 1000,   # WHO: 1 doctor per 1000 affected
    "nurses_per_capita"         : 1 / 300,    # 1 nurse per 300 affected
    "ambulances_per_casualty"   : 1 / 20,     # 1 ambulance per 20 casualties
    "first_aid_kits_per_capita" : 1 / 10,     # 1 kit per 10 people
    "trauma_kits_per_casualty"  : 1.0,        # 1 trauma kit per casualty

    # ── Shelter (Sphere standards) ──────────────────────────────────
    "displacement_fraction_at_max_damage": 0.30,  # 30% of affected need shelter at damage=5
    "shelter_m2_per_person"     : 3.5,        # Sphere minimum covered space
    "people_per_family_tent"    : 5,
    "tents_per_site"            : 50,         # tents grouped into managed camps

    # ── Food & water (Sphere standards) ──────────────────────────────
    "water_liters_per_person_day": 15,
    "food_rations_per_person_day": 1,         # 1 ration ≈ 2,100 kcal
    "water_truck_capacity_liters": 10_000,    # standard tanker

    # ── Search & Rescue ────────────────────────────────────────────
    "sar_team_size"             : 70,         # INSARAG heavy USAR team
    "casualties_per_sar_team"   : 50,

    # ── Relief budget (UN OCHA-style per-capita planning figures, USD) ──
    "relief_usd_per_capita_30day": 100,       # food+water+shelter+admin
    "medical_usd_per_casualty"   : 5_000,
    "tent_unit_cost_usd"         : 500,
    "food_ration_unit_cost_usd"  : 5,         # per ration per day
    "water_usd_per_1000l"        : 2,
}

# Disaster-specific multipliers (adjust SAR / shelter intensity)
DISASTER_MULTIPLIERS = {
    "earthquake": {"sar": 1.5, "shelter": 1.0, "medical": 1.2},
    "flood":      {"sar": 1.0, "shelter": 1.3, "medical": 1.0},
    "typhoon":    {"sar": 1.2, "shelter": 1.2, "medical": 1.1},
}


# ══════════════════════════════════════════════════════════════════
# 2.  RESOURCE ESTIMATION AGENT
# ══════════════════════════════════════════════════════════════════
class ResourceEstimationAgent:
    """
    Usage A — chained from Impact Prediction Agent:
        impact_result = impact_agent.predict(...)
        resources = resource_agent.predict_from_impact(impact_result)

    Usage B — manual inputs:
        resources = resource_agent.predict(
            disaster_type        = "earthquake",
            affected_population  = 3_200_000,
            casualty_count       = 204,
            building_damage_score= 3.5,
            duration_days        = 30,
        )
    """

    def __init__(self, standards: dict = None, multipliers: dict = None):
        self.std   = standards   or RELIEF_STANDARDS
        self.mult  = multipliers or DISASTER_MULTIPLIERS

    # ── 2.1  main entry point ─────────────────────────────────────
    def predict(
        self,
        disaster_type        : str,
        affected_population  : float,
        casualty_count       : float,
        building_damage_score: float,   # 0-5
        duration_days        : int = 30,
    ) -> dict:

        s = self.std
        m = self.mult.get(disaster_type.lower(), {"sar": 1.0, "shelter": 1.0, "medical": 1.0})

        affected_population = max(affected_population, 0)
        casualty_count       = max(casualty_count, 0)
        damage_frac          = max(0, min(building_damage_score, 5)) / 5.0

        # ── 1. Medical ────────────────────────────────────────────
        doctors    = math.ceil(affected_population * s["doctors_per_capita"] * m["medical"])
        nurses     = math.ceil(affected_population * s["nurses_per_capita"]  * m["medical"])
        ambulances = math.ceil(casualty_count * s["ambulances_per_casualty"])
        first_aid_kits = math.ceil(affected_population * s["first_aid_kits_per_capita"])
        trauma_kits    = math.ceil(casualty_count * s["trauma_kits_per_casualty"])

        medical = {
            "doctors_needed"    : doctors,
            "nurses_needed"     : nurses,
            "ambulances_needed" : ambulances,
            "first_aid_kits"    : first_aid_kits,
            "trauma_kits"       : trauma_kits,
        }

        # ── 2. Shelter ───────────────────────────────────────────────
        displaced_population = affected_population * damage_frac * \
                                s["displacement_fraction_at_max_damage"] * m["shelter"]
        displaced_population = max(displaced_population, 0)

        tents_needed = math.ceil(displaced_population / s["people_per_family_tent"]) \
                       if displaced_population > 0 else 0
        shelter_area_m2 = displaced_population * s["shelter_m2_per_person"]
        shelter_sites   = math.ceil(tents_needed / s["tents_per_site"]) if tents_needed else 0

        shelter = {
            "displaced_population" : round(displaced_population),
            "tents_needed"          : tents_needed,
            "shelter_sites_needed"  : shelter_sites,
            "covered_area_m2"       : round(shelter_area_m2),
        }

        # ── 3. Food & water (per day, + totals for duration) ───────────
        water_l_day  = affected_population * s["water_liters_per_person_day"]
        food_day     = affected_population * s["food_rations_per_person_day"]
        water_trucks = math.ceil(water_l_day / s["water_truck_capacity_liters"]) \
                       if water_l_day > 0 else 0

        food_water = {
            "water_liters_per_day"   : round(water_l_day),
            "food_rations_per_day"   : round(food_day),
            "water_trucks_per_day"   : water_trucks,
            "water_liters_total"     : round(water_l_day * duration_days),
            "food_rations_total"     : round(food_day * duration_days),
            "duration_days"          : duration_days,
        }

        # ── 4. Search & Rescue ───────────────────────────────────────
        sar_teams = math.ceil(
            (casualty_count / s["casualties_per_sar_team"]) * m["sar"]
        ) if casualty_count > 0 else 0
        # ensure at least 1 SAR team if there's meaningful structural damage
        if sar_teams == 0 and damage_frac > 0.2:
            sar_teams = 1
        sar_personnel = sar_teams * s["sar_team_size"]

        search_rescue = {
            "sar_teams_needed"    : sar_teams,
            "sar_personnel_total" : sar_personnel,
        }

        # ── 5. Relief budget (USD) ─────────────────────────────────────
        base_relief   = affected_population * s["relief_usd_per_capita_30day"] \
                         * (duration_days / 30.0)
        medical_cost  = casualty_count * s["medical_usd_per_casualty"]
        shelter_cost  = tents_needed * s["tent_unit_cost_usd"]
        food_cost     = food_day * duration_days * s["food_ration_unit_cost_usd"]
        water_cost    = (water_l_day * duration_days / 1000.0) * s["water_usd_per_1000l"]

        total_budget = base_relief + medical_cost + shelter_cost + food_cost + water_cost

        relief_budget = {
            "base_relief_usd"   : round(base_relief),
            "medical_cost_usd"  : round(medical_cost),
            "shelter_cost_usd"  : round(shelter_cost),
            "food_cost_usd"     : round(food_cost),
            "water_cost_usd"    : round(water_cost),
            "total_budget_usd"  : round(total_budget),
        }

        return {
            "disaster_type"       : disaster_type,
            "affected_population" : round(affected_population),
            "casualty_count"      : round(casualty_count),
            "building_damage_score": round(building_damage_score, 2),
            "medical"             : medical,
            "shelter"             : shelter,
            "food_water"          : food_water,
            "search_rescue"       : search_rescue,
            "relief_budget"       : relief_budget,
        }

    # ── 2.2  convenience: chain directly from Impact Agent output ───
    def predict_from_impact(self, impact_result: dict, duration_days: int = 30) -> dict:
        """
        impact_result: the dict returned by ImpactPredictionAgent.predict(), e.g.
            {
              "disaster_type": "earthquake",
              "population_density": 6400.0,
              "casualty_count": 204,
              "building_damage_score": 3.5,
              "affected_area_km2": 500.5,
              ...
            }
        """
        affected_population = impact_result.get("population_density", 0) * \
                               impact_result.get("affected_area_km2", 0)

        return self.predict(
            disaster_type        = impact_result.get("disaster_type", "earthquake"),
            affected_population  = affected_population,
            casualty_count       = impact_result.get("casualty_count", 0),
            building_damage_score= impact_result.get("building_damage_score", 0),
            duration_days        = duration_days,
        )

    # ── 2.3  pretty report ───────────────────────────────────────────
    @staticmethod
    def report(result: dict):
        sep = "─" * 56
        print(f"\n{'═'*56}")
        print(f"  RESOURCE ESTIMATION REPORT")
        print(f"{'═'*56}")
        print(f"  Disaster type        : {result['disaster_type'].upper()}")
        print(f"  Affected population  : {result['affected_population']:,}")
        print(f"  Casualty count       : {result['casualty_count']:,}")
        print(f"  Building damage score: {result['building_damage_score']} / 5.0")

        print(sep)
        print("  MEDICAL")
        med = result["medical"]
        print(f"    Doctors needed       : {med['doctors_needed']:,}")
        print(f"    Nurses needed        : {med['nurses_needed']:,}")
        print(f"    Ambulances needed    : {med['ambulances_needed']:,}")
        print(f"    First-aid kits       : {med['first_aid_kits']:,}")
        print(f"    Trauma kits          : {med['trauma_kits']:,}")

        print(sep)
        print("  SHELTER")
        sh = result["shelter"]
        print(f"    Displaced population : {sh['displaced_population']:,}")
        print(f"    Tents needed         : {sh['tents_needed']:,}")
        print(f"    Shelter sites needed : {sh['shelter_sites_needed']:,}")
        print(f"    Covered area (m²)    : {sh['covered_area_m2']:,}")

        print(sep)
        print(f"  FOOD & WATER  (over {result['food_water']['duration_days']} days)")
        fw = result["food_water"]
        print(f"    Water (L/day)        : {fw['water_liters_per_day']:,}")
        print(f"    Water trucks/day     : {fw['water_trucks_per_day']:,}")
        print(f"    Food rations/day     : {fw['food_rations_per_day']:,}")
        print(f"    Water total (L)      : {fw['water_liters_total']:,}")
        print(f"    Food rations total   : {fw['food_rations_total']:,}")

        print(sep)
        print("  SEARCH & RESCUE")
        sar = result["search_rescue"]
        print(f"    SAR teams needed     : {sar['sar_teams_needed']:,}")
        print(f"    SAR personnel total  : {sar['sar_personnel_total']:,}")

        print(sep)
        print("  RELIEF BUDGET (USD)")
        rb = result["relief_budget"]
        print(f"    Base relief          : ${rb['base_relief_usd']:,}")
        print(f"    Medical costs        : ${rb['medical_cost_usd']:,}")
        print(f"    Shelter costs        : ${rb['shelter_cost_usd']:,}")
        print(f"    Food costs           : ${rb['food_cost_usd']:,}")
        print(f"    Water costs          : ${rb['water_cost_usd']:,}")
        print(f"    {'TOTAL BUDGET':<20} : ${rb['total_budget_usd']:,}")
        print(f"{'═'*56}\n")


# ══════════════════════════════════════════════════════════════════
# 3.  DEMO / RUNNER
# ══════════════════════════════════════════════════════════════════
def main():
    agent = ResourceEstimationAgent()

    print("=" * 56)
    print("STANDALONE — Tokyo earthquake (manual input)")
    result = agent.predict(
        disaster_type        = "earthquake",
        affected_population  = 6400 * 500.5,   # density × affected area
        casualty_count       = 204,
        building_damage_score= 3.5,
        duration_days        = 30,
    )
    agent.report(result)

    # ── Chained from Impact Prediction Agent ────────────────────────
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("impact_module", "Impact prediction.py")
        impact_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(impact_module)
        ImpactPredictionAgent = impact_module.ImpactPredictionAgent

        print("=" * 56)
        print("CHAINED — Impact Agent → Resource Agent (Okinawa typhoon)")
        impact_agent = ImpactPredictionAgent()
        impact_agent.setup()

        impact_result = impact_agent.predict(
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
        impact_agent.report(impact_result)

        resource_result = agent.predict_from_impact(impact_result, duration_days=30)
        agent.report(resource_result)

    except (ImportError, FileNotFoundError):
        print("\n[i] 'Impact prediction.py' not found in this folder — skipping chained demo.")
        print("    Place this file in the same folder as 'Impact prediction.py'")
        print("    to see the full Impact → Resource pipeline.")


if __name__ == "__main__":
    main()
