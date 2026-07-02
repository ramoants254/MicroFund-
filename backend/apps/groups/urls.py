from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import LendingGroupViewSet, GroupLoanViewSet, GuarantorRequestViewSet

router = DefaultRouter()
router.register('groups', LendingGroupViewSet, basename='lending_groups')
router.register('group-loans', GroupLoanViewSet, basename='group_loans')
router.register('guarantors', GuarantorRequestViewSet, basename='guarantor_requests')

urlpatterns = [
    path('', include(router.urls)),
]