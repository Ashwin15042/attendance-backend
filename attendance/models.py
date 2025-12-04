from django.db import models
from django.contrib.auth import get_user_model
from datetime import datetime, timedelta

User = get_user_model()

class Attendance(models.Model):
    STATUS_CHOICES = (
        ('PRESENT', 'Present'),
        ('ABSENT', 'Absent'),
    )

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='attendance_logs')
    date = models.DateField()
    in_time = models.TimeField(blank=True, null=True)
    out_time = models.TimeField(blank=True, null=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ABSENT')
    duration = models.DurationField(blank=True, null=True)
    extra_hours = models.DurationField(blank=True, null=True)
    pending_hours = models.DurationField(blank=True, null=True)
    REQUIRED_WORK = timedelta(hours=8)

    def save(self, *args, **kwargs):
        """
        Calculate:
        - In-office duration only between 09:00–19:30
        - Extra hours
        - Pending hours
        """

        OFFICE_START = datetime.strptime("09:00", "%H:%M").time()
        OFFICE_END = datetime.strptime("19:30", "%H:%M").time()

        if self.in_time and self.out_time:

            raw_start = datetime.combine(self.date, self.in_time)
            raw_end = datetime.combine(self.date, self.out_time)

            if raw_end < raw_start:
                raw_end += timedelta(days=1)

            office_start_dt = datetime.combine(self.date, OFFICE_START)
            office_end_dt = datetime.combine(self.date, OFFICE_END)

            start_dt = max(raw_start, office_start_dt)
            end_dt = min(raw_end, office_end_dt)

            if end_dt <= start_dt:
                worked = timedelta(0)
            else:
                worked = end_dt - start_dt

            self.duration = worked

            if worked > self.REQUIRED_WORK:
                self.extra_hours = worked - self.REQUIRED_WORK
                self.pending_hours = timedelta(0)

            elif worked < self.REQUIRED_WORK:
                self.pending_hours = self.REQUIRED_WORK - worked
                self.extra_hours = timedelta(0)

            else:
                self.extra_hours = timedelta(0)
                self.pending_hours = timedelta(0)

            self.status = "PRESENT"

        else:
            
            self.duration = timedelta(0)
            self.extra_hours = timedelta(0)
            self.pending_hours = timedelta(hours=8)
            self.status = "ABSENT"

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.username} - {self.date} ({self.status})"
