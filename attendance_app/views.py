from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.contrib import messages
from django.http import HttpResponse, JsonResponse
from django.db.models import Count, Q
from django.utils import timezone
from datetime import date, timedelta
import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from .models import (Department, Subject, Student, Teacher,
                     AttendanceSession, AttendanceRecord, UserProfile, Notification)
from .forms import (LoginForm, DepartmentForm, SubjectForm, StudentForm,
                    TeacherForm, AttendanceSessionForm, AttendanceFilterForm)


# ─── Auth ────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(data=request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        messages.success(request, f'Welcome back, {user.get_full_name() or user.username}!')
        return redirect('dashboard')
    return render(request, 'attendance_app/login.html', {'form': form})


@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('login')


# ─── Dashboard ────────────────────────────────────────────────────────────────

@login_required
def dashboard(request):
    user = request.user
    role = getattr(getattr(user, 'profile', None), 'role', None)

    if role == 'student' or hasattr(user, 'student'):
        return student_dashboard(request)
    elif role == 'teacher' or hasattr(user, 'teacher'):
        return teacher_dashboard(request)
    else:
        return admin_dashboard(request)


def admin_dashboard(request):
    stats = {
        'total_students': Student.objects.filter(is_active=True).count(),
        'total_teachers': Teacher.objects.count(),
        'total_subjects': Subject.objects.count(),
        'total_departments': Department.objects.count(),
        'total_sessions': AttendanceSession.objects.count(),
        'today_sessions': AttendanceSession.objects.filter(date=date.today()).count(),
    }
    recent_sessions = AttendanceSession.objects.select_related(
        'teacher__user', 'subject', 'department'
    ).order_by('-created_at')[:8]
    low_attendance = []
    for student in Student.objects.filter(is_active=True).select_related('user', 'department')[:20]:
        pct = student.get_attendance_percentage()
        if pct < 75:
            low_attendance.append({'student': student, 'percentage': pct})
    low_attendance.sort(key=lambda x: x['percentage'])
    notifications = Notification.objects.filter(recipient=request.user, is_read=False)[:5]
    departments = Department.objects.annotate(student_count=Count('students'))
    return render(request, 'attendance_app/admin_dashboard.html', {
        'stats': stats,
        'recent_sessions': recent_sessions,
        'low_attendance': low_attendance[:5],
        'notifications': notifications,
        'departments': departments,
    })


def teacher_dashboard(request):
    teacher = get_object_or_404(Teacher, user=request.user)
    my_sessions = AttendanceSession.objects.filter(teacher=teacher).select_related('subject', 'department')
    today_sessions = my_sessions.filter(date=date.today())
    recent_sessions = my_sessions.order_by('-date')[:5]
    subject_stats = []
    for subject in teacher.subjects.all():
        sessions = my_sessions.filter(subject=subject)
        total_records = AttendanceRecord.objects.filter(session__in=sessions)
        present = total_records.filter(status__in=['present', 'late']).count()
        total = total_records.count()
        subject_stats.append({
            'subject': subject,
            'sessions': sessions.count(),
            'avg_attendance': round((present/total)*100, 1) if total else 0,
        })
    notifications = Notification.objects.filter(recipient=request.user, is_read=False)[:5]
    return render(request, 'attendance_app/teacher_dashboard.html', {
        'teacher': teacher,
        'today_sessions': today_sessions,
        'recent_sessions': recent_sessions,
        'subject_stats': subject_stats,
        'notifications': notifications,
        'total_sessions': my_sessions.count(),
    })


