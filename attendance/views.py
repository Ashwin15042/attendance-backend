from rest_framework import viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db.models import Sum
from django.contrib.auth import get_user_model
from calendar import monthrange, month_name
from datetime import datetime, timedelta
from .models import Attendance
from .serializers import AttendanceSerializer

User = get_user_model()

def format_hours(td):
    """Format timedelta → '8h 20m' style."""
    if not td:
        return "-"
    total_minutes = int(td.total_seconds() // 60)
    hours = total_minutes // 60
    minutes = total_minutes % 60
    return f"{hours}h {minutes}m"


def sum_duration(queryset, field):
    """Sum DurationField without recalculating."""
    total = timedelta()
    for item in queryset:
        v = getattr(item, field)
        if v:
            total += v
    return total

class AttendanceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Attendance.objects.all()
    serializer_class = AttendanceSerializer
    permission_classes = [IsAuthenticated]

    def list(self, request, *args, **kwargs):

        user = request.user
        today = datetime.today().date()
        month = int(request.GET.get("month", today.month))
        year = int(request.GET.get("year", today.year))
        user_id = request.GET.get("user_id")

        if user.is_superuser:
            if user_id:
                target_user = User.objects.get(id=user_id)
                attendance_records = Attendance.objects.filter(
                    user=target_user, date__year=year, date__month=month
                )
                users_list = [target_user]
            else:
                attendance_records = Attendance.objects.filter(
                    date__year=year, date__month=month
                ).select_related("user")
                users_list = list(User.objects.filter(is_active=True))
        else:
            attendance_records = Attendance.objects.filter(
                user=user, date__year=year, date__month=month
            )
            users_list = [user]

        _, total_days = monthrange(year, month)

        working_days = [
            datetime(year, month, d).date()
            for d in range(1, total_days + 1)
            if datetime(year, month, d).weekday() < 5
            and datetime(year, month, d).date() <= today
        ]

        record_map = {(rec.user.id, rec.date): rec for rec in attendance_records}
        output = []

        for day in working_days:
            for emp in users_list:
                rec = record_map.get((emp.id, day))

                if rec:
                    output.append({
                        "date": rec.date.isoformat(),
                        "user": emp.get_full_name() or emp.username,
                        "user_id": emp.id,
                        "in_time": rec.in_time.strftime("%H:%M:%S") if rec.in_time else "-",
                        "out_time": rec.out_time.strftime("%H:%M:%S") if rec.out_time else "-",
                        "duration": format_hours(rec.duration),
                        "extra_hours": format_hours(rec.extra_hours),
                        "pending_hours": format_hours(rec.pending_hours),
                        "status": rec.status,
                    })
                else:
                    output.append({
                        "date": day.isoformat(),
                        "user": emp.get_full_name() or emp.username,
                        "user_id": emp.id,
                        "in_time": "-",
                        "out_time": "-",
                        "duration": "-",
                        "extra_hours": "-",
                        "pending_hours": "-",
                        "status": "ABSENT",
                    })

        output.sort(
    key=lambda x: (
        x.get("date") or "",
        x.get("user") or ""
    )
)

        return Response(output)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_all_users(request):
    if not request.user.is_superuser:
        return Response({"error": "Permission denied"}, status=403)

    users = User.objects.filter(is_active=True).order_by("first_name")
    return Response([
        {
            "id": u.id,
            "name": f"{u.first_name} {u.last_name}".strip() or u.username,
            "email": u.email,
        }
        for u in users
    ])

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def monthly_attendance_summary(request):

    from leave.models import LeaveRequest
    user = request.user
    user_id = request.GET.get("user_id")
    if user.is_superuser and not user_id:
        targets = User.objects.filter(is_active=True)
    elif user.is_superuser and user_id:
        targets = [User.objects.get(id=user_id)]
    else:
        targets = [user]

    summary = []

    for target in targets:

        month_groups = (
            Attendance.objects.filter(user=target)
            .values("date__year", "date__month")
            .distinct()
            .order_by("date__year", "date__month")
        )

        for grp in month_groups:

            year = grp["date__year"]
            month = grp["date__month"]

            month_data = Attendance.objects.filter(
                user=target, date__year=year, date__month=month
            )

            _, num_days = monthrange(year, month)
            working_days = [
                datetime(year, month, d).date()
                for d in range(1, num_days + 1)
                if datetime(year, month, d).weekday() < 5
            ]

            present_days = set(
                month_data.filter(status="PRESENT").values_list("date", flat=True)
            )

            leave_records = LeaveRequest.objects.filter(
                user=target,
                status="APPROVED",
                from_date__lte=datetime(year, month, num_days),
                to_date__gte=datetime(year, month, 1),
            ).values_list("from_date", "to_date")

            leave_days = set()
            for start, end in leave_records:
                d = start
                while d <= end:
                    if d.weekday() < 5:
                        leave_days.add(d)
                    d += timedelta(days=1)

           
            absent_days = set(working_days) - present_days - leave_days
            total_work = sum_duration(month_data, "duration")
            total_extra = sum_duration(month_data, "extra_hours")
            total_pending = sum_duration(month_data, "pending_hours")
            shortfall = total_pending - total_extra
            shortfall_fmt = format_hours(shortfall) if shortfall.total_seconds() > 0 else "-"

            summary.append({
                "user_id": target.id,
                "user": f"{target.first_name} {target.last_name}".strip() or target.username,
                "year": year,
                "month": month_name[month],
                "present": len(present_days),
                "absent": len(absent_days),
                "leaves": len(leave_days),
                "work_hours": format_hours(total_work),
                "extra_hours": format_hours(total_extra),
                "pending_hours": format_hours(total_pending),
                "shortfall": shortfall_fmt,
            })

    summary.sort(key=lambda x: (x["year"], x["month"]), reverse=True)
    return Response(summary)
