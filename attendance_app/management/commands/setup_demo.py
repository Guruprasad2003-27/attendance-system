from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from attendance_app.models import Department, Subject, Student, Teacher, UserProfile, AttendanceSession, AttendanceRecord
from datetime import date, timedelta
import random


class Command(BaseCommand):
    help = 'Creates demo data for AttendX'

    def handle(self, *args, **kwargs):
        self.stdout.write('Creating demo data...')

        depts = {}
        for name, code in [('Computer Science', 'CS'), ('Electronics', 'ECE'), ('Mechanical', 'MECH')]:
            d, _ = Department.objects.get_or_create(code=code, defaults={'name': name})
            depts[code] = d

        subjects_data = [
            ('Data Structures', 'CS301', 'CS', 4), ('Algorithms', 'CS302', 'CS', 4),
            ('DBMS', 'CS303', 'CS', 3), ('Operating Systems', 'CS304', 'CS', 3),
            ('Circuit Theory', 'ECE301', 'ECE', 4), ('Digital Electronics', 'ECE302', 'ECE', 3),
        ]
        subjects = {}
        for name, code, dept, credits in subjects_data:
            s, _ = Subject.objects.get_or_create(code=code, defaults={'name': name, 'department': depts[dept], 'credits': credits})
            subjects[code] = s

        if not User.objects.filter(username='admin').exists():
            admin = User.objects.create_superuser('admin', 'admin@school.edu', 'admin@123', first_name='Admin', last_name='User')
            UserProfile.objects.create(user=admin, role='admin', department=depts['CS'])

        teachers_data = [
            ('teacher1', 'Rajesh Kumar', 'TCH001', 'CS', ['CS301','CS302']),
            ('teacher2', 'Priya Sharma', 'TCH002', 'CS', ['CS303','CS304']),
            ('teacher3', 'Venkat Rao', 'TCH003', 'ECE', ['ECE301','ECE302']),
        ]
        for uname, fullname, eid, dept, subj_codes in teachers_data:
            fn, ln = fullname.rsplit(' ', 1)
            if not User.objects.filter(username=uname).exists():
                u = User.objects.create_user(uname, f'{uname}@school.edu', 'teacher@123', first_name=fn, last_name=ln)
                t = Teacher.objects.create(user=u, employee_id=eid, department=depts[dept], designation='Assistant Professor')
                for sc in subj_codes:
                    if sc in subjects:
                        t.subjects.add(subjects[sc])
                UserProfile.objects.create(user=u, role='teacher', department=depts[dept])

        student_names = [
            'Arjun Sharma','Priya Patel','Ravi Kumar','Sneha Reddy','Karthik Raj',
            'Divya Nair','Arun Krishnan','Meera Iyer','Suresh Babu','Lakshmi Devi',
            'Vijay Anand','Pooja Singh','Rahul Gupta','Anita Rao','Sanjay Mehta',
        ]
        for i, name in enumerate(student_names, 1):
            uname = f'student{i}'
            parts = name.split()
            fn, ln = parts[0], parts[-1]
            dept = depts['CS'] if i <= 10 else depts['ECE']
            roll = f'CS2024{i:03d}' if i <= 10 else f'ECE2024{(i-10):03d}'
            sem = (i % 4) + 1
            if not User.objects.filter(username=uname).exists():
                u = User.objects.create_user(uname, f'{uname}@student.edu', 'student@123', first_name=fn, last_name=ln)
                Student.objects.create(user=u, roll_number=roll, department=dept, semester=sem, year_of_joining=2024)
                UserProfile.objects.create(user=u, role='student', department=dept)

        if Teacher.objects.exists() and Student.objects.exists():
            teacher = Teacher.objects.filter(employee_id='TCH001').first()
            subj = subjects.get('CS301')
            if teacher and subj:
                students_cs = list(Student.objects.filter(department=depts['CS'])[:8])
                for days_ago in range(15, 0, -1):
                    sess_date = date.today() - timedelta(days=days_ago)
                    if sess_date.weekday() < 5:
                        sess, created = AttendanceSession.objects.get_or_create(
                            teacher=teacher, subject=subj, date=sess_date,
                            defaults={'start_time': '09:00', 'semester': 3, 'department': depts['CS'], 'topic': f'Lecture {days_ago}'}
                        )
                        if created:
                            for student in students_cs:
                                status = random.choices(['present','absent','late'], weights=[70,20,10])[0]
                                AttendanceRecord.objects.get_or_create(
                                    session=sess, student=student,
                                    defaults={'subject': subj, 'status': status}
                                )

        self.stdout.write(self.style.SUCCESS('\nDemo setup complete!'))
        self.stdout.write('  admin / admin@123')
        self.stdout.write('  teacher1 / teacher@123')
        self.stdout.write('  student1 / student@123')
