from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

class LeaveRequest(models.Model):
    LEAVE_TYPE_CHOICES = [
        ('CL', 'Casual Leave'),
        ('SL', 'Sick Leave'),
        ('PL', 'Privilege Leave'),
    ]

    DAY_TYPE = [
        ('FULL_DAY', 'Full Day'),
        ('FIRST_HALF', 'First Half'),
        ('SECOND_HALF', 'Second Half'),
    ]
    STATUS_CHOICES = (
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    leave_type = models.CharField(max_length=2, choices=LEAVE_TYPE_CHOICES)
    from_date = models.DateField()
    to_date = models.DateField()
    from_day_type = models.CharField(max_length=20, choices=DAY_TYPE, default='FULL_DAY')
    to_day_type = models.CharField(max_length=20, choices=DAY_TYPE, default='FULL_DAY')
    reason = models.TextField()

    status = models.CharField(
        max_length=10,
        choices=[('PENDING', 'Pending'), ('APPROVED', 'Approved'), ('REJECTED', 'Rejected')],
        default='PENDING'
    )

    approved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='approved_leaves'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user} - {self.leave_type} ({self.status})"
