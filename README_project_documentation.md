# Attendance Management — Project Documentation

Date: 2025-11-27

This document summarizes the Attendance Management Django project in this workspace. It covers the project layout, important configuration, models, serializers, API endpoints, background tasks, setup/run instructions, and recommended next steps.

---

## Quick summary

A Django + Django REST Framework project that provides an attendance tracking API, a custom user model, leave requests, and Celery-based scheduled jobs. The repository uses SQLite by default and also has a configured MSSQL connection. Authentication is based on token auth (DRF TokenAuthentication), and there's an Auth0 token verification helper.

## Repository layout (important files)

- `manage.py` — Django CLI entry.
- `requirements.txt` — Python dependencies.
- `attendance_management/` — project settings and WSGI/ASGI/Celery bootstrap.
  - `settings.py` — main configuration (DBs, REST_FRAMEWORK, Celery beat schedule, email settings).
  - `celery.py` — Celery app bootstrap.
  - `urls.py` — project URL routing.
- `accounts/` — custom user app
  - `models.py` — `CustomUser` definition.
  - `views.py` — token verification, user viewset.
  - `serializers.py` — `UserSerializer`.
  - `urls.py` — routes for `verifytoken` and `user` viewset.
- `attendance/` — attendance domain
  - `models.py` — `Attendance` model and save logic.
  - `serializers.py` — `AttendanceSerializer`, `AttendanceSummarySerializer`.
  - `views.py` — `AttendanceViewSet`, `monthly_attendance_summary`, `get_all_users` endpoints.
  - `urls.py` — attendance routes.
  - `services.py` — `recalc_attendance` helper.
  - `tasks.py` — Celery tasks (scheduled task placeholder).
  - `management/commands/` — custom management commands (`calc_summary.py`, `execute.py`, `get_users.py`).
- `leave/` — leave request app
  - `models.py` — `LeaveRequest` model.

---

## Important configuration notes (`attendance_management/settings.py`)

- `AUTH_USER_MODEL = 'accounts.CustomUser'` — a custom user with email as username field.
- Databases:
  - Default: SQLite (`db.sqlite3`) for local dev.
  - `mssql_db`: MS SQL configuration (credentials present in settings; consider moving to env vars).
- REST framework:
  - `DEFAULT_AUTHENTICATION_CLASSES`: `TokenAuthentication` (DRF tokens).
  - `DEFAULT_PERMISSION_CLASSES`: `IsAuthenticated`.
- Celery:
  - Broker & result backend: `redis://localhost:6379/0`.
  - `CELERY_BEAT_SCHEDULE` contains a schedule for `attendance.tasks.calculate_daily_attendance` (every 2 minutes in current config).
- CORS: `CORS_ALLOW_ALL_ORIGINS = True` and several local origins listed.
- Email credentials are present in `settings.py` (move to secure store before production).

---

## Models

### `accounts.models.CustomUser`

- Inherits from `AbstractUser` but uses `email` as `USERNAME_FIELD` and removes `username`.
- Key fields: `email` (unique), `user_id`, `designation`, `employe_codde` (note: likely a typo; field name is `employe_codde`).

Notes/Issues:
- Field `employe_codde` appears misspelled; likely should be `employee_code`. This causes the serializers elsewhere to reference a differently spelled field (or may use `employee_code` via other model migrations). Consider renaming with a migration.

### `attendance.models.Attendance`

Fields:
- `user` (FK to CustomUser)
- `date` (DateField)
- `in_time`, `out_time` (TimeField, nullable)
- `status` (PRESENT/ABSENT)
- `duration`, `extra_hours`, `pending_hours` (DurationField, nullable)
- `REQUIRED_WORK = timedelta(hours=8)`

Behavior (in `save` override):
- The model calculates `duration`, `extra_hours`, `pending_hours`, and `status` on save.
- The office time window is hard-coded as 09:00 — 19:30.
- If `in_time` and `out_time` are set, it computes worked time within office hours, clamps times to office window, handles overnight `out_time` (if `out_time` < `in_time`), sets `status` = `PRESENT` and computes `extra_hours` / `pending_hours` relative to 8 hours.
- If missing `in_time`/`out_time`, marks as `ABSENT` and sets pending to 8 hours.