def student_dashboard(request):
    student = get_object_or_404(Student, user=request.user)
    records = AttendanceRecord.objects.filter(student=student).select_related('subject', 'session')
    subject_wise = {}
    for record in records:
        sid = record.subject.id
        if sid not in subject_wise:
            subject_wise[sid] = {'subject': record.subject, 'total': 0, 'present': 0, 'absent': 0, 'late': 0}
        subject_wise[sid]['total'] += 1
        subject_wise[sid][record.status] = subject_wise[sid].get(record.status, 0) + 1

    subject_stats = []
    for data in subject_wise.values():
        total = data['total']
        present = data.get('present', 0) + data.get('late', 0)
        pct = round((present/total)*100, 1) if total else 0
        subject_stats.append({**data, 'percentage': pct})

    overall_pct = student.get_attendance_percentage()
    recent_records = records.order_by('-session__date')[:10]
    notifications = Notification.objects.filter(recipient=request.user, is_read=False)[:5]
    return render(request, 'attendance_app/student_dashboard.html', {
        'student': student,
        'subject_stats': subject_stats,
        'overall_percentage': overall_pct,
        'recent_records': recent_records,
        'notifications': notifications,
        'total_classes': records.count(),
        'total_present': records.filter(status__in=['present','late']).count(),
    })


# ─── Attendance ───────────────────────────────────────────────────────────────

@login_required
def take_attendance(request):
    teacher = get_object_or_404(Teacher, user=request.user)
    if request.method == 'POST':
        form = AttendanceSessionForm(request.POST)
        if form.is_valid():
            session = form.save(commit=False)
            session.teacher = teacher
            session.save()
            students = Student.objects.filter(
                department=session.department,
                semester=session.semester,
                is_active=True
            )
            # Pre-create absent records
            for student in students:
                AttendanceRecord.objects.get_or_create(
                    session=session, student=student,
                    defaults={'subject': session.subject, 'status': 'absent'}
                )
            return redirect('mark_attendance', session_id=session.id)
    else:
        form = AttendanceSessionForm()
        form.fields['subject'].queryset = teacher.subjects.all()
        form.fields['department'].queryset = Department.objects.filter(
            id=teacher.department.id
        )
    return render(request, 'attendance_app/take_attendance.html', {'form': form, 'teacher': teacher})


@login_required
def mark_attendance(request, session_id):
    session = get_object_or_404(AttendanceSession, id=session_id)
    if not (request.user.is_superuser or 
            (hasattr(request.user, 'teacher') and session.teacher.user == request.user)):
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    records = AttendanceRecord.objects.filter(session=session).select_related('student__user')
    if request.method == 'POST':
        for record in records:
            status = request.POST.get(f'status_{record.student.id}', 'absent')
            remarks = request.POST.get(f'remarks_{record.student.id}', '')
            record.status = status
            record.remarks = remarks
            record.save()
        messages.success(request, f'Attendance saved for {session.subject.name}!')
        return redirect('session_list')
    return render(request, 'attendance_app/mark_attendance.html', {
        'session': session, 'records': records
    })


@login_required
def session_list(request):
    user = request.user
    if hasattr(user, 'teacher'):
        sessions = AttendanceSession.objects.filter(teacher=user.teacher)
    else:
        sessions = AttendanceSession.objects.all()
    sessions = sessions.select_related('teacher__user', 'subject', 'department').order_by('-date')
    return render(request, 'attendance_app/session_list.html', {'sessions': sessions})


# ─── Reports ─────────────────────────────────────────────────────────────────

@login_required
def attendance_report(request):
    form = AttendanceFilterForm(request.GET or None)
    report_data = []
    if request.GET:
        students = Student.objects.filter(is_active=True).select_related('user', 'department')
        if form.is_valid():
            dept = form.cleaned_data.get('department')
            subject = form.cleaned_data.get('subject')
            semester = form.cleaned_data.get('semester')
            date_from = form.cleaned_data.get('date_from')
            date_to = form.cleaned_data.get('date_to')
            if dept:
                students = students.filter(department=dept)
            if semester:
                students = students.filter(semester=semester)
            for student in students:
                records = student.attendance_records.all()
                if subject:
                    records = records.filter(subject=subject)
                if date_from:
                    records = records.filter(session__date__gte=date_from)
                if date_to:
                    records = records.filter(session__date__lte=date_to)
                total = records.count()
                present = records.filter(status__in=['present', 'late']).count()
                absent = records.filter(status='absent').count()
                pct = round((present/total)*100, 1) if total else 0
                report_data.append({
                    'student': student, 'total': total, 'present': present,
                    'absent': absent, 'percentage': pct,
                    'status': 'good' if pct >= 75 else 'warning' if pct >= 60 else 'danger'
                })
    return render(request, 'attendance_app/attendance_report.html', {
        'form': form, 'report_data': report_data
    })


