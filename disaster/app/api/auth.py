from fastapi import APIRouter, HTTPException
from app.schemas.auth_schemas import UserSignup, UserLogin
from app.firebase.firestore_db import save_document
import requests
import os
from dotenv import load_dotenv

load_dotenv()
router = APIRouter()

FIREBASE_WEB_API_KEY = os.getenv("FIREBASE_WEB_API_KEY")

@router.post("/signup")
def signup(user: UserSignup):
    try:
        # 1. Firebase REST API se signup
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={FIREBASE_WEB_API_KEY}"
        payload = {
            "email": user.email,
            "password": user.password,
            "returnSecureToken": True
        }
        response = requests.post(url, json=payload)
        
        if response.status_code != 200:
            error_msg = response.json().get("error", {}).get("message", "Signup failed")
            raise HTTPException(status_code=400, detail=error_msg)
        
        auth_data = response.json()
        uid = auth_data.get("localId")
        id_token = auth_data.get("idToken")
        
        # 2. Firestore mein user save karo
        save_document("users", {"uid": uid, "email": user.email, "role": user.role}, uid)
        
        # 3. Verification email bhejo
        email_url = f"https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key={FIREBASE_WEB_API_KEY}"
        email_payload = {
            "requestType": "VERIFY_EMAIL",
            "idToken": id_token
        }
        email_response = requests.post(email_url, json=email_payload)
        
        if email_response.status_code != 200:
            print(f"Email send failed: {email_response.json()}")
        
        return {"message": "User created successfully. Please check your email for verification."}
        
    except Exception as e:
        print(f"Exception: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/login")
def login(user: UserLogin):
    try:
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_WEB_API_KEY}"
        payload = {
            "email": user.email,
            "password": user.password,
            "returnSecureToken": True
        }
        response = requests.post(url, json=payload)
        
        if response.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid email or password")
        
        auth_data = response.json()
        
        # Email verification status check karo
        user_info_url = f"https://identitytoolkit.googleapis.com/v1/accounts:lookup?key={FIREBASE_WEB_API_KEY}"
        user_info_response = requests.post(user_info_url, json={"idToken": auth_data["idToken"]})
        user_data = user_info_response.json()["users"][0]
        is_verified = user_data.get("emailVerified", False)
        
        # TEMPORARY: Abhi ke liye verification skip (baad mein hata dena)
        # if not is_verified:
        #     raise HTTPException(status_code=403, detail="Please verify your email before logging in.")
        
        return {
            "token": auth_data.get("idToken"),
            "uid": auth_data.get("localId"),
            "email_verified": is_verified,
            "message": "Login successful"
        }
        
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))