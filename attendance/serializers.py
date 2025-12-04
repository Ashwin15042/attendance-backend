from rest_framework import serializers
from django.contrib.auth import get_user_model
from datetime import timedelta, datetime
from .models import Attendance

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'employee_code', 'company_id']

class AttendanceSerializer(serializers.ModelSerializer):
    
    employee_code = serializers.SerializerMethodField()
    company_id = serializers.SerializerMethodField()
    username = serializers.CharField(source="user.first_name", read_only=True)
    duration = serializers.SerializerMethodField()
    extra_hours = serializers.SerializerMethodField()
    pending_hours = serializers.SerializerMethodField()

    class Meta:
        model = Attendance
        fields = [
            "id", "user", "employee_code", "company_id",
            "username", "date", "in_time", "out_time",
            "duration", "extra_hours", "pending_hours", "status"
        ]

    def get_employee_code(self, obj):
        return getattr(obj.user, "employee_code", "-")

    def get_company_id(self, obj):
        return getattr(obj.user, "company_id", "-")

    def format_delta(self, value):
        if not value:
            return "-"
        total_seconds = int(value.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours}h {minutes:02d}m"

    def get_duration(self, obj):
        return self.format_delta(obj.duration)

    def get_extra_hours(self, obj):
        return self.format_delta(obj.extra_hours)

    def get_pending_hours(self, obj):
        return self.format_delta(obj.pending_hours)

class AttendanceSummarySerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.first_name', read_only=True)
    employee_code = serializers.CharField(source="user.employee_code", read_only=True)

    total_work_hours = serializers.SerializerMethodField()
    total_extra_hours = serializers.SerializerMethodField()
    total_pending_hours = serializers.SerializerMethodField()

    class Meta:
        model = Attendance
        fields = [
            'username', 'employee_code', 'month',
            'total_days_present', 'total_days_absent',
            'total_work_hours', 'total_extra_hours', 'total_pending_hours'
        ]

    
    def format_delta(self, value):
        if not value:
            return "0h 00m"
        total_seconds = int(value.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours}h {minutes:02d}m"

    def get_total_work_hours(self, obj):
        return self.format_delta(obj.total_work_hours)

    def get_total_extra_hours(self, obj):
        return self.format_delta(obj.total_extra_hours)

    def get_total_pending_hours(self, obj):
        return self.format_delta(obj.total_pending_hours)