@login_required
def export_attendance_excel(request):
    form = AttendanceFilterForm(request.GET or None)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Attendance Report"

    # Styles
    header_fill = PatternFill(start_color="1E3A5F", end_color="1E3A5F", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True, size=12)
    title_font = Font(bold=True, size=16, color="1E3A5F")
    border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    # Title
    ws.merge_cells('A1:G1')
    ws['A1'] = "Student Attendance Report"
    ws['A1'].font = title_font
    ws['A1'].alignment = Alignment(horizontal='center')
    ws.merge_cells('A2:G2')
    ws['A2'] = f"Generated: {date.today().strftime('%d %B %Y')}"
    ws['A2'].alignment = Alignment(horizontal='center')

    # Headers
    headers = ['Roll No', 'Student Name', 'Department', 'Semester', 'Total Classes', 'Present', 'Attendance %']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')
        cell.border = border

    # Data
    students = Student.objects.filter(is_active=True).select_related('user', 'department')
    dept = subject = None
    if form.is_valid():
        dept = form.cleaned_data.get('department')
        subject = form.cleaned_data.get('subject')
        semester = form.cleaned_data.get('semester')
        if dept: students = students.filter(department=dept)
        if semester: students = students.filter(semester=semester)

    row_num = 5
    for student in students:
        records = student.attendance_records.all()
        if subject: records = records.filter(subject=subject)
        total = records.count()
        present = records.filter(status__in=['present','late']).count()
        pct = round((present/total)*100, 1) if total else 0

        fill_color = "C8E6C9" if pct >= 75 else "FFF9C4" if pct >= 60 else "FFCDD2"
        row_fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")

        row_data = [student.roll_number, student.user.get_full_name(),
                    student.department.name, student.semester, total, present, f"{pct}%"]
        for col, val in enumerate(row_data, 1):
            cell = ws.cell(row=row_num, column=col, value=val)
            cell.border = border
            cell.fill = row_fill
            cell.alignment = Alignment(horizontal='center')
        row_num += 1

    # Column widths
    for col in [1,2,3,4,5,6,7]:
        ws.column_dimensions[get_column_letter(col)].width = [15,25,20,10,15,10,15][col-1]

    response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
    response['Content-Disposition'] = f'attachment; filename="attendance_report_{date.today()}.xlsx"'
    wb.save(response)
    return response


# ─── Students ─────────────────────────────────────────────────────────────────

@login_required
def student_list(request):
    students = Student.objects.filter(is_active=True).select_related('user', 'department').order_by('roll_number')
    dept_filter = request.GET.get('department')
    sem_filter = request.GET.get('semester')
    if dept_filter:
        students = students.filter(department_id=dept_filter)
    if sem_filter:
        students = students.filter(semester=sem_filter)
    departments = Department.objects.all()
    students_data = []
    for s in students:
        students_data.append({'student': s, 'percentage': s.get_attendance_percentage()})
    return render(request, 'attendance_app/student_list.html', {
        'students_data': students_data, 'departments': departments
    })


@login_required
def add_student(request):
    if not (request.user.is_superuser or getattr(getattr(request.user, 'profile', None), 'role', '') == 'admin'):
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    if request.method == 'POST':
        form = StudentForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                password=form.cleaned_data['password'] or 'student@123'
            )
            student = form.save(commit=False)
            student.user = user
            student.save()
            UserProfile.objects.create(user=user, role='student', department=student.department)
            messages.success(request, f'Student {user.get_full_name()} added successfully!')
            return redirect('student_list')
    else:
        form = StudentForm()
    return render(request, 'attendance_app/add_student.html', {'form': form})


