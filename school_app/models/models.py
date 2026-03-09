from dataclasses import dataclass
from typing import Optional
from datetime import date

@dataclass
class Teacher:
    id: Optional[int]
    name: str

@dataclass
class Student:
    id: Optional[int]
    name: str
    class_id: int

@dataclass
class ClassRoom:
    id: Optional[int]
    name: str
    teacher_id: Optional[int]

@dataclass
class Subject:
    id: Optional[int]
    name: str

@dataclass
class TimeTableEntry:
    id: Optional[int]
    class_id: int
    day: str
    period: int
    subject_id: int
    teacher_id: int

@dataclass
class Attendance:
    id: Optional[int]
    student_id: int
    date: date
    status: str

@dataclass
class TeacherSpecialization:
    id: Optional[int]
    teacher_id: int
    subject_id: int
    is_primary: bool  # True = primary specialist, False = backup

@dataclass
class TeacherAttendance:
    id: Optional[int]
    teacher_id: int
    date: date
    status: str
