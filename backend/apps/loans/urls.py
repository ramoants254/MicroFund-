from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import LoanProductViewSet, LoanApplicationViewSet, LoanCalculatorView
from .views_analytics import ExecutiveMetricsView, ExportActivePortfolioCSVView

router = DefaultRouter()
router.register('products', LoanProductViewSet, basename='loan_products')
router.register('applications', LoanApplicationViewSet, basename='loan_applications')


urlpatterns = [
    path('loans/calculator/', LoanCalculatorView.as_view(), name='loan_calculator'),
    path('loans/analytics/executive-metrics/', ExecutiveMetricsView.as_view(), name='executive_metrics'),
    path('loans/analytics/export-csv/', ExportActivePortfolioCSVView.as_view(), name='export_portfolio_csv'),
    path('loans/', include(router.urls)),
]