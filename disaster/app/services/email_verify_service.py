import os
import requests
from dotenv import load_dotenv

load_dotenv()

FIREBASE_WEB_API_KEY = os.getenv("FIREBASE_WEB_API_KEY")

def send_verification_email(id_token: str):
    """
    Triggers Firebase's built-in verification email using the REST API.
    """
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key={FIREBASE_WEB_API_KEY}"
    payload = {
        "requestType": "VERIFY_EMAIL",
        "idToken": id_token
    }
    response = requests.post(url, json=payload)
    if response.status_code != 200:
        raise Exception(f"Failed to send verification email: {response.json()}")
    return response.json()

def login_with_email_password(email: str, password: str) -> dict:
    """
    Logs user in via REST API to receive auth token and verification status.
    """
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_WEB_API_KEY}"
    payload = {
        "email": email,
        "password": password,
        "returnSecureToken": True
    }
    response = requests.post(url, json=payload)
    if response.status_code != 200:
        raise Exception("Invalid email or password.")
    
    auth_data = response.json()
    id_token = auth_data["idToken"]
    
    # Check email validation status
    user_info_url = f"https://identitytoolkit.googleapis.com/v1/accounts:lookup?key={FIREBASE_WEB_API_KEY}"
    user_info_response = requests.post(user_info_url, json={"idToken": id_token})
    user_data = user_info_response.json()["users"][0]
    
    is_verified = user_data.get("emailVerified", False)
    
    return {
        "id_token": id_token,
        "local_id": auth_data["localId"],
        "email_verified": is_verified
    }