from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import auth, disaster, dashboard, alerts, escape_route
from app.firebase.config import initialize_firebase

# Initialize Firebase on startup
initialize_firebase()

app = FastAPI(
    title="Disaster AI Command Center",
    description="Backend for Disaster Management Hackathon",
    version="1.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(disaster.router, prefix="/api/disasters", tags=["Disaster Analysis"])
app.include_router(dashboard.router, prefix="/api/dashboard", tags=["Dashboard"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts"])
app.include_router(escape_route.router, prefix="/api/predict", tags=["ML Predictions"])

@app.get("/")
def health_check():
    return {"status": "ok", "message": "Disaster AI Command Center is active."}
