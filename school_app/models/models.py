from dataclasses import dataclass
from typing import Optional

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
