from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),

    # Attendance
    path('attendance/take/', views.take_attendance, name='take_attendance'),
    path('attendance/mark/<int:session_id>/', views.mark_attendance, name='mark_attendance'),
    path('attendance/sessions/', views.session_list, name='session_list'),
    path('attendance/report/', views.attendance_report, name='attendance_report'),
    path('attendance/export/', views.export_attendance_excel, name='export_attendance'),

    # Students
    path('students/', views.student_list, name='student_list'),
    path('students/add/', views.add_student, name='add_student'),
    path('students/<int:pk>/', views.student_detail, name='student_detail'),

    # Teachers
    path('teachers/', views.teacher_list, name='teacher_list'),
    path('teachers/add/', views.add_teacher, name='add_teacher'),

    # Departments & Subjects
    path('departments/', views.department_list, name='department_list'),
    path('departments/add/', views.add_department, name='add_department'),
    path('subjects/', views.subject_list, name='subject_list'),
    path('subjects/add/', views.add_subject, name='add_subject'),

    # API
    path('api/notifications/read/', views.api_mark_notifications_read, name='api_notifications_read'),
    path('api/chart/attendance/', views.api_attendance_chart, name='api_attendance_chart'),
]
