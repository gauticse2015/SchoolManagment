import sys
import random
from school_app.database.db_manager import DatabaseManager
from school_app.services.school_service import SchoolService

class SchoolTUI:
    def __init__(self):
        self.db = DatabaseManager()
        self.service = SchoolService(self.db)
        self.days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        self.subjects = ["English", "Hindi", "Maths", "Science", "GK", "Sports"]

    def init_data(self):
        print("Initializing dummy data...")
        
        # Create Teachers
        teachers = ["Mr. Smith", "Mrs. Johnson", "Mr. Williams", "Mrs. Brown", "Mr. Jones", 
                   "Mrs. Garcia", "Mr. Miller", "Mrs. Davis", "Mr. Rodriguez", "Mrs. Martinez"]
        teacher_ids = []
        for t in teachers:
            teacher = self.service.create_teacher(t)
            teacher_ids.append(teacher.id)
            
        # Create Classes and assign teachers
        for i in range(1, 11):
            class_name = f"Class {i}"
            teacher_id = teacher_ids[i-1] if i-1 < len(teacher_ids) else None
            class_obj = self.service.create_class(class_name, teacher_id)
            
            # Create 10 Students for each class
            for j in range(1, 11):
                student_name = f"Student {i}-{j}"
                self.service.create_student(student_name, class_obj.id)
                
        # Create Subjects
        subject_ids = []
        for s in self.subjects:
            subject = self.service.create_subject(s)
            subject_ids.append(subject.id)
            
        # Create Timetable for each class
        classes = self.service.get_all_classes()
        for c in classes:
            for day in self.days:
                # 6 periods per day
                daily_subjects = random.sample(subject_ids, len(subject_ids)) # Shuffle subjects for variety
                for period in range(1, 7):
                    # Use modulo to cycle through subjects if needed, or just pick from shuffled list
                    subject_id = daily_subjects[(period-1) % len(daily_subjects)]
                    self.service.create_timetable_entry(c.id, day, period, subject_id)
                    
        print("Initialization complete!")

    def display_menu(self):
        print("\n=== School Management System ===")
        print("1. Initialize/Reset Data")
        print("2. View Classes")
        print("3. View Teachers")
        print("4. View Students in a Class")
        print("5. View Timetable for a Class")
        print("6. Exit")
        return input("Select an option: ")

    def run(self):
        while True:
            choice = self.display_menu()
            
            if choice == "1":
                self.init_data()
            elif choice == "2":
                classes = self.service.get_all_classes()
                print("\n--- Classes ---")
                for c in classes:
                    t_name = "None"
                    if c.teacher_id:
                        # In a real app we'd join or fetch, but for simple TUI we'll do a quick lookup or just show ID
                        # Let's fetch all teachers to map names for better UX
                        teachers = {t.id: t.name for t in self.service.get_all_teachers()}
                        t_name = teachers.get(c.teacher_id, "Unknown")
                    print(f"ID: {c.id}, Name: {c.name}, Class Teacher: {t_name}")
            elif choice == "3":
                teachers = self.service.get_all_teachers()
                print("\n--- Teachers ---")
                for t in teachers:
                    print(f"ID: {t.id}, Name: {t.name}")
            elif choice == "4":
                class_id = input("Enter Class ID: ")
                try:
                    students = self.service.get_students_by_class(int(class_id))
                    print(f"\n--- Students in Class {class_id} ---")
                    for s in students:
                        print(f"ID: {s.id}, Name: {s.name}")
                except ValueError:
                    print("Invalid Class ID")
            elif choice == "5":
                class_id = input("Enter Class ID: ")
                try:
                    entries = self.service.get_timetable_for_class(int(class_id))
                    subjects = {s.id: s.name for s in self.service.get_all_subjects()}
                    
                    print(f"\n--- Timetable for Class {class_id} ---")
                    # Organize by day
                    timetable = {day: {} for day in self.days}
                    for entry in entries:
                        if entry.day in timetable:
                            timetable[entry.day][entry.period] = subjects.get(entry.subject_id, "Unknown")
                            
                    for day in self.days:
                        print(f"\n{day}:")
                        for period in range(1, 7):
                            subject = timetable[day].get(period, "Free")
                            print(f"  Period {period}: {subject}")
                except ValueError:
                    print("Invalid Class ID")
            elif choice == "6":
                print("Goodbye!")
                sys.exit()
            else:
                print("Invalid option, please try again.")

if __name__ == "__main__":
    app = SchoolTUI()
    app.run()
