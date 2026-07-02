import json
from decimal import Decimal
from django.utils import timezone
from rest_framework import viewsets, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from .models import Payment
from .serializers import PaymentSerializer, STKPushRequestSerializer
from .mpesa_client import MpesaClient
from .services import allocate_repayment_ledger
from apps.loans.models import Loan

class PaymentViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [permissions.IsAuthenticated]
    serializer_class = PaymentSerializer

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user)

class InitiateRepaymentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = STKPushRequestSerializer(data=request.data)
        if serializer.is_valid():
            loan_id = serializer.validated_data['loan_id']
            amount = serializer.validated_data['amount']
            
            loan = get_object_or_404(Loan, id=loan_id, borrower=request.user)
            client = MpesaClient()
            
            try:
                response = client.initiate_stk_push(
                    phone=request.user.phone,
                    amount=amount,
                    reference=f"L-{loan.id.hex[:6].upper()}"
                )
                
                # Create a pending payment ledger record
                Payment.objects.create(
                    loan=loan,
                    user=request.user,
                    amount=amount,
                    direction='inbound',
                    status='pending',
                    phone=request.user.phone,
                    checkout_request_id=response.get('CheckoutRequestID'),
                    merchant_request_id=response.get('MerchantRequestID')
                )
                
                return Response({
                    "status": "success",
                    "message": "Payment initiation prompt dispatched.",
                    "data": response
                })
            except Exception as e:
                return Response({
                    "status": "error",
                    "message": f"Payment gateway communication failure: {str(e)}"
                }, status=status.HTTP_502_BAD_GATEWAY)

        return Response({
            "status": "error",
            "message": "Validation tests failed.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

@method_decorator(csrf_exempt, name='dispatch')
class MpesaCallbackView(APIView):
    """
    Publicly exposed callback webhook receiver for M-Pesa.
    This endpoint processes confirmation payloads for both STK push prompts and B2C transactions.
    """
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        payload = request.data
        stk_callback = payload.get('Body', {}).get('stkCallback')
        
        if stk_callback:
            checkout_id = stk_callback.get('CheckoutRequestID')
            result_code = stk_callback.get('ResultCode')
            result_desc = stk_callback.get('ResultDesc')

            try:
                payment = Payment.objects.get(checkout_request_id=checkout_id)
            except Payment.DoesNotExist:
                # Log untracked checkout IDs for administrative review
                return Response({"ResultCode": 1, "ResultDesc": "Untracked transaction rejected"})

            if result_code == 0:
                metadata_items = stk_callback.get('CallbackMetadata', {}).get('Item', [])
                metadata = {item['Name']: item.get('Value') for item in metadata_items}
                
                # Extract payment details
                receipt_number = metadata.get('MpesaReceiptNumber')
                
                # Ensure callback processing is idempotent
                if Payment.objects.filter(mpesa_receipt=receipt_number).exists():
                    return Response({"ResultCode": 0, "ResultDesc": "Processed"})

                payment.status = 'completed'
                payment.mpesa_receipt = receipt_number
                payment.save(update_fields=['status', 'mpesa_receipt'])

                # Apply payment sequentially to outstanding repayment schedules
                allocate_repayment_ledger(payment.loan, payment.amount)
            else:
                payment.status = 'failed'
                payment.failure_reason = result_desc
                payment.save(update_fields=['status', 'failure_reason'])

            return Response({"ResultCode": 0, "ResultDesc": "Callback processed successfully."})

        # Process B2C confirmation callback
        result = payload.get('Result')
        if result:
            originator_conv_id = result.get('OriginatorConversationID')
            result_code = result.get('ResultCode')
            result_desc = result.get('ResultDesc')
            transaction_id = result.get('TransactionID')

            try:
                payment = Payment.objects.get(checkout_request_id=originator_conv_id)
            except Payment.DoesNotExist:
                return Response({"ResultCode": 1, "ResultDesc": "Untracked transaction rejected"})

            if result_code == 0:
                # Ensure callback processing is idempotent
                if payment.status == 'completed':
                    return Response({"ResultCode": 0, "ResultDesc": "Processed"})

                payment.status = 'completed'
                payment.mpesa_receipt = transaction_id
                payment.save(update_fields=['status', 'mpesa_receipt'])

                # Mark the parent loan as active and set disbursement date
                loan = payment.loan
                loan.status = 'active'
                loan.disbursed_at = timezone.now()
                loan.save(update_fields=['status', 'disbursed_at'])
            else:
                payment.status = 'failed'
                payment.failure_reason = result_desc
                payment.save(update_fields=['status', 'failure_reason'])

            return Response({"ResultCode": 0, "ResultDesc": "Callback processed successfully."})

        return Response({"ResultCode": 1, "ResultDesc": "Invalid payload schema."}, status=status.HTTP_400_BAD_REQUEST)

# Django helper utility import
from django.shortcuts import get_object_or_404