from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'phone', 'email', 'role', 'kyc_status', 'credit_score', 'is_phone_verified', 'created_at']
        read_only_fields = ['id', 'kyc_status', 'credit_score', 'is_phone_verified', 'created_at']

class UserRegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ['phone', 'email', 'password', 'role']

    def create(self, validated_data):
        user = User.objects.create_user(
            phone=validated_data['phone'],
            email=validated_data.get('email'),
            password=validated_data['password'],
            role=validated_data.get('role', 'borrower')
        )
        return user

class OTPVerifySerializer(serializers.Serializer):
    phone = serializers.CharField()
    otp = serializers.CharField(max_length=6, min_length=6)

# Conforming simple-jwt to target API response standard
class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        user_info = UserSerializer(self.user).data
        return {
            "status": "success",
            "message": "Login successful",
            "data": {
                "access": data["access"],
                "refresh": data["refresh"],
                "user": user_info
            }
        }