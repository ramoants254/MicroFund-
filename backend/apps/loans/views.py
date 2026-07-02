from rest_framework import viewsets, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.utils import timezone
from django.shortcuts import get_object_or_404

from .models import LoanProduct, Loan, RepaymentSchedule
from .serializers import (
    LoanProductSerializer, 
    LoanApplicationSerializer, 
    LoanDetailSerializer, 
    SimulatorSerializer
)
from .utils import generate_reducing_balance_schedule
from .tasks import calculate_credit_score_task
from rest_framework.decorators import action
from apps.users.permissions import IsLoanOfficer, IsAdmin


class LoanProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LoanProduct.objects.filter(is_active=True)
    serializer_class = LoanProductSerializer
    permission_classes = [permissions.AllowAny]

class LoanCalculatorView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = SimulatorSerializer(data=request.data)
        if serializer.is_valid():
            prod_id = serializer.validated_data['product_id']
            amount = serializer.validated_data['amount']
            term = serializer.validated_data['term_months']
            
            product = get_object_or_404(LoanProduct, id=prod_id)
            
            # Generate preview amortization dates and amounts
            schedule = generate_reducing_balance_schedule(
                amount=amount,
                annual_rate=product.interest_rate,
                term_months=term,
                start_date=timezone.now().date() + timezone.timedelta(days=30)
            )
            
            return Response({
                "status": "success",
                "message": "Calculation simulation generated successfully.",
                "data": {
                    "product": product.name,
                    "interest_rate": product.interest_rate,
                    "amortization_table": schedule
                }
            })
        return Response({
            "status": "error",
            "message": "Invalid simulation input values.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

class LoanApplicationViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Loan officers and admins must see all loans in the pipeline
        if self.request.user.role in ['loan_officer', 'admin']:
            return Loan.objects.all()
        return Loan.objects.filter(borrower=self.request.user)

    def get_serializer_class(self):
        if self.action in ['retrieve', 'list']:
            return LoanDetailSerializer
        return LoanApplicationSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        if serializer.is_valid():
            product = serializer.validated_data['product']
            loan = serializer.save(
                borrower=request.user,
                status='submitted',
                interest_rate=product.interest_rate
            )
            calculate_credit_score_task.delay(request.user.id)
            return Response({
                "status": "success",
                "message": "Application submitted for underwriting review.",
                "data": LoanApplicationSerializer(loan).data
            }, status=status.HTTP_201_CREATED)
            
        return Response({
            "status": "error",
            "message": "Application fields failed validation tests.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsLoanOfficer | IsAdmin])
    def approve(self, request, pk=None):
        loan = self.get_object()
        if loan.status != 'submitted':
            return Response({"status": "error", "message": "Only submitted loans can be approved."}, status=status.HTTP_400_BAD_REQUEST)
        
        loan.status = 'approved'
        loan.approved_at = timezone.now()
        loan.reviewed_by = request.user
        loan.save() # This triggers our model-level save safeguard generating schedules!
        
        # Trigger outbound B2C disbursement task
        from .tasks import disburse_loan_task
        disburse_loan_task.delay(str(loan.id))
        
        return Response({"status": "success", "message": "Loan successfully approved and schedules generated."})

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated, IsLoanOfficer | IsAdmin])
    def reject(self, request, pk=None):
        loan = self.get_object()
        if loan.status != 'submitted':
            return Response({"status": "error", "message": "Only submitted loans can be rejected."}, status=status.HTTP_400_BAD_REQUEST)
        
        reason = request.data.get('reason', 'Rejected by underwriting policy.')
        loan.status = 'rejected'
        loan.rejection_reason = reason
        loan.reviewed_by = request.user
        loan.save()
        
        return Response({"status": "success", "message": "Loan application rejected."})

