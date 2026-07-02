from rest_framework import serializers
from decimal import Decimal
from .models import LoanProduct, Loan, RepaymentSchedule

class LoanProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = LoanProduct
        fields = '__all__'

class RepaymentScheduleSerializer(serializers.ModelSerializer):
    class Meta:
        model = RepaymentSchedule
        fields = '__all__'

class LoanApplicationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Loan
        fields = ['id', 'product', 'amount', 'term_months', 'status', 'applied_at', 'approved_at']
        read_only_fields = ['id', 'status', 'applied_at', 'approved_at']

    def validate(self, attrs):
        product = attrs['product']
        amount = attrs['amount']
        term = attrs['term_months']

        if amount < product.min_amount or amount > product.max_amount:
            raise serializers.ValidationError(
                f"Amount must be within KES {product.min_amount} and KES {product.max_amount}."
            )
        if term > product.max_term_months:
            raise serializers.ValidationError(
                f"Term length exceeds maximum limit of {product.max_term_months} months."
            )
        return attrs

class LoanDetailSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source='product.name', read_only=True)
    repayments = RepaymentScheduleSerializer(many=True, read_only=True)

    class Meta:
        model = Loan
        fields = [
            'id', 'borrower', 'product_name', 'amount', 'term_months', 
            'interest_rate', 'status', 'applied_at', 'approved_at', 
            'disbursed_at', 'repayments'
        ]

class SimulatorSerializer(serializers.Serializer):
    product_id = serializers.IntegerField()
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    term_months = serializers.IntegerField()