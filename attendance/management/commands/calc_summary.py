from django.core.management.base import BaseCommand
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth
from attendance.models import Attendance, AttendanceSummary
from datetime import timedelta

class Command(BaseCommand):
    help = "Generate monthly attendance summary for all users"

    def handle(self, *args, **kwargs):
        grouped = (
            Attendance.objects
            .annotate(month=TruncMonth("date"))
            .values("user", "month")
            .annotate(
                total_present=Count("id", filter=Q(status="PRESENT")),
                total_absent=Count("id", filter=Q(status="ABSENT")),
                work_hours=Sum("duration"),
                extra_hours=Sum("extra_hours"),
                pending_hours=Sum("pending_hours"),
            )
        )

        for item in grouped:
            AttendanceSummary.objects.update_or_create(
                user_id=item["user"],
                month=item["month"].strftime("%B %Y"),
                defaults={
                    "total_days_present": item["total_present"],
                    "total_days_absent": item["total_absent"],
                    "total_work_hours": item["work_hours"] or timedelta(),
                    "total_extra_hours": item["extra_hours"] or timedelta(),
                    "total_pending_hours": item["pending_hours"] or timedelta(),
                }
            )

        self.stdout.write(self.style.SUCCESS("✅ Monthly Attendance Summary Updated."))
