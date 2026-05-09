from django.urls import path
from . import views

urlpatterns = [
    # Dashboard
    path('dashboard/', views.dashboard, name='dashboard'),

    # Sessions
    path('sessions/', views.sessions_list, name='sessions_list'),
    path('sessions/create/', views.create_session, name='create_session'),
    path('sessions/<int:session_id>/', views.session_detail, name='session_detail'),
    path('sessions/<int:session_id>/mark/', views.mark_attendance, name='mark_attendance'),

    # Reports
    path('reports/', views.attendance_report, name='attendance_report'),

    # Students
    path('students/', views.student_list, name='student_list'),
    path('students/<int:pk>/', views.student_detail, name='student_detail'),
    path('students/add-profile/<int:user_id>/', views.add_student_profile, name='add_student_profile'),
    path('students/<int:pk>/edit/', views.edit_student_profile, name='edit_student_profile'),

    # Subjects
    path('subjects/', views.subject_list, name='subject_list'),
    path('subjects/add/', views.add_subject, name='add_subject'),
    path('subjects/<int:pk>/edit/', views.edit_subject, name='edit_subject'),

    # Departments
    path('departments/', views.department_list, name='department_list'),
    path('departments/add/', views.add_department, name='add_department'),

    # Leave
    path('leaves/', views.leave_requests, name='leave_requests'),
    path('leaves/apply/', views.apply_leave, name='apply_leave'),
    path('leaves/<int:pk>/review/', views.review_leave, name='review_leave'),

    # Notifications
    path('notifications/<int:pk>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('notifications/read-all/', views.mark_all_read, name='mark_all_read'),

    # API
    path('api/attendance-chart/', views.api_attendance_chart, name='api_attendance_chart'),
]
