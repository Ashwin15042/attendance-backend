from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from attendance.models import Attendance
from attendance.utils.mssql_connector import fetch_all

User = get_user_model()


class Command(BaseCommand):
    help = "Fetch attendance logs from MSSQL and store them in Django DB (optionally filter by UserId or Company)"
        
    def add_arguments(self, parser):
        parser.add_argument(
            '--userid',
            type=str,
            help='Fetch attendance only for this specific UserId (employee_code)',
        )
        parser.add_argument(
            '--company',
            type=str,
            help='Fetch attendance for all users in this specific company ID',
        )

    def handle(self, *args, **options):
        company_users = User.objects.all().values()
        user_ids = []
        for user in company_users:
            emp_code = user["employe_codde"]
            if emp_code:
                user_ids.append(emp_code)

        
        print(user_ids)
        
        for user_id in user_ids:
            print(user_id)
            sql_query = f"""
                SELECT 
                    CAST(LogDate AS DATE) AS AttendanceDate,
                    UserId,
                    MIN(LogDate) AS InTime,
                    MAX(LogDate) AS OutTime,
                    CASE 
                        WHEN COUNT(*) > 0 THEN 'Present'
                        ELSE 'Absent'
                    END AS Status
                FROM DeviceLogs_11_2025
                WHERE UserId = '{user_id}'
                  AND MONTH(LogDate) = MONTH(GETDATE())
                  AND YEAR(LogDate) = YEAR(GETDATE())
                GROUP BY CAST(LogDate AS DATE), UserId
                ORDER BY AttendanceDate;
            """

            logs = fetch_all(sql_query)

            if not logs:
                self.stdout.write(self.style.WARNING(f"⚠️ No logs found for user {user_id}"))
                continue

            for row in logs:
                attendance_date = row.get('AttendanceDate')
                in_time = row.get('InTime')
                out_time = row.get('OutTime')
                status = row.get('Status')

                
                in_time = in_time.time() if in_time else None
                out_time = out_time.time() if out_time else None

                
                self.stdout.write(f"{user_id}: IN={in_time}, OUT={out_time}")

                try:
                    user = User.objects.get(employe_codde=user_id)
                except User.DoesNotExist:
                    self.stdout.write(self.style.WARNING(f"⚠️ User {user_id} not found in Django DB"))
                    continue

                obj, created = Attendance.objects.update_or_create(
                    user=user,
                    date=attendance_date,  
                    defaults={
                        'in_time': in_time,
                        'out_time': out_time,
                        'status': status,
                    }
                )

                if created:
                    self.stdout.write(self.style.SUCCESS(f" Added attendance for {user_id} on {attendance_date}"))
                else:
                    self.stdout.write(self.style.SUCCESS(f" Updated attendance for {user_id} on {attendance_date}"))

        self.stdout.write(self.style.SUCCESS("🎉 Attendance logs stored successfully!"))
