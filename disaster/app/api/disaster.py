from app.agents.agent_orchestrator import run_pipeline
from fastapi import APIRouter, Depends
from app.schemas.disaster_schemas import DisasterInput
from app.utils.security import require_admin
from app.firebase.firestore_db import save_document
import uuid

# Import agents
from app.agents.prediction_agents import dummy_earthquake_agent, dummy_flood_agent, dummy_typhoon_agent


router = APIRouter()


def process_disaster_pipeline(
    disaster_id: str,
    location: str,
    prediction_data: dict,
    prediction_collection: str
):

    # Store initial prediction
    save_document(
        prediction_collection,
        prediction_data,
        disaster_id
    )

    # Run complete pipeline through orchestrator
    pipeline_results = run_pipeline(
        location,
        prediction_data
    )

    risk_output = pipeline_results["risk"]
    impact_output = pipeline_results["impact"]
    resource_output = pipeline_results["resources"]
    escape_output = pipeline_results["escape_routes"]

    save_document(
        "risk_predictions",
        {**risk_output, "disaster_id": disaster_id},
        disaster_id
    )

    save_document(
        "impact_predictions",
        {**impact_output, "disaster_id": disaster_id},
        disaster_id
    )

    save_document(
        "resource_estimations",
        {**resource_output, "disaster_id": disaster_id},
        disaster_id
    )

    save_document(
        "escape_routes",
        {**escape_output, "disaster_id": disaster_id},
        disaster_id
    )

    return {
        "message": "Pipeline completed and stored successfully.",
        "disaster_id": disaster_id
    }
@router.post("/analyze-earthquake")
def analyze_earthquake(payload: DisasterInput, current_admin: dict = Depends(require_admin)):
    disaster_id = f"d-eq-{uuid.uuid4().hex[:6]}"
    save_document("disasters", {"id": disaster_id, "type": "earthquake", "location": payload.location, "status": "active"}, disaster_id)
    
    prediction = dummy_earthquake_agent(payload.location, payload.details)
    return process_disaster_pipeline(disaster_id, payload.location, prediction, "earthquake_predictions")

@router.post("/analyze-flood")
def analyze_flood(payload: DisasterInput, current_admin: dict = Depends(require_admin)):
    disaster_id = f"d-fl-{uuid.uuid4().hex[:6]}"
    save_document("disasters", {"id": disaster_id, "type": "flood", "location": payload.location, "status": "active"}, disaster_id)
    
    prediction = dummy_flood_agent(payload.location, payload.details)
    return process_disaster_pipeline(disaster_id, payload.location, prediction, "flood_predictions")

@router.post("/analyze-typhoon")
def analyze_typhoon(payload: DisasterInput, current_admin: dict = Depends(require_admin)):
    disaster_id = f"d-ty-{uuid.uuid4().hex[:6]}"
    save_document("disasters", {"id": disaster_id, "type": "typhoon", "location": payload.location, "status": "active"}, disaster_id)
    
    prediction = dummy_typhoon_agent(payload.location, payload.details)
    return process_disaster_pipeline(disaster_id, payload.location, prediction, "typhoon_predictions")