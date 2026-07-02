import base64
import requests
from django.conf import settings
from django.utils import timezone
from decimal import Decimal

class MpesaClient:
    def __init__(self):
        self.consumer_key = settings.MPESA_CONSUMER_KEY
        self.consumer_secret = settings.MPESA_CONSUMER_SECRET
        self.env = settings.MPESA_ENV
        self.base_url = (
            "https://sandbox.safaricom.co.ke" 
            if self.env == "sandbox" 
            else "https://api.safaricom.co.ke"
        )

    def get_access_token(self) -> str:
        """Fetches dynamic bearer validation token from Daraja Server Gateway."""
        if self.consumer_key == "placeholder_key":
            return "mocked_bearer_token"
            
        url = f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials"
        response = requests.get(
            url, 
            auth=(self.consumer_key, self.consumer_secret), 
            timeout=15
        )
        response.raise_for_status()
        return response.json()['access_token']

    def initiate_stk_push(self, phone: str, amount: Decimal, reference: str) -> dict:
        """Triggers direct on-phone payment prompt using Lipa Na M-Pesa Online API."""
        # Standardize Kenyan local dial prefixes
        formatted_phone = phone.replace("+", "").replace(" ", "")
        if formatted_phone.startswith("0"):
            formatted_phone = "254" + formatted_phone[1:]

        if self.consumer_key == "placeholder_key":
            # Simulate immediate sandbox trigger output
            import uuid
            mock_id = f"ws_CO_{uuid.uuid4().hex[:16]}"
            return {
                "ResponseCode": "0",
                "ResponseDescription": "Success. Request accepted for processing",
                "MerchantRequestID": "MOCK-MERCH-ID",
                "CheckoutRequestID": mock_id
            }

        access_token = self.get_access_token()
        timestamp = timezone.now().strftime("%Y%m%d%H%m%S")
        password = base64.b64encode(
            f"{settings.MPESA_SHORTCODE}{settings.MPESA_PASSKEY}{timestamp}".encode()
        ).decode()

        headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
        payload = {
            "BusinessShortCode": settings.MPESA_SHORTCODE,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": int(amount),
            "PartyA": formatted_phone,
            "PartyB": settings.MPESA_SHORTCODE,
            "PhoneNumber": formatted_phone,
            "CallBackURL": settings.MPESA_CALLBACK_URL,
            "AccountReference": reference,
            "TransactionDesc": "MicroFund Repayment"
        }

        url = f"{self.base_url}/mpesa/stkpush/v1/processrequest"
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        response.raise_for_status()
        return response.json()

    def disburse_b2c(self, phone: str, amount: Decimal, reference: str) -> dict:
        """Disburses loan payouts directly into borrower M-Pesa wallets."""
        formatted_phone = phone.replace("+", "").replace(" ", "")
        if formatted_phone.startswith("0"):
            formatted_phone = "254" + formatted_phone[1:]

        if self.consumer_key == "placeholder_key":
            return {
                "ConversationID": "MOCK-CONV-ID",
                "OriginatorConversationID": "MOCK-ORIG-CONV-ID",
                "ResponseCode": "0",
                "ResponseDescription": "Accept the service request successfully."
            }

        access_token = self.get_access_token()
        headers = {"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"}
        payload = {
            "OriginatorConversationID": f"B2C-{reference}",
            "InitiatorName": "microfundapi",
            "SecurityCredential": "B2C-PASS-SHA-KEY", # Set via portal security specs
            "CommandID": "SalaryPayment", # Standard disbursement code
            "Amount": int(amount),
            "PartyA": settings.MPESA_B2C_SHORTCODE,
            "PartyB": formatted_phone,
            "Remarks": "MicroFund Outbound Loan Payout",
            "QueueTimeOutURL": settings.MPESA_CALLBACK_URL,
            "ResultURL": settings.MPESA_CALLBACK_URL,
            "Occasion": "Disbursement"
        }

        url = f"{self.base_url}/mpesa/b2c/v1/paymentrequest"
        response = requests.post(url, json=payload, headers=headers, timeout=15)
        response.raise_for_status()
        return response.json()