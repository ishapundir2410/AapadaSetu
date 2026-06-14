# Disaster AI Command Center

Backend for Disaster Management Hackathon

## Setup Instructions

1. Create virtual environment: `python -m venv venv`
2. Activate: `venv\Scripts\activate` (Windows) or `source venv/bin/activate` (Mac)
3. Install: `pip install -r requirements.txt`
4. Setup Firebase and Twilio credentials in `.env`
5. Run: `uvicorn app.main:app --reload`

## APIs

- `/api/auth` - Authentication endpoints
- `/api/disasters` - Disaster analysis endpoints
- `/api/dashboard` - Dashboard data
- `/api/alerts` - SMS alerts