import os
import json
from twilio.rest import Client
from dotenv import load_dotenv

load_dotenv()

def send_sms_alert(message_body: str):
    account_sid = os.getenv("TWILIO_ACCOUNT_SID")
    auth_token = os.getenv("TWILIO_AUTH_TOKEN")
    from_number = os.getenv("TWILIO_FROM_NUMBER")
    
    if not account_sid or not auth_token:
        print("Warning: Twilio credentials not configured. Skipping SMS.")
        return
        
    client = Client(account_sid, auth_token)
    
    # Load contacts
    try:
        with open("demo_contacts.json", "r") as f:
            data = json.load(f)
            contacts = data.get("contacts", [])
    except Exception as e:
        print("Error reading contacts: ", e)
        return
        
    success_count = 0
    for contact in contacts:
        phone = contact.get("phone")
        if phone:
            try:
                message = client.messages.create(
                    body=message_body,
                    from_=from_number,
                    to=phone
                )
                success_count += 1
            except Exception as e:
               print("=================================")
               print("TWILIO ERROR")
               print(f"Phone: {phone}")
               print(f"Error: {str(e)}")
               print("=================================")
                
    return success_count