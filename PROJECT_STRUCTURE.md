# Student Attendance System - Project Structure

```
attendance_system/
├── attendance_system/          # Django project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── accounts/                   # User auth & roles
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── forms.py
│   └── admin.py
├── attendance/                 # Core attendance app
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── forms.py
│   ├── utils.py                # Excel export, report generation
│   └── admin.py
├── templates/
│   ├── base.html
│   ├── accounts/
│   │   └── login.html
│   ├── attendance/
│   │   ├── dashboard_admin.html
│   │   ├── dashboard_teacher.html
│   │   ├── dashboard_student.html
│   │   ├── mark_attendance.html
│   │   ├── attendance_report.html
│   │   └── student_list.html
├── static/
│   ├── css/style.css
│   └── js/app.js
├── requirements.txt
├── manage.py
└── README.md
```
