from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Count, Q
from django.utils import timezone
from django.core.paginator import Paginator
import json

from accounts.models import CustomUser
from accounts.decorators import admin_required, teacher_required
from .models import (
    Attendance, AttendanceSession, StudentProfile, Subject,
    Department, Notification, LeaveRequest
)
from .forms import (
    AttendanceSessionForm, AttendanceFilterForm, SubjectForm,
    DepartmentForm, StudentProfileForm, LeaveRequestForm
)
from .utils import export_attendance_excel, export_student_report_excel, get_attendance_stats, get_monthly_stats


# ─────────────────────────── DASHBOARD ───────────────────────────

@login_required
def dashboard(request):
    user = request.user
    if user.role == 'admin':
        return admin_dashboard(request)
    elif user.role == 'teacher':
        return teacher_dashboard(request)
    else:
        return student_dashboard(request)


def admin_dashboard(request):
    total_students = StudentProfile.objects.filter(is_active=True).count()
    total_teachers = CustomUser.objects.filter(role='teacher').count()
    total_subjects = Subject.objects.filter(is_active=True).count()
    total_departments = Department.objects.count()
    today = timezone.now().date()
    today_sessions = AttendanceSession.objects.filter(date=today)
    recent_sessions = AttendanceSession.objects.order_by('-created_at')[:10]
    low_attendance = []
    for student in StudentProfile.objects.filter(is_active=True):
        pct = student.get_attendance_percentage()
        if pct < 75 and Attendance.objects.filter(student=student).exists():
            low_attendance.append({'student': student, 'percentage': pct})
    low_attendance = sorted(low_attendance, key=lambda x: x['percentage'])[:10]
    notifications = Notification.objects.filter(recipient=request.user, is_read=False)[:5]

    context = {
        'total_students': total_students,
        'total_teachers': total_teachers,
        'total_subjects': total_subjects,
        'total_departments': total_departments,
        'today_sessions': today_sessions,
        'recent_sessions': recent_sessions,
        'low_attendance': low_attendance,
        'notifications': notifications,
        'today': today,
    }
    return render(request, 'attendance/dashboard_admin.html', context)


def teacher_dashboard(request):
    teacher = request.user
    subjects = Subject.objects.filter(teacher=teacher, is_active=True)
    today = timezone.now().date()
    today_sessions = AttendanceSession.objects.filter(teacher=teacher, date=today)
    recent_sessions = AttendanceSession.objects.filter(teacher=teacher).order_by('-created_at')[:8]
    pending_leaves = LeaveRequest.objects.filter(
        subject__teacher=teacher, status='pending'
    ).count()
    total_sessions = AttendanceSession.objects.filter(teacher=teacher).count()
    notifications = Notification.objects.filter(recipient=teacher, is_read=False)[:5]

    context = {
        'subjects': subjects,
        'today_sessions': today_sessions,
        'recent_sessions': recent_sessions,
        'pending_leaves': pending_leaves,
        'total_sessions': total_sessions,
        'notifications': notifications,
        'today': today,
    }
    return render(request, 'attendance/dashboard_teacher.html', context)


def student_dashboard(request):
    try:
        profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        messages.warning(request, 'Your student profile is not set up yet. Please contact admin.')
        return render(request, 'attendance/dashboard_student.html', {})

    subjects = profile.subjects.filter(is_active=True)
    subject_stats = []
    for subj in subjects:
        stats = get_attendance_stats(student_profile=profile, subject=subj)
        stats['subject'] = subj
        stats['status'] = (
            'good' if stats['percentage'] >= 75
            else 'warning' if stats['percentage'] >= 60
            else 'danger'
        )
        subject_stats.append(stats)

    overall = get_attendance_stats(student_profile=profile)
    recent_records = Attendance.objects.filter(student=profile).order_by('-date')[:15]
    notifications = Notification.objects.filter(recipient=request.user, is_read=False)[:5]
    leave_requests = LeaveRequest.objects.filter(student=profile).order_by('-created_at')[:5]
    monthly_stats = get_monthly_stats(profile)

    context = {
        'profile': profile,
        'subject_stats': subject_stats,
        'overall': overall,
        'recent_records': recent_records,
        'notifications': notifications,
        'leave_requests': leave_requests,
        'monthly_stats': json.dumps(monthly_stats),
    }
    return render(request, 'attendance/dashboard_student.html', context)


# ─────────────────────────── ATTENDANCE MARKING ───────────────────────────

@login_required
@teacher_required
def create_session(request):
    form = AttendanceSessionForm(request.POST or None, teacher=request.user)
    if request.method == 'POST' and form.is_valid():
        session = form.save(commit=False)
        session.teacher = request.user
        session.save()
        messages.success(request, 'Session created! Now mark attendance.')
        return redirect('mark_attendance', session_id=session.id)
    return render(request, 'attendance/create_session.html', {'form': form})


