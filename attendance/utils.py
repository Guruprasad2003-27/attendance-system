import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from django.http import HttpResponse
from django.utils import timezone
from .models import Attendance, StudentProfile, Subject, AttendanceSession
from datetime import datetime, timedelta


def export_attendance_excel(queryset, title="Attendance Report"):
    """Export attendance records to Excel with formatting."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Attendance Report"

    # Styles
    header_fill = PatternFill(start_color="1B4F72", end_color="1B4F72", fill_type="solid")
    title_fill = PatternFill(start_color="2E86AB", end_color="2E86AB", fill_type="solid")
    present_fill = PatternFill(start_color="D5F5E3", end_color="D5F5E3", fill_type="solid")
    absent_fill = PatternFill(start_color="FADBD8", end_color="FADBD8", fill_type="solid")
    late_fill = PatternFill(start_color="FDEBD0", end_color="FDEBD0", fill_type="solid")
    excused_fill = PatternFill(start_color="EBF5FB", end_color="EBF5FB", fill_type="solid")

    header_font = Font(bold=True, color="FFFFFF", size=11)
    title_font = Font(bold=True, color="FFFFFF", size=14)
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    # Title Row
    ws.merge_cells('A1:H1')
    title_cell = ws['A1']
    title_cell.value = f"📋 {title}"
    title_cell.font = title_font
    title_cell.fill = title_fill
    title_cell.alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 30

    # Generated At
    ws.merge_cells('A2:H2')
    ws['A2'].value = f"Generated: {timezone.now().strftime('%d %B %Y, %I:%M %p')}"
    ws['A2'].alignment = Alignment(horizontal='center')
    ws.row_dimensions[2].height = 20

    # Headers
    headers = ['#', 'Roll No.', 'Student Name', 'Subject', 'Date', 'Status', 'Remarks', 'Marked At']
    ws.append([])  # empty row
    for col_num, header in enumerate(headers, 1):
        cell = ws.cell(row=4, column=col_num, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = thin_border
    ws.row_dimensions[4].height = 22

    # Data rows
    for idx, record in enumerate(queryset, 1):
        row = [
            idx,
            record.student.roll_number,
            record.student.user.get_full_name(),
            record.subject.name,
            record.date.strftime('%d-%m-%Y'),
            record.get_status_display(),
            record.remarks or '-',
            record.marked_at.strftime('%d-%m-%Y %H:%M'),
        ]
        ws.append(row)
        row_num = idx + 4

        # Color by status
        status_fills = {
            'present': present_fill,
            'absent': absent_fill,
            'late': late_fill,
            'excused': excused_fill,
        }
        fill = status_fills.get(record.status)
        for col in range(1, 9):
            cell = ws.cell(row=row_num, column=col)
            if fill:
                cell.fill = fill
            cell.border = thin_border
            cell.alignment = Alignment(horizontal='center' if col in [1, 2, 5, 6] else 'left')

    # Column widths
    col_widths = [5, 12, 25, 25, 15, 12, 25, 20]
    for i, width in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width

    # Summary Sheet
    ws2 = wb.create_sheet(title="Summary")
    ws2.column_dimensions['A'].width = 25
    ws2.column_dimensions['B'].width = 15

    ws2.merge_cells('A1:B1')
    ws2['A1'].value = "Attendance Summary"
    ws2['A1'].font = title_font
    ws2['A1'].fill = title_fill
    ws2['A1'].alignment = Alignment(horizontal='center')
    ws2.row_dimensions[1].height = 28

    total = queryset.count()
    present_count = queryset.filter(status='present').count()
    absent_count = queryset.filter(status='absent').count()
    late_count = queryset.filter(status='late').count()
    excused_count = queryset.filter(status='excused').count()
    pct = round(present_count / total * 100, 2) if total > 0 else 0

    summary_data = [
        ('Total Records', total),
        ('Present', present_count),
        ('Absent', absent_count),
        ('Late', late_count),
        ('Excused', excused_count),
        ('Attendance %', f'{pct}%'),
    ]
    for r, (label, value) in enumerate(summary_data, 3):
        ws2[f'A{r}'] = label
        ws2[f'B{r}'] = value
        ws2[f'A{r}'].font = Font(bold=True)
        ws2[f'A{r}'].border = thin_border
        ws2[f'B{r}'].border = thin_border
        ws2[f'B{r}'].alignment = Alignment(horizontal='center')

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"attendance_report_{timezone.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def export_student_report_excel(student_profile, subject=None):
    """Export individual student attendance report."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Student Report"

    header_fill = PatternFill(start_color="1B4F72", end_color="1B4F72", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin'), right=Side(style='thin'),
        top=Side(style='thin'), bottom=Side(style='thin')
    )

    # Student Info Section
    info = [
        ('Student Name', student_profile.user.get_full_name()),
        ('Roll Number', student_profile.roll_number),
        ('Department', str(student_profile.department)),
        ('Semester', str(student_profile.semester)),
        ('Report Date', timezone.now().strftime('%d %B %Y')),
    ]
    for r, (label, val) in enumerate(info, 1):
        ws[f'A{r}'] = label
        ws[f'B{r}'] = val
        ws[f'A{r}'].font = Font(bold=True)

    ws.append([])
    ws.append(['Subject', 'Total Classes', 'Present', 'Absent', 'Late', 'Attendance %', 'Status'])

    header_row = 7 + len(info) - len(info)  # calculate header row
    actual_header_row = len(info) + 2
    for col in range(1, 8):
        cell = ws.cell(row=actual_header_row, column=col)
        cell.font = header_font
        cell.fill = header_fill
        cell.border = thin_border
        cell.alignment = Alignment(horizontal='center')

    subjects = student_profile.subjects.filter(is_active=True)
    for subj in subjects:
        records = Attendance.objects.filter(student=student_profile, subject=subj)
        total = records.count()
        present = records.filter(status='present').count()
        absent = records.filter(status='absent').count()
        late = records.filter(status='late').count()
        pct = round(present / total * 100, 2) if total > 0 else 0
        status = '✅ Good' if pct >= 75 else '⚠️ Low' if pct >= 60 else '❌ Critical'
        ws.append([subj.name, total, present, absent, late, f'{pct}%', status])

    col_widths = [30, 15, 10, 10, 10, 15, 12]
    for i, w in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    filename = f"student_{student_profile.roll_number}_report.xlsx"
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    wb.save(response)
    return response


