from typing import List, Optional, Tuple
from school_app.database.db_manager import DatabaseManager
from school_app.models.models import Teacher, Student, ClassRoom, Subject, TimeTableEntry, TeacherSpecialization, TeacherAttendance

class SchoolService:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    # Teacher operations
    def create_teacher(self, name: str) -> Teacher:
        query = "INSERT INTO teachers (name) VALUES (?)"
        teacher_id = self.db.get_last_row_id(query, (name,))
        return Teacher(id=teacher_id, name=name)

    def get_all_teachers(self) -> List[Teacher]:
        query = "SELECT id, name FROM teachers"
        results = self.db.fetch_all(query)
        return [Teacher(id=row[0], name=row[1]) for row in results]

    def get_teacher_by_id(self, teacher_id: int) -> Optional[Teacher]:
        query = "SELECT id, name FROM teachers WHERE id = ?"
        row = self.db.fetch_one(query, (teacher_id,))
        if row:
            return Teacher(id=row[0], name=row[1])
        return None

    # Class operations
    def create_class(self, name: str, teacher_id: Optional[int] = None) -> ClassRoom:
        query = "INSERT INTO classes (name, teacher_id) VALUES (?, ?)"
        class_id = self.db.get_last_row_id(query, (name, teacher_id))
        return ClassRoom(id=class_id, name=name, teacher_id=teacher_id)

    def get_all_classes(self) -> List[ClassRoom]:
        query = "SELECT id, name, teacher_id FROM classes"
        results = self.db.fetch_all(query)
        return [ClassRoom(id=row[0], name=row[1], teacher_id=row[2]) for row in results]

    # Student operations
    def create_student(self, name: str, class_id: int) -> Student:
        query = "INSERT INTO students (name, class_id) VALUES (?, ?)"
        student_id = self.db.get_last_row_id(query, (name, class_id))
        return Student(id=student_id, name=name, class_id=class_id)

    def get_students_by_class(self, class_id: int) -> List[Student]:
        query = "SELECT id, name, class_id FROM students WHERE class_id = ?"
        results = self.db.fetch_all(query, (class_id,))
        return [Student(id=row[0], name=row[1], class_id=row[2]) for row in results]

    # Subject operations
    def create_subject(self, name: str) -> Subject:
        # Check if exists first
        query = "SELECT id, name FROM subjects WHERE name = ?"
        existing = self.db.fetch_one(query, (name,))
        if existing:
            return Subject(id=existing[0], name=existing[1])
            
        query = "INSERT INTO subjects (name) VALUES (?)"
        subject_id = self.db.get_last_row_id(query, (name,))
        return Subject(id=subject_id, name=name)

    def get_all_subjects(self) -> List[Subject]:
        query = "SELECT id, name FROM subjects"
        results = self.db.fetch_all(query)
        return [Subject(id=row[0], name=row[1]) for row in results]

    # Teacher Specialization operations
    def create_teacher_specialization(self, teacher_id: int, subject_id: int, is_primary: bool) -> TeacherSpecialization:
        query = "INSERT OR REPLACE INTO teacher_specialization (teacher_id, subject_id, is_primary) VALUES (?, ?, ?)"
        spec_id = self.db.get_last_row_id(query, (teacher_id, subject_id, 1 if is_primary else 0))
        return TeacherSpecialization(id=spec_id, teacher_id=teacher_id, subject_id=subject_id, is_primary=is_primary)

    def get_specialization_by_subject(self, subject_id: int) -> List[TeacherSpecialization]:
        query = "SELECT id, teacher_id, subject_id, is_primary FROM teacher_specialization WHERE subject_id = ?"
        results = self.db.fetch_all(query, (subject_id,))
        return [TeacherSpecialization(id=row[0], teacher_id=row[1], subject_id=row[2], is_primary=bool(row[3])) for row in results]

    def get_primary_teachers_for_subject(self, subject_id: int) -> List[Teacher]:
        query = '''
            SELECT t.id, t.name FROM teachers t
            JOIN teacher_specialization ts ON t.id = ts.teacher_id
            WHERE ts.subject_id = ? AND ts.is_primary = 1
        '''
        results = self.db.fetch_all(query, (subject_id,))
        return [Teacher(id=row[0], name=row[1]) for row in results]

    def get_backup_teachers_for_subject(self, subject_id: int) -> List[Teacher]:
        query = '''
            SELECT t.id, t.name FROM teachers t
            JOIN teacher_specialization ts ON t.id = ts.teacher_id
            WHERE ts.subject_id = ? AND ts.is_primary = 0
        '''
        results = self.db.fetch_all(query, (subject_id,))
        return [Teacher(id=row[0], name=row[1]) for row in results]

    def get_primary_teacher_for_subject(self, subject_id: int) -> Optional[Teacher]:
        teachers = self.get_primary_teachers_for_subject(subject_id)
        return teachers[0] if teachers else None

    def get_backup_teacher_for_subject(self, subject_id: int) -> Optional[Teacher]:
        teachers = self.get_backup_teachers_for_subject(subject_id)
        return teachers[0] if teachers else None

    # Teacher Attendance operations
    def mark_teacher_attendance(self, teacher_id: int, date_str: str, status: str) -> None:
        query = "INSERT OR REPLACE INTO teacher_attendance (teacher_id, date, status) VALUES (?, ?, ?)"
        self.db.execute_query(query, (teacher_id, date_str, status))

    def get_teacher_attendance(self, teacher_id: int, date_str: str) -> Optional[str]:
        query = "SELECT status FROM teacher_attendance WHERE teacher_id = ? AND date = ?"
        row = self.db.fetch_one(query, (teacher_id, date_str))
        return row[0] if row else None

    def get_all_teacher_attendance_for_date(self, date_str: str) -> dict:
        query = "SELECT teacher_id, status FROM teacher_attendance WHERE date = ?"
        results = self.db.fetch_all(query, (date_str,))
        return {row[0]: row[1] for row in results}

    # User authentication operations
    def create_user(self, username: str, password_hash: str, role: str) -> int:
        query = "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)"
        return self.db.get_last_row_id(query, (username, password_hash, role))

    def get_user_by_username(self, username: str) -> Optional[Tuple]:
        query = "SELECT id, username, password_hash, role FROM users WHERE username = ?"
        return self.db.fetch_one(query, (username,))

    # Timetable operations
    def create_timetable_entry(self, class_id: int, day: str, period: int, subject_id: int, teacher_id: int) -> TimeTableEntry:
        query = "INSERT OR REPLACE INTO timetable (class_id, day, period, subject_id, teacher_id) VALUES (?, ?, ?, ?, ?)"
        entry_id = self.db.get_last_row_id(query, (class_id, day, period, subject_id, teacher_id))
        return TimeTableEntry(id=entry_id, class_id=class_id, day=day, period=period, subject_id=subject_id, teacher_id=teacher_id)

    def get_timetable_for_class(self, class_id: int) -> List[TimeTableEntry]:
        query = "SELECT id, class_id, day, period, subject_id, teacher_id FROM timetable WHERE class_id = ? ORDER BY day, period"
        results = self.db.fetch_all(query, (class_id,))
        return [TimeTableEntry(id=row[0], class_id=row[1], day=row[2], period=row[3], subject_id=row[4], teacher_id=row[5]) for row in results]

    def get_timetable_for_class_and_day(self, class_id: int, day: str) -> List[TimeTableEntry]:
        query = "SELECT id, class_id, day, period, subject_id, teacher_id FROM timetable WHERE class_id = ? AND day = ? ORDER BY period"
        results = self.db.fetch_all(query, (class_id, day))
        return [TimeTableEntry(id=row[0], class_id=row[1], day=row[2], period=row[3], subject_id=row[4], teacher_id=row[5]) for row in results]

    # Student Attendance operations
    def mark_attendance(self, student_id: int, date_str: str, status: str) -> None:
        query = "INSERT OR REPLACE INTO attendance (student_id, date, status) VALUES (?, ?, ?)"
        self.db.execute_query(query, (student_id, date_str, status))

    def get_attendance_for_class(self, class_id: int, date_str: str) -> dict:
        query = '''
            SELECT a.student_id, a.status 
            FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE s.class_id = ? AND a.date = ?
        '''
        results = self.db.fetch_all(query, (class_id, date_str))
        return {row[0]: row[1] for row in results}