@login_required
@teacher_required
def mark_attendance(request, session_id):
    session = get_object_or_404(AttendanceSession, id=session_id)
    if session.teacher != request.user and not request.user.is_admin():
        messages.error(request, 'You do not have permission to mark this session.')
        return redirect('dashboard')

    students = session.subject.enrolled_students.filter(is_active=True).order_by('roll_number')
    existing_records = {
        r.student_id: r for r in Attendance.objects.filter(session=session)
    }

    if request.method == 'POST':
        for student in students:
            status = request.POST.get(f'status_{student.id}', 'absent')
            remarks = request.POST.get(f'remarks_{student.id}', '')
            record, created = Attendance.objects.update_or_create(
                session=session, student=student,
                defaults={
                    'subject': session.subject,
                    'date': session.date,
                    'status': status,
                    'remarks': remarks,
                }
            )
            # Notify student if absent/late
            if status in ['absent', 'late']:
                Notification.objects.create(
                    recipient=student.user,
                    message=f"You were marked {status} for {session.subject.name} on {session.date}."
                )

        session.is_completed = True
        session.save()
        messages.success(request, f'Attendance marked for {students.count()} students!')
        return redirect('session_detail', session_id=session.id)

    students_with_records = [
        {'student': s, 'record': existing_records.get(s.id)} for s in students
    ]
    context = {
        'session': session,
        'students_with_records': students_with_records,
        'status_choices': Attendance.STATUS_CHOICES,
    }
    return render(request, 'attendance/mark_attendance.html', context)


@login_required
@teacher_required
def session_detail(request, session_id):
    session = get_object_or_404(AttendanceSession, id=session_id)
    records = session.attendance_records.select_related('student__user').order_by('student__roll_number')
    summary = session.get_attendance_summary()
    return render(request, 'attendance/session_detail.html', {
        'session': session, 'records': records, 'summary': summary
    })


@login_required
def sessions_list(request):
    if request.user.role == 'teacher':
        sessions = AttendanceSession.objects.filter(teacher=request.user)
    elif request.user.role == 'admin':
        sessions = AttendanceSession.objects.all()
    else:
        return redirect('dashboard')

    sessions = sessions.select_related('subject', 'teacher').order_by('-date')
    paginator = Paginator(sessions, 15)
    page = request.GET.get('page')
    sessions_page = paginator.get_page(page)
    return render(request, 'attendance/sessions_list.html', {'sessions': sessions_page})


# ─────────────────────────── REPORTS ───────────────────────────

@login_required
def attendance_report(request):
    form = AttendanceFilterForm(request.GET or None)
    records = Attendance.objects.select_related('student__user', 'subject', 'session').order_by('-date')

    if request.user.role == 'teacher':
        records = records.filter(subject__teacher=request.user)
    elif request.user.role == 'student':
        try:
            profile = request.user.student_profile
            records = records.filter(student=profile)
        except StudentProfile.DoesNotExist:
            records = Attendance.objects.none()

    if form.is_valid():
        if form.cleaned_data.get('subject'):
            records = records.filter(subject=form.cleaned_data['subject'])
        if form.cleaned_data.get('department'):
            records = records.filter(student__department=form.cleaned_data['department'])
        if form.cleaned_data.get('from_date'):
            records = records.filter(date__gte=form.cleaned_data['from_date'])
        if form.cleaned_data.get('to_date'):
            records = records.filter(date__lte=form.cleaned_data['to_date'])
        if form.cleaned_data.get('status'):
            records = records.filter(status=form.cleaned_data['status'])

    # Export
    if request.GET.get('export') == 'excel':
        return export_attendance_excel(records, "Attendance Report")

    paginator = Paginator(records, 20)
    page = request.GET.get('page')
    records_page = paginator.get_page(page)
    stats = get_attendance_stats()

    context = {
        'form': form,
        'records': records_page,
        'total_records': records.count(),
        'stats': stats,
    }
    return render(request, 'attendance/attendance_report.html', context)


# ─────────────────────────── STUDENT MANAGEMENT ───────────────────────────

@login_required
@admin_required
def student_list(request):
    students = StudentProfile.objects.select_related('user', 'department').filter(is_active=True)
    dept_filter = request.GET.get('department')
    search = request.GET.get('search', '')
    if dept_filter:
        students = students.filter(department_id=dept_filter)
    if search:
        students = students.filter(
            Q(user__first_name__icontains=search) |
            Q(user__last_name__icontains=search) |
            Q(roll_number__icontains=search)
        )
    departments = Department.objects.all()
    paginator = Paginator(students, 20)
    page = request.GET.get('page')
    students_page = paginator.get_page(page)
    context = {
        'students': students_page,
        'departments': departments,
        'search': search,
        'dept_filter': dept_filter,
    }
    return render(request, 'attendance/student_list.html', context)


@login_required
@admin_required
def student_detail(request, pk):
    student = get_object_or_404(StudentProfile, pk=pk)
    subject_stats = []
    for subj in student.subjects.filter(is_active=True):
        stats = get_attendance_stats(student_profile=student, subject=subj)
        stats['subject'] = subj
        subject_stats.append(stats)
    overall = get_attendance_stats(student_profile=student)
    recent_records = Attendance.objects.filter(student=student).order_by('-date')[:20]
    if request.GET.get('export') == 'excel':
        return export_student_report_excel(student)
    context = {
        'student': student,
        'subject_stats': subject_stats,
        'overall': overall,
        'recent_records': recent_records,
    }
    return render(request, 'attendance/student_detail.html', context)


