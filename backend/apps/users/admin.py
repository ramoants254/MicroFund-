from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    # Appended 'kyc_status' to displays and filters
    list_display = ('id', 'phone', 'email', 'role', 'kyc_status', 'credit_score', 'is_phone_verified', 'is_active', 'is_staff')
    list_filter = ('role', 'kyc_status', 'is_phone_verified', 'is_active', 'is_staff', 'is_superuser')
    search_fields = ('phone', 'email')
    ordering = ('-id',)

    fieldsets = (
        (None, {'fields': ('phone', 'password')}),
        ('Personal Info', {'fields': ('email', 'role', 'credit_score', 'kyc_status')}),
        ('Verification', {'fields': ('is_phone_verified', 'otp_code', 'otp_created_at')}),
        ('Permissions', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'created_at', 'updated_at')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('phone', 'password1', 'password2', 'email', 'role'),
        }),
    )

    readonly_fields = ('created_at', 'updated_at', 'last_login')