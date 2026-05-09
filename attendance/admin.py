from django.contrib import admin
from .models import Department, Subject, StudentProfile, AttendanceSession, Attendance, Notification, LeaveRequest


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'created_at']
    search_fields = ['name', 'code']


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'department', 'teacher', 'credits', 'is_active']
    list_filter = ['department', 'is_active']
    search_fields = ['name', 'code']


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ['roll_number', 'get_full_name', 'department', 'semester', 'batch_year', 'is_active']
    list_filter = ['department', 'semester', 'is_active']
    search_fields = ['roll_number', 'user__first_name', 'user__last_name']
    filter_horizontal = ['subjects']

    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Name'


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ['subject', 'teacher', 'date', 'start_time', 'end_time', 'is_completed']
    list_filter = ['subject', 'date', 'is_completed']
    date_hierarchy = 'date'


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'date', 'status', 'marked_at']
    list_filter = ['status', 'subject', 'date']
    search_fields = ['student__roll_number', 'student__user__first_name']
    date_hierarchy = 'date'


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ['student', 'subject', 'from_date', 'to_date', 'status', 'created_at']
    list_filter = ['status', 'subject']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'message', 'is_read', 'created_at']
    list_filter = ['is_read']