@login_required
@admin_required
def add_student_profile(request, user_id):
    user = get_object_or_404(CustomUser, pk=user_id, role='student')
    form = StudentProfileForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        profile = form.save(commit=False)
        profile.user = user
        profile.save()
        form.save_m2m()
        messages.success(request, f'Student profile created for {user.get_full_name()}!')
        return redirect('student_list')
    return render(request, 'attendance/student_form.html', {'form': form, 'student_user': user})


@login_required
@admin_required
def edit_student_profile(request, pk):
    profile = get_object_or_404(StudentProfile, pk=pk)
    form = StudentProfileForm(request.POST or None, instance=profile)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Student profile updated!')
        return redirect('student_detail', pk=pk)
    return render(request, 'attendance/student_form.html', {'form': form, 'profile': profile})


# ─────────────────────────── SUBJECTS & DEPARTMENTS ───────────────────────────

@login_required
@admin_required
def subject_list(request):
    subjects = Subject.objects.select_related('department', 'teacher').all()
    return render(request, 'attendance/subject_list.html', {'subjects': subjects})


@login_required
@admin_required
def add_subject(request):
    form = SubjectForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Subject added!')
        return redirect('subject_list')
    return render(request, 'attendance/subject_form.html', {'form': form, 'title': 'Add Subject'})


@login_required
@admin_required
def edit_subject(request, pk):
    subject = get_object_or_404(Subject, pk=pk)
    form = SubjectForm(request.POST or None, instance=subject)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Subject updated!')
        return redirect('subject_list')
    return render(request, 'attendance/subject_form.html', {'form': form, 'title': 'Edit Subject'})


@login_required
@admin_required
def department_list(request):
    departments = Department.objects.annotate(
        student_count=Count('students'), subject_count=Count('subjects')
    )
    return render(request, 'attendance/department_list.html', {'departments': departments})


@login_required
@admin_required
def add_department(request):
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Department added!')
        return redirect('department_list')
    return render(request, 'attendance/department_form.html', {'form': form})


# ─────────────────────────── LEAVE REQUESTS ───────────────────────────

@login_required
def leave_requests(request):
    user = request.user
    if user.role == 'student':
        try:
            profile = user.student_profile
            leaves = LeaveRequest.objects.filter(student=profile).order_by('-created_at')
        except StudentProfile.DoesNotExist:
            leaves = LeaveRequest.objects.none()
    elif user.role == 'teacher':
        leaves = LeaveRequest.objects.filter(subject__teacher=user).order_by('-created_at')
    else:
        leaves = LeaveRequest.objects.all().order_by('-created_at')
    return render(request, 'attendance/leave_requests.html', {'leaves': leaves})


@login_required
def apply_leave(request):
    try:
        profile = request.user.student_profile
    except StudentProfile.DoesNotExist:
        messages.error(request, 'Student profile not found.')
        return redirect('dashboard')
    form = LeaveRequestForm(request.POST or None, student=profile)
    if request.method == 'POST' and form.is_valid():
        leave = form.save(commit=False)
        leave.student = profile
        leave.save()
        messages.success(request, 'Leave request submitted!')
        return redirect('leave_requests')
    return render(request, 'attendance/apply_leave.html', {'form': form})


@login_required
@teacher_required
def review_leave(request, pk):
    leave = get_object_or_404(LeaveRequest, pk=pk)
    if request.method == 'POST':
        action = request.POST.get('action')
        if action in ['approved', 'rejected']:
            leave.status = action
            leave.reviewed_by = request.user
            leave.reviewed_at = timezone.now()
            leave.save()
            Notification.objects.create(
                recipient=leave.student.user,
                message=f"Your leave request for {leave.subject.name} ({leave.from_date} to {leave.to_date}) has been {action}."
            )
            messages.success(request, f'Leave request {action}.')
    return redirect('leave_requests')


# ─────────────────────────── NOTIFICATIONS ───────────────────────────

@login_required
def mark_notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, recipient=request.user)
    notif.is_read = True
    notif.save()
    return JsonResponse({'status': 'ok'})


@login_required
def mark_all_read(request):
    Notification.objects.filter(recipient=request.user, is_read=False).update(is_read=True)
    return JsonResponse({'status': 'ok'})


# ─────────────────────────── API ENDPOINTS ───────────────────────────

@login_required
def api_attendance_chart(request):
    """Return JSON data for attendance charts."""
    user = request.user
    if user.role == 'student':
        try:
            profile = user.student_profile
        except StudentProfile.DoesNotExist:
            return JsonResponse({'error': 'Profile not found'}, status=404)
        stats = get_monthly_stats(profile)
    else:
        stats = get_monthly_stats()
    return JsonResponse(stats)
