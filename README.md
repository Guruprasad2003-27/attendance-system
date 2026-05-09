# AttendX – Student Attendance System

A full-featured attendance management system built with Django.

## Tech Stack
- **Backend**: Python 3.10+, Django 4.2
- **Database**: SQLite (dev) / MySQL (production)
- **Frontend**: Bootstrap 5, Chart.js, Font Awesome
- **Export**: openpyxl (Excel)

## Features
- Role-based login (Admin, Teacher, Student)
- Teacher: Take & mark attendance per session
- Student: Personal dashboard with subject-wise analytics
- Admin: Full management panel, low attendance alerts
- Reports: Filter by department, subject, semester, date
- Export attendance to formatted Excel (.xlsx)
- Charts: Bar charts for attendance visualization
- Notifications system

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run migrations
python manage.py makemigrations
python manage.py migrate

# 3. Load demo data (creates 1 admin, 3 teachers, 15 students + sample records)
python manage.py setup_demo

# 4. Run the server
python manage.py runserver
```

Then open http://127.0.0.1:8000/login/

## Demo Credentials

| Role    | Username  | Password     |
|---------|-----------|--------------|
| Admin   | admin     | admin@123    |
| Teacher | teacher1  | teacher@123  |
| Student | student1  | student@123  |

## MySQL Setup (Production)

In `attendance_system/settings.py`, uncomment and fill:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'attendance_db',
        'USER': 'root',
        'PASSWORD': 'yourpassword',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

Then create the MySQL database:
```sql
CREATE DATABASE attendance_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

## Project Structure
```
attendance_system/
├── manage.py
├── requirements.txt
├── attendance_system/       # Project config
│   ├── settings.py
│   └── urls.py
└── attendance_app/          # Main app
    ├── models.py            # Department, Subject, Student, Teacher, Session, Record
    ├── views.py             # All view logic
    ├── forms.py             # Django forms
    ├── urls.py              # URL routing
    ├── admin.py             # Django admin registration
    ├── management/commands/
    │   └── setup_demo.py    # Demo data loader
    └── templates/
        └── attendance_app/  # All HTML templates
```
