from rest_framework import serializers
from .models import LeaveRequest

class LeaveRequestSerializer(serializers.ModelSerializer):

    username = serializers.CharField(source="user.first_name", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    employee_code = serializers.CharField(source="user.employe_codde", read_only=True)
    leave_type_display = serializers.CharField(source="get_leave_type_display", read_only=True)
    from_day_type_display = serializers.CharField(source="get_from_day_type_display", read_only=True)
    to_day_type_display = serializers.CharField(source="get_to_day_type_display", read_only=True)
    from_day_type = serializers.ChoiceField(choices=LeaveRequest.DAY_TYPE)
    to_day_type = serializers.ChoiceField(choices=LeaveRequest.DAY_TYPE)

    class Meta:
        model = LeaveRequest
        fields = [
            "id",
            "user",
            "username",
            "email",
            "employee_code",
            "leave_type",
            "leave_type_display",
            "from_date",
            "to_date",
            "from_day_type",
            "from_day_type_display",
            "to_day_type",
            "to_day_type_display",
            "reason",
            "status",
            "approved_by",
            "created_at",
        ]
        read_only_fields = ["status", "approved_by", "user", "created_at"]
