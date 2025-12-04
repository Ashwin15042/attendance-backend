from celery import shared_task

@shared_task
def calculate_daily_attendance():
    print("✅ Celery is running attendance task!")
