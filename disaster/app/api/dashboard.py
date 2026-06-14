from app.services.report_service import generate_report
from app.firebase.firestore_db import save_document
from fastapi import APIRouter, Depends
from app.utils.security import get_current_user
from app.firebase.firestore_db import get_all_documents, get_document

router = APIRouter()

@router.get("/")
def get_dashboard_summary(current_user: dict = Depends(get_current_user)):
    disasters = get_all_documents("disasters")
    active_count = len(disasters)
    return {
        "status": "Active",
        "total_tracked_disasters": active_count,
        "recent_disasters": disasters[-5:] if active_count > 0 else []
    }

@router.get("/disasters")
def list_disasters(current_user: dict = Depends(get_current_user)):
    return get_all_documents("disasters")

@router.get("/reports/{disaster_id}")
def get_disaster_report(disaster_id: str, current_user: dict = Depends(get_current_user)):
    return {
        "disaster": get_document("disasters", disaster_id),
        "risk": get_document("risk_predictions", disaster_id),
        "impact": get_document("impact_predictions", disaster_id),
        "resources": get_document("resource_estimations", disaster_id),
        "escape_routes": get_document("escape_routes", disaster_id)
    }
@router.post("/generate-report/{disaster_id}")
def create_report(
    disaster_id: str,
    current_user: dict = Depends(get_current_user)
):

    report = generate_report(
        disaster_id
    )

    save_document(
        "reports",
        report,
        disaster_id
    )

    return {
        "message": "Report generated successfully",
        "report": report
    } 
@router.get("/reports")
def list_reports(
    current_user: dict = Depends(get_current_user)
):

    return get_all_documents(
        "reports"
    )