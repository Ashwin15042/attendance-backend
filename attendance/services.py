from attendance.models import Attendance
from datetime import datetime

def recalc_attendance(user_id, date):
    """
    Recalculate duration & hours after MSSQL update.
    """
    try:
        record = Attendance.objects.get(user_id=user_id, date=date)
        record.save()  
        print(f"Recalculated: {user_id} on {date}")
        return True
    except Attendance.DoesNotExist:
        print(f"No attendance record for {user_id} on {date}")
        return False