Edge cases already handled: overnight out-time crossing midnight, clamping to office hours, equal/shorter/longer than required work.

### `leave.models.LeaveRequest`

Fields include `user`, `leave_type` (CL/SL/PL), `from_date`, `to_date`, `from_day_type`, `to_day_type`, `reason`, `status`, `approved_by`, `created_at`.

---

## Serializers

### `attendance.serializers.AttendanceSerializer`

- Serializes `Attendance` and adds computed fields:
  - `employee_code` and `company_id` fetched from related user via `getattr` (returns `-` if absent).
  - `username` (first name).
  - `duration`, `extra_hours`, `pending_hours` are formatted human-readable strings (`"8h 00m"`).

### `attendance.serializers.AttendanceSummarySerializer`

- Intended for monthly summaries. Provides `total_work_hours`, `total_extra_hours`, `total_pending_hours` as formatted strings.

### `accounts.serializers.UserSerializer`

- Basic serializer for `CustomUser` exposing `id, username, email, first_name, last_name, company_id, employee_code` (note: `employee_code` may not match model field names — check consistency).

---

## Views and API endpoints

Project routing mounts apps under `/api/` in `attendance_management/urls.py`:
- `/api/attendance/` → attendance urls
- `/api/accounts/` → accounts urls
- `/api/leave/` → leave urls

### Accounts
- `POST /api/accounts/verifytoken/` — `verify_token` view:
  - Expects a JSON body with `token` (Auth0 JWT).
  - Fetches Auth0 JWKS and verifies the token, extracts email from token payload (either from `https://attendance-api.com/email` or `email`), creates or gets a `CustomUser` with that email, and returns a DRF Token in the response.
  - Response includes `auth_token`, `is_new_user` flag.
- `GET /api/accounts/user/` — viewset `UserViewSet.list` returns the requesting user's data (requires token auth).

### Attendance
- `GET /api/attendance/` — `AttendanceViewSet.list` (ReadOnlyModelViewSet):
  - Query params supported: `month` (int), `year` (int), `user_id` (for superusers to fetch specific user).
  - If superuser: returns attendance for all users or a specific user via `user_id`.
  - For normal users: returns only that user's attendance for the given month/year.
  - The view builds a list of working days (Mon–Fri up to today) and returns entries per day per user; entries include `date`, `user`, `user_id`, `in_time`, `out_time`, `duration`, `extra_hours`, `pending_hours`, `status`.
  - Missing records are returned as `ABSENT` entries with dashes for times.

- `GET /api/attendance/users/` — `get_all_users` (superuser-only) returns a list of active users with `id`, `name`, `email`.

- `GET /api/attendance/monthly-summary/` — `monthly_attendance_summary` returns per-user monthly aggregates including present/absent counts, leaves, work/extra/pending hours, and shortfall. It uses `LeaveRequest` to exclude approved leaves.

Router notes:
- The attendance router also registers viewset routes (e.g., `/api/attendance/{pk}/` read endpoints), but `AttendanceViewSet` is configured as a `ReadOnlyModelViewSet`.

Example request to list attendance for current month (authenticated):

- GET /api/attendance/?month=11&year=2025

---

## Services & management

- `attendance.services.recalc_attendance(user_id, date)` — reloads the `Attendance` record and calls `save()` to recalculate durations (useful after importing or synchronizing time entries from MSSQL).

- `attendance.management.commands/` contains utilities like `calc_summary.py`, `execute.py`, `get_users.py` (helpers and schedulable management tasks). Inspect those files for details.

---

## Celery and scheduled tasks

