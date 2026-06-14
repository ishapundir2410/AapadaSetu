from fastapi import APIRouter, Depends, Body
from app.utils.security import require_admin
from app.services.twilio_service import send_sms_alert
from app.firebase.firestore_db import save_document, get_all_documents

router = APIRouter()

@router.get("/")
def view_alerts(current_user: dict = Depends(require_admin)):
    return get_all_documents("alerts")

@router.post("/send-alert")
def send_alert(
    current_admin: dict = Depends(require_admin),
    message: str = Body(default="🚨 EMERGENCY ALERT: Disaster alert from Command Center! Please take necessary precautions.")
):
    cnt = send_sms_alert(message)
    
    alert_record = {
        "message": message,
        "sent_by": current_admin.get("email"),
        "sms_dispatched_count": cnt if cnt is not None else 0
    }
    save_document("alerts", alert_record)
    
    return {"message": "Alert processed", "details": alert_record}