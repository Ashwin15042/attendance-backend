from django.contrib import admin
from datetime import timedelta
from .models import Attendance

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'date',
        'in_time',
        'out_time',
        'formatted_duration',
        'formatted_extra',
        'formatted_pending',
        'status',
    )

    list_filter = ('status', 'date')
    search_fields = ('user__email', 'user__first_name', 'user__username')
    ordering = ('-date',)

    def formatted_duration(self, obj):
        if obj.duration:
            total_seconds = int(obj.duration.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            return f"{hours}h {minutes}m"
        return "-"
    formatted_duration.short_description = "Duration"

    def formatted_extra(self, obj):
        if obj.extra_hours and obj.extra_hours != timedelta(0):
            total_seconds = int(obj.extra_hours.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            return f"{hours}h {minutes}m"
        return "-"
    formatted_extra.short_description = "Extra Hours"

    def formatted_pending(self, obj):
        if obj.pending_hours and obj.pending_hours != timedelta(0):
            total_seconds = int(obj.pending_hours.total_seconds())
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            return f"{hours}h {minutes}m"
        return "-"
    formatted_pending.short_description = "Pending Hours"
