from app.firebase.firestore_db import get_document


def generate_report(disaster_id: str):

    report = {
        "disaster": get_document(
            "disasters",
            disaster_id
        ),

        "risk": get_document(
            "risk_predictions",
            disaster_id
        ),

        "impact": get_document(
            "impact_predictions",
            disaster_id
        ),

        "resources": get_document(
            "resource_estimations",
            disaster_id
        ),

        "escape_routes": get_document(
            "escape_routes",
            disaster_id
        )
    }

    return report