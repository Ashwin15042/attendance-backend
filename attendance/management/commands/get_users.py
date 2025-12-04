from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from attendance.utils.mssql_connector import fetch_all

User = get_user_model()

class Command(BaseCommand):
    help = "Sync or show users from MSSQL"

    def handle(self, *args, **options):
        users = fetch_all("SELECT * FROM Employees WHERE CompanyId=4")

        for emp in users:
            emp_id = emp["EmployeeId"]
            emp_code = emp["EmployeeCode"]
            emp_name = emp["EmployeeName"]
            emp_email = emp["Email"] or None
            emp_designation = emp["Designation"]


            if not emp_email or emp_code.startswith('del'):
                continue
            print(f"{emp_id}, {emp_code}, {emp_name}, {emp_email}, {emp_designation}")

            user = User.objects.filter(email=emp_email).first()

            if user:
                
                user.user_id = emp_id
                user.employee_code = emp_code
                user.designation = emp_designation
                user.save()
                print(f"Updated: {emp_email}")

            else:
                
                User.objects.create(
                    email=emp_email,
                    user_id=emp_id,
                    employe_codde=emp_code,
                    designation=emp_designation,
                    first_name=emp_name,
                )
                print(f"Created: {emp_email}")
