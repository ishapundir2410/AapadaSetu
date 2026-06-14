from app.firebase.config import get_db
import uuid
from datetime import datetime

def save_document(collection: str, data: dict, doc_id: str = None) -> str:
    db = get_db()
    if not doc_id:
        doc_id = str(uuid.uuid4())
    data['created_at'] = datetime.utcnow().isoformat()
    db.collection(collection).document(doc_id).set(data)
    return doc_id

def get_document(collection: str, doc_id: str) -> dict:
    db = get_db()
    doc = db.collection(collection).document(doc_id).get()
    return doc.to_dict() if doc.exists else None

def get_all_documents(collection: str) -> list:
    db = get_db()
    docs = db.collection(collection).stream()
    return [{**doc.to_dict(), "id": doc.id} for doc in docs]