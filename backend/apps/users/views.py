from rest_framework import status, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import RetrieveUpdateAPIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.utils import timezone
from django.contrib.auth import get_user_model

from .serializers import UserSerializer, UserRegisterSerializer, OTPVerifySerializer, CustomTokenObtainPairSerializer
from .services import send_otp_sms

User = get_user_model()

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            send_otp_sms(user.phone, user)
            return Response({
                "status": "success",
                "message": "User registered successfully. An OTP verification pin has been issued.",
                "data": UserSerializer(user).data
            }, status=status.HTTP_201_CREATED)
            
        return Response({
            "status": "error",
            "message": "Registration validations failed.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

class VerifyOTPView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        if serializer.is_valid():
            phone = serializer.validated_data['phone']
            otp = serializer.validated_data['otp']
            
            try:
                user = User.objects.get(phone=phone)
            except User.DoesNotExist:
                return Response({
                    "status": "error",
                    "message": "User lookup failed for this number."
                }, status=status.HTTP_404_NOT_FOUND)

            # Validate structural consistency and timeline thresholds
            if user.otp_code != otp:
                return Response({
                    "status": "error",
                    "message": "Incorrect verification credentials."
                }, status=status.HTTP_400_BAD_REQUEST)

            time_elapsed = timezone.now() - user.otp_created_at
            if time_elapsed.total_seconds() > 600: # 10 Minute Boundary
                return Response({
                    "status": "error",
                    "message": "The verification code has expired."
                }, status=status.HTTP_400_BAD_REQUEST)

            user.is_phone_verified = True
            user.otp_code = None
            user.save()

            # Automatically log in the user upon successful OTP validation
            refresh_token = RefreshToken.for_user(user)
            return Response({
                "status": "success",
                "message": "Identity successfully verified.",
                "data": {
                    "user": UserSerializer(user).data,
                    "refresh": str(refresh_token),
                    "access": str(refresh_token.access_token)
                }
            }, status=status.HTTP_200_OK)

        return Response({
            "status": "error",
            "message": "Payload verification parameters invalid.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

class UserProfileView(RetrieveUpdateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        return Response({
            "status": "success",
            "message": "User profile retrieved successfully.",
            "data": serializer.data
        })

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop('partial', False)
        instance = self.get_object()
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        if serializer.is_valid():
            self.perform_update(serializer)
            return Response({
                "status": "success",
                "message": "Profile updated successfully.",
                "data": serializer.data
            })
            
        return Response({
            "status": "error",
            "message": "Failed to update profile parameters.",
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)