def get_attendance_stats(student_profile=None, subject=None, from_date=None, to_date=None):
    """Get attendance statistics."""
    qs = Attendance.objects.all()
    if student_profile:
        qs = qs.filter(student=student_profile)
    if subject:
        qs = qs.filter(subject=subject)
    if from_date:
        qs = qs.filter(date__gte=from_date)
    if to_date:
        qs = qs.filter(date__lte=to_date)

    total = qs.count()
    present = qs.filter(status='present').count()
    absent = qs.filter(status='absent').count()
    late = qs.filter(status='late').count()
    excused = qs.filter(status='excused').count()

    return {
        'total': total,
        'present': present,
        'absent': absent,
        'late': late,
        'excused': excused,
        'percentage': round(present / total * 100, 2) if total > 0 else 0,
    }


def get_monthly_stats(student_profile=None):
    """Get attendance stats grouped by month for charts."""
    from django.db.models import Count
    from django.db.models.functions import TruncMonth

    qs = Attendance.objects.all()
    if student_profile:
        qs = qs.filter(student=student_profile)

    monthly = qs.annotate(month=TruncMonth('date')).values('month', 'status').annotate(
        count=Count('id')
    ).order_by('month')

    result = {}
    for item in monthly:
        month_key = item['month'].strftime('%b %Y') if item['month'] else 'N/A'
        if month_key not in result:
            result[month_key] = {'present': 0, 'absent': 0, 'late': 0, 'excused': 0}
        result[month_key][item['status']] = item['count']

    return result
