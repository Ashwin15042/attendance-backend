from django.urls import path
from .views import (
    apply_leave,
    get_my_leaves,
    get_all_leaves,
    get_leave_balance,
    approve_leave_from_email,
    reject_leave_from_email,
)

urlpatterns = [
    path("apply/", apply_leave, name="apply_leave"),
    path("my-leaves/", get_my_leaves, name="my_leaves"),
    path("all/", get_all_leaves, name="all_leaves"),
    path("balance/", get_leave_balance, name="leave_balance"),
    path("approve-email/<int:leave_id>/", approve_leave_from_email, name="approve-email"),
    path("reject-email/<int:leave_id>/", reject_leave_from_email, name="reject-email"),
]
