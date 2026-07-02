import os
import random
from django.utils import timezone
import africastalking

# Configure SMS credentials
username = os.environ.get("AT_USERNAME", "sandbox")
api_key = os.environ.get("AT_API_KEY")

if api_key:
    africastalking.initialize(username, api_key)
    sms_service = africastalking.SMS
else:
    sms_service = None

def send_otp_sms(phone: str, user) -> dict:
    # Generate 6-digit verification pin
    otp = f"{random.randint(100000, 999999)}"
    user.otp_code = otp
    user.otp_created_at = timezone.now()
    user.save()

    message_body = f"Your MicroFund verification code is {otp}. Valid for 10 minutes."
    
    if sms_service and api_key and username != "sandbox":
        try:
            sender_id = os.environ.get("AT_SENDER_ID", "MicroFund")
            response = sms_service.send(message_body, [phone], sender_id)
            return {"status": "dispatched", "provider_response": response}
        except Exception as error:
            print(f"[SMS DISPATCH FAILURE]: {error}")
            
    # Local Sandbox/Mock Fallback Outflow
    print(f"\n⚡ --- [MOCK SMS TELEMETRY] ---")
    print(f"Target Destination: {phone}")
    print(f"Dispatched Payload: '{message_body}'")
    print(f"⚡ ----------------------------\n")
    return {"status": "mocked", "otp": otp}