@login_required
def student_detail(request, pk):
    student = get_object_or_404(Student, pk=pk)
    records = AttendanceRecord.objects.filter(student=student).select_related('subject', 'session')
    subject_wise = {}
    for record in records:
        sid = record.subject.id
        if sid not in subject_wise:
            subject_wise[sid] = {'subject': record.subject, 'total': 0, 'present': 0, 'late': 0, 'absent': 0}
        subject_wise[sid]['total'] += 1
        subject_wise[sid][record.status] = subject_wise[sid].get(record.status, 0) + 1
    stats = []
    for data in subject_wise.values():
        total = data['total']
        present = data.get('present', 0) + data.get('late', 0)
        stats.append({**data, 'percentage': round((present/total)*100, 1) if total else 0})
    return render(request, 'attendance_app/student_detail.html', {
        'student': student, 'stats': stats,
        'overall': student.get_attendance_percentage(),
        'recent_records': records.order_by('-session__date')[:15]
    })


# ─── Teachers ─────────────────────────────────────────────────────────────────

@login_required
def teacher_list(request):
    teachers = Teacher.objects.all().select_related('user', 'department').prefetch_related('subjects')
    return render(request, 'attendance_app/teacher_list.html', {'teachers': teachers})


@login_required
def add_teacher(request):
    if not (request.user.is_superuser or getattr(getattr(request.user, 'profile', None), 'role', '') == 'admin'):
        messages.error(request, 'Access denied.')
        return redirect('dashboard')
    if request.method == 'POST':
        form = TeacherForm(request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                username=form.cleaned_data['username'],
                email=form.cleaned_data['email'],
                first_name=form.cleaned_data['first_name'],
                last_name=form.cleaned_data['last_name'],
                password=form.cleaned_data['password'] or 'teacher@123'
            )
            teacher = form.save(commit=False)
            teacher.user = user
            teacher.save()
            form.save_m2m()
            UserProfile.objects.create(user=user, role='teacher', department=teacher.department)
            messages.success(request, f'Teacher {user.get_full_name()} added successfully!')
            return redirect('teacher_list')
    else:
        form = TeacherForm()
    return render(request, 'attendance_app/add_teacher.html', {'form': form})


# ─── Departments & Subjects ───────────────────────────────────────────────────

@login_required
def department_list(request):
    departments = Department.objects.annotate(
        student_count=Count('students'),
        teacher_count=Count('teachers'),
        subject_count=Count('subjects')
    )
    return render(request, 'attendance_app/department_list.html', {'departments': departments})


@login_required
def add_department(request):
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Department added successfully!')
        return redirect('department_list')
    return render(request, 'attendance_app/add_department.html', {'form': form})


@login_required
def subject_list(request):
    subjects = Subject.objects.select_related('department').prefetch_related('teachers')
    return render(request, 'attendance_app/subject_list.html', {'subjects': subjects})


@login_required
def add_subject(request):
    form = SubjectForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Subject added successfully!')
        return redirect('subject_list')
    return render(request, 'attendance_app/add_subject.html', {'form': form})


# ─── API (AJAX) ───────────────────────────────────────────────────────────────

@login_required
def api_mark_notifications_read(request):
    Notification.objects.filter(recipient=request.user).update(is_read=True)
    return JsonResponse({'status': 'ok'})


@login_required
def api_attendance_chart(request):
    student_id = request.GET.get('student_id')
    if student_id:
        student = get_object_or_404(Student, id=student_id)
    elif hasattr(request.user, 'student'):
        student = request.user.student
    else:
        return JsonResponse({'error': 'No student'}, status=400)
    data = {}
    for record in student.attendance_records.select_related('subject'):
        name = record.subject.name
        if name not in data:
            data[name] = {'total': 0, 'present': 0}
        data[name]['total'] += 1
        if record.status in ['present', 'late']:
            data[name]['present'] += 1
    chart_data = {
        'labels': list(data.keys()),
        'percentages': [round((v['present']/v['total'])*100,1) if v['total'] else 0 for v in data.values()]
    }
    return JsonResponse(chart_data)
