import csv
from django.http import HttpResponse
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status

from .analytics import calculate_portfolio_metrics
from .models import Loan
from apps.users.permissions import IsLoanOfficer, IsAdmin

class ExecutiveMetricsView(APIView):
    """Exposes real-time PAR risk analysis and collection rate metrics."""
    permission_classes = [permissions.IsAuthenticated, IsLoanOfficer | IsAdmin]

    def get(self, request):
        metrics = calculate_portfolio_metrics()
        return Response({
            "status": "success",
            "message": "Executive analytics metrics retrieved successfully.",
            "data": metrics
        })

class ExportActivePortfolioCSVView(APIView):
    """Generates an exportable CSV log of all active and overdue loans for auditing."""
    permission_classes = [permissions.IsAuthenticated, IsLoanOfficer | IsAdmin]

    def get(self, request):
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="active_portfolio_report.csv"'

        writer = csv.writer(response)
        # Write CSV Headers
        writer.writerow(['Loan ID', 'Borrower Phone', 'Product', 'Amount (KES)', 'Status', 'Disbursed At'])

        active_loans = Loan.objects.filter(status__in=['active', 'overdue']).select_related('borrower', 'product')
        
        for loan in active_loans:
            writer.writerow([
                loan.id,
                loan.borrower.phone,
                loan.product.name,
                loan.amount,
                loan.status.upper(),
                loan.disbursed_at.strftime('%Y-%m-%d %H:%M') if loan.disbursed_at else 'N/A'
            ])

        return response