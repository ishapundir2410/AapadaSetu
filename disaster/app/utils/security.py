from fastapi import Header, HTTPException, Security
from firebase_admin import auth
from app.firebase.firestore_db import get_document

def verify_token(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing or invalid token")
    
    token = authorization.split(" ")[1]
    try:
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        raise HTTPException(status_code=401, detail="Invalid token")

def get_current_user(token: dict = Security(verify_token)):
    uid = token.get("uid")
    user_doc = get_document("users", uid)
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found in database")
    return user_doc

def require_admin(user: dict = Security(get_current_user)):
    if user.get("role") != "Admin":
        raise HTTPException(status_code=403, detail="Admin permissions required")
    return user