- `attendance.tasks.calculate_daily_attendance` exists and is registered with `@shared_task`. Currently its implementation only prints a message (placeholder).
- `settings.CELERY_BEAT_SCHEDULE` schedules `attendance.tasks.calculate_daily_attendance` every 2 minutes (via `crontab(minute='*/2')`) — be careful with such a frequent schedule in production.
- Celery bootstrap is in `attendance_management/celery.py`.

To run Celery (typical commands):

PowerShell (or WSL preferred):

```powershell
# Start a worker
celery -A attendance_management worker -l info

# Start beat scheduler separately (recommended) in another terminal
celery -A attendance_management beat -l info
```

Note: Celery on native Windows may have limitations; using WSL2, Docker, or a Linux VM is recommended for production/dev parity.

---

## How to set up locally (development)

1. Create and activate a virtual environment (PowerShell example):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
```

3. Apply migrations and create a superuser:

```powershell
python manage.py migrate
python manage.py createsuperuser
```

4. Run the development server:

```powershell
python manage.py runserver
```

5. (Optional) Start Celery worker and beat (see note about Windows):

```powershell
# run in separate terminals
celery -A attendance_management worker -l info
celery -A attendance_management beat -l info
```

6. Use the `verifytoken` endpoint to exchange an Auth0 JWT for a DRF token. The API uses token authentication (Token in Authorization header: `Token <key>`).

---

## Tests

- There are `tests.py` files in `attendance/`, `accounts/`, and `leave/` — run them with Django test runner:

```powershell
python manage.py test
```

Add or extend tests for the following critical pieces:
- `Attendance.save()` behavior (duration, extra/pending) including edge cases like overnight shifts.
- `monthly_attendance_summary` correctness with overlaps with `LeaveRequest` ranges.
- `accounts.verify_token` error cases (invalid token, missing email).

---

## Security & cleanup recommendations

1. Remove secrets from `settings.py` (SECRET_KEY, EMAIL_HOST_PASSWORD, MSSQL password). Use environment variables or a secrets manager.
2. Fix the misspelled `employe_codde` field in `CustomUser` (rename to `employee_code`) with a proper migration and update places that reference it.
3. Avoid `CORS_ALLOW_ALL_ORIGINS=True` in production.
4. Consider stronger authentication flows (JWT or OAuth integration complete) if relying on Auth0; ensure audience/issuer are validated.
5. Add logging and error handling to Celery tasks and background jobs.

---

## Quick API examples (using `curl`)

1) Exchange Auth0 token for DRF token:

```bash
curl -X POST "http://127.0.0.1:8000/api/accounts/verifytoken/" -H "Content-Type: application/json" -d '{"token":"<AUTH0_JWT>"}'
```

2) Get attendance for current month (replace <TOKEN>):

```bash
curl -H "Authorization: Token <TOKEN>" "http://127.0.0.1:8000/api/attendance/?month=11&year=2025"
```

---

## Known TODOs and suggested improvements

- Implement a real `calculate_daily_attendance` Celery task: aggregate new records, import from MSSQL, recalc durations via `recalc_attendance` as needed.
- Harden token verification and map user attributes consistently (company_id, employee_code).
- Add comprehensive unit tests and CI.
- Add an API to post in/out punches (if required) and to edit attendance records.
- Consider adding read/write permissions for managers vs employees.

---

## Where I looked (key files)

- `attendance_management/settings.py`
- `attendance/models.py`, `attendance/serializers.py`, `attendance/views.py`, `attendance/urls.py`, `attendance/services.py`, `attendance/tasks.py`
- `accounts/models.py`, `accounts/serializers.py`, `accounts/views.py`, `accounts/urls.py`
- `leave/models.py`
- `attendance_management/celery.py`, `manage.py`, `requirements.txt`

---

If you'd like, I can:
- Open a PR that implements the suggested security fixes (move sensitive values into env vars and update settings loader).
- Create unit tests for `Attendance.save()` to lock down edge cases.
- Rename the `employe_codde` field (with migration) and update serializers/views to use `employee_code` consistently.

Tell me which follow-up you prefer and I will proceed (I can also run tests or create the PR).