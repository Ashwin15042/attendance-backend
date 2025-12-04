from rest_framework.decorators import (
    api_view,
    permission_classes,
    authentication_classes
)
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework import status
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import HttpResponse
import traceback
from .models import LeaveRequest
from .serializers import LeaveRequestSerializer

User = get_user_model()


DEFAULT_LEAVE_ALLOTMENT = {
    "CL": 12,
    "SL": 12,
    "PL": 12,
}

DAY_TYPE_NORMALIZE = {
    "FULL": "FULL_DAY",
    "FULL_DAY": "FULL_DAY",
    "FIRST_HALF": "FIRST_HALF",
    "SECOND_HALF": "SECOND_HALF",
}

def normalize_day_type(val):
    if not val:
        return "FULL_DAY"
    return DAY_TYPE_NORMALIZE.get(str(val).strip().upper(), "FULL_DAY")

def compute_leave_days_fraction(from_date, to_date, from_type, to_type):
    days = (to_date - from_date).days + 1
    total = float(days)

    if from_type in ("FIRST_HALF", "SECOND_HALF"):
        total -= 0.5
    if to_date != from_date:
        if to_type in ("FIRST_HALF", "SECOND_HALF"):
            total -= 0.5
    else:
        if (from_type in ("FIRST_HALF", "SECOND_HALF")
            and to_type in ("FIRST_HALF", "SECOND_HALF")):
            total = 0.5

    return max(total, 0.0)

@api_view(["POST"])
@permission_classes([IsAuthenticated])
def apply_leave(request):
    try:
        print("📩 Leave Request Received:", request.data)

        data = request.data.copy()
        data["user"] = request.user.id
        data["from_date"] = data.pop("start_date", data.get("from_date"))
        data["to_date"] = data.pop("end_date", data.get("to_date"))
        data["from_day_type"] = normalize_day_type(data.get("from_day_type"))
        data["to_day_type"] = normalize_day_type(data.get("to_day_type"))

        serializer = LeaveRequestSerializer(data=data)

        if not serializer.is_valid():
            print("Validation Error:", serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        leave = serializer.save(user=request.user, status="PENDING")

       
        approve_url = f"http://127.0.0.1:8000/api/leave/approve-email/{leave.id}/"
        reject_url = f"http://127.0.0.1:8000/api/leave/reject-email/{leave.id}/"

        html_message = f"""
        <html>
        <body>
            <h2>New Leave Request</h2>
            <p><strong>Employee:</strong> {request.user.email}</p>
            <p><strong>Leave Type:</strong> {leave.leave_type}</p>
            <p><strong>From:</strong> {leave.from_date}</p>
            <p><strong>To:</strong> {leave.to_date}</p>
            <p><strong>Reason:</strong> {leave.reason}</p>
            <p><strong>Status:</strong> PENDING</p>
            <br>
            <a href="{approve_url}"
               style="padding:10px 20px;background:green;color:white;text-decoration:none;border-radius:5px;">
                APPROVE
            </a>
            &nbsp;&nbsp;
            <a href="{reject_url}"
               style="padding:10px 20px;background:red;color:white;text-decoration:none;border-radius:5px;">
                REJECT
            </a>
            <br><br>
            <p>Please click a button to approve or reject this request.</p>
        </body>
        </html>
        """

        try:
            send_mail(
                f"New Leave Request - {request.user.email}",
                "",
                settings.DEFAULT_FROM_EMAIL,
                ["pradeep@neohorizon.io"], 
                html_message=html_message,
                fail_silently=False,
            )
            print("📧 Email Sent Successfully")
        except Exception as e:
            print("⚠️ Email Sending Failed:", e)

        return Response({"message": "Leave Applied Successfully", "data": serializer.data},
                        status=status.HTTP_201_CREATED)

    except Exception as e:
        traceback.print_exc()
        return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(["GET"])
@authentication_classes([])        
@permission_classes([AllowAny])    
def approve_leave_from_email(request, leave_id):
    try:
        leave = LeaveRequest.objects.filter(id=leave_id).first()
        if not leave:
            return HttpResponse("<h2>Invalid Leave ID </h2>")

        leave.status = "APPROVED"
        leave.save()
        send_mail(
            "Leave Approved",
            f"Your leave from {leave.from_date} to {leave.to_date} has been approved.",
            settings.DEFAULT_FROM_EMAIL,
            [leave.user.email, "ashwinsakthivel15@gmail.com"],
        )

        return HttpResponse("<h2 style='color:green;'>Leave Approved Successfully ✔</h2>")

    except Exception as e:
        return HttpResponse(str(e))


@api_view(["GET"])
@authentication_classes([])         
@permission_classes([AllowAny])     
def reject_leave_from_email(request, leave_id):
    try:
        leave = LeaveRequest.objects.filter(id=leave_id).first()
        if not leave:
            return HttpResponse("<h2>Invalid Leave ID </h2>")

        leave.status = "REJECTED"
        leave.save()

        send_mail(
            "Leave Rejected",
            f"Your leave from {leave.from_date} to {leave.to_date} has been rejected.",
            settings.DEFAULT_FROM_EMAIL,
            [leave.user.email, "ashwinsakthivel15@gmail.com"],
        )

        return HttpResponse("<h2 style='color:red;'>Leave Rejected </h2>")

    except Exception as e:
        return HttpResponse(str(e))

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_my_leaves(request):
    leaves = LeaveRequest.objects.filter(user=request.user).order_by("-created_at")
    serializer = LeaveRequestSerializer(leaves, many=True)
    return Response(serializer.data)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_all_leaves(request):
    if not request.user.is_superuser:
        return Response({"error": "Access Denied"}, status=403)

    leaves = LeaveRequest.objects.all().order_by("-created_at")
    serializer = LeaveRequestSerializer(leaves, many=True)
    return Response(serializer.data)

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def get_leave_balance(request):
    user = request.user

    result = {
        lt: {
            "opening": DEFAULT_LEAVE_ALLOTMENT[lt],
            "used": 0.0,
            "pending": 0,
            "balance": float(DEFAULT_LEAVE_ALLOTMENT[lt]),
        }
        for lt in DEFAULT_LEAVE_ALLOTMENT
    }

    approved = LeaveRequest.objects.filter(user=user, status="APPROVED")
    for lr in approved:
        days = compute_leave_days_fraction(
            lr.from_date,
            lr.to_date,
            normalize_day_type(lr.from_day_type),
            normalize_day_type(lr.to_day_type),
        )
        result[lr.leave_type]["used"] += days

    pending = LeaveRequest.objects.filter(user=user, status="PENDING")
    for lr in pending:
        result[lr.leave_type]["pending"] += 1

    for lt in result:
        result[lt]["used"] = float(round(result[lt]["used"], 2))
        result[lt]["balance"] = float(
            result[lt]["opening"] - result[lt]["used"] - result[lt]["pending"]
        )

    return Response(result)
