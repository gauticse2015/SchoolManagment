from typing import List, Optional
from school_app.database.db_manager import DatabaseManager
from school_app.models.models import Teacher, Student, ClassRoom, Subject, TimeTableEntry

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

    # Timetable operations
    def create_timetable_entry(self, class_id: int, day: str, period: int, subject_id: int, teacher_id: int) -> TimeTableEntry:
        query = "INSERT OR REPLACE INTO timetable (class_id, day, period, subject_id, teacher_id) VALUES (?, ?, ?, ?, ?)"
        entry_id = self.db.get_last_row_id(query, (class_id, day, period, subject_id, teacher_id))
        return TimeTableEntry(id=entry_id, class_id=class_id, day=day, period=period, subject_id=subject_id, teacher_id=teacher_id)

    def get_timetable_for_class(self, class_id: int) -> List[TimeTableEntry]:
        query = "SELECT id, class_id, day, period, subject_id, teacher_id FROM timetable WHERE class_id = ? ORDER BY day, period"
        results = self.db.fetch_all(query, (class_id,))
        return [TimeTableEntry(id=row[0], class_id=row[1], day=row[2], period=row[3], subject_id=row[4], teacher_id=row[5]) for row in results]

    # Attendance operations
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
