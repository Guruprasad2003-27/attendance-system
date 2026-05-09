from django.contrib import admin
from .models import Department, Subject, Student, Teacher, UserProfile, AttendanceSession, AttendanceRecord, Notification

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'created_at']
    search_fields = ['name', 'code']

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'department', 'credits']
    list_filter = ['department']
    search_fields = ['name', 'code']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'department', 'phone']
    list_filter = ['role', 'department']

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['roll_number', 'user', 'department', 'semester', 'is_active']
    list_filter = ['department', 'semester', 'is_active']
    search_fields = ['roll_number', 'user__first_name', 'user__last_name']

@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ['employee_id', 'user', 'department', 'designation']
    list_filter = ['department']
    filter_horizontal = ['subjects']

@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ['subject', 'teacher', 'department', 'date', 'start_time', 'semester']
    list_filter = ['department', 'subject', 'date']
    date_hierarchy = 'date'

@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'session', 'status', 'marked_at']
    list_filter = ['status', 'subject']
    search_fields = ['student__roll_number']

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'recipient', 'is_read', 'created_at']
    list_filter = ['is_read']
