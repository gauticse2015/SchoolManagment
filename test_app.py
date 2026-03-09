import os
import unittest
from school_app.database.db_manager import DatabaseManager
from school_app.services.school_service import SchoolService

class TestSchoolApp(unittest.TestCase):
    def setUp(self):
        self.db_path = "test_school.db"
        self.db = DatabaseManager(self.db_path)
        self.service = SchoolService(self.db)

    def tearDown(self):
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def test_create_teacher(self):
        teacher = self.service.create_teacher("Mr. Test")
        self.assertIsNotNone(teacher.id)
        self.assertEqual(teacher.name, "Mr. Test")

    def test_create_class(self):
        teacher = self.service.create_teacher("Mr. Test")
        class_obj = self.service.create_class("Class 1", teacher.id)
        self.assertIsNotNone(class_obj.id)
        self.assertEqual(class_obj.name, "Class 1")
        self.assertEqual(class_obj.teacher_id, teacher.id)

    def test_create_student(self):
        teacher = self.service.create_teacher("Mr. Test")
        class_obj = self.service.create_class("Class 1", teacher.id)
        student = self.service.create_student("Student 1", class_obj.id)
        self.assertIsNotNone(student.id)
        self.assertEqual(student.name, "Student 1")
        self.assertEqual(student.class_id, class_obj.id)

    def test_timetable(self):
        teacher = self.service.create_teacher("Mr. Test")
        class_obj = self.service.create_class("Class 1", teacher.id)
        subject = self.service.create_subject("Maths")
        
        entry = self.service.create_timetable_entry(class_obj.id, "Monday", 1, subject.id)
        self.assertIsNotNone(entry.id)
        
        timetable = self.service.get_timetable_for_class(class_obj.id)
        self.assertEqual(len(timetable), 1)
        self.assertEqual(timetable[0].subject_id, subject.id)

if __name__ == '__main__':
    unittest.main()
