from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PaymentViewSet, InitiateRepaymentView, MpesaCallbackView

router = DefaultRouter()
router.register('history', PaymentViewSet, basename='payment_history')

urlpatterns = [
    path('payments/initiate-repayment/', InitiateRepaymentView.as_view(), name='initiate_repayment'),
    path('payments/mpesa/callback/', MpesaCallbackView.as_view(), name='mpesa_callback'),
    path('payments/', include(router.urls)),
]