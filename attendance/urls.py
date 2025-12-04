from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AttendanceViewSet, get_all_users, monthly_attendance_summary

router = DefaultRouter()
router.register(r'', AttendanceViewSet, basename='attendance')

urlpatterns = [
    path('users/', get_all_users, name="get_all_users"),
    path('monthly-summary/', monthly_attendance_summary, name="monthly_summary"),
    path('', include(router.urls)),
]
