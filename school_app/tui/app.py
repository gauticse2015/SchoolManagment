import sys
import random
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt, Confirm
from school_app.database.db_manager import DatabaseManager
from school_app.services.school_service import SchoolService

console = Console()

class SchoolTUI:
    def __init__(self):
        self.db = DatabaseManager()
        self.service = SchoolService(self.db)
        self.days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        self.subjects = ["English", "Hindi", "Maths", "Science", "GK", "Sports"]

    def init_data(self):
        with console.status("[bold green]Initializing dummy data for Gurukul Vidya Mandir...") as status:
            # Create Teachers
            teachers = ["Mr. Smith", "Mrs. Johnson", "Mr. Williams", "Mrs. Brown", "Mr. Jones", 
                       "Mrs. Garcia", "Mr. Miller", "Mrs. Davis", "Mr. Rodriguez", "Mrs. Martinez",
                       "Mr. Wilson", "Mrs. Taylor", "Mr. Anderson", "Mrs. Thomas", "Mr. Jackson"]
            teacher_ids = []
            for t in teachers:
                teacher = self.service.create_teacher(t)
                teacher_ids.append(teacher.id)
                
            # Create Subjects
            subject_ids = []
            for s in self.subjects:
                subject = self.service.create_subject(s)
                subject_ids.append(subject.id)

            # Create Classes and assign teachers
            for i in range(1, 11):
                class_name = f"Class {i}"
                # Assign a class teacher
                class_teacher_id = teacher_ids[i-1] if i-1 < len(teacher_ids) else teacher_ids[0]
                class_obj = self.service.create_class(class_name, class_teacher_id)
                
                # Create 10 Students for each class
                for j in range(1, 11):
                    student_name = f"Student {i}-{j}"
                    self.service.create_student(student_name, class_obj.id)
                
                # Create Timetable for each class
                for day in self.days:
                    # 6 periods per day
                    daily_subjects = random.sample(subject_ids, len(subject_ids)) # Shuffle subjects for variety
                    for period in range(1, 7):
                        subject_id = daily_subjects[(period-1) % len(daily_subjects)]
                        # Assign a random teacher for the subject, avoiding class teacher if possible for variety
                        subject_teacher_id = random.choice(teacher_ids)
                        self.service.create_timetable_entry(class_obj.id, day, period, subject_id, subject_teacher_id)
                        
        console.print("[bold green]Initialization complete![/bold green]")

    def display_menu(self):
        console.print(Panel.fit("[bold blue]Gurukul Vidya Mandir Management System[/bold blue]", border_style="blue"))
        console.print("1. Initialize/Reset Data")
        console.print("2. View Classes")
        console.print("3. View Teachers")
        console.print("4. View Students in a Class")
        console.print("5. View Timetable for a Class")
        console.print("6. Mark Attendance (Class Teacher Only)")
        console.print("7. View Attendance")
        console.print("8. Exit")
        return Prompt.ask("Select an option", choices=["1", "2", "3", "4", "5", "6", "7", "8"])

    def run(self):
        while True:
            choice = self.display_menu()
            
            if choice == "1":
                self.init_data()
            elif choice == "2":
                classes = self.service.get_all_classes()
                table = Table(title="Classes")
                table.add_column("ID", style="cyan")
                table.add_column("Name", style="magenta")
                table.add_column("Class Teacher", style="green")
                
                teachers = {t.id: t.name for t in self.service.get_all_teachers()}
                for c in classes:
                    t_name = teachers.get(c.teacher_id, "Unknown") if c.teacher_id else "None"
                    table.add_row(str(c.id), c.name, t_name)
                console.print(table)
                
            elif choice == "3":
                teachers = self.service.get_all_teachers()
                table = Table(title="Teachers")
                table.add_column("ID", style="cyan")
                table.add_column("Name", style="green")
                for t in teachers:
                    table.add_row(str(t.id), t.name)
                console.print(table)
                
            elif choice == "4":
                class_id = IntPrompt.ask("Enter Class ID")
                students = self.service.get_students_by_class(class_id)
                if not students:
                    console.print("[red]No students found for this class or class does not exist.[/red]")
                    continue
                    
                table = Table(title=f"Students in Class {class_id}")
                table.add_column("ID", style="cyan")
                table.add_column("Name", style="yellow")
                for s in students:
                    table.add_row(str(s.id), s.name)
                console.print(table)
                
            elif choice == "5":
                class_id = IntPrompt.ask("Enter Class ID")
                entries = self.service.get_timetable_for_class(class_id)
                if not entries:
                    console.print("[red]No timetable found for this class.[/red]")
                    continue
                    
                subjects = {s.id: s.name for s in self.service.get_all_subjects()}
                teachers = {t.id: t.name for t in self.service.get_all_teachers()}
                
                table = Table(title=f"Timetable for Class {class_id}")
                table.add_column("Day", style="cyan")
                for i in range(1, 7):
                    table.add_column(f"Period {i}", style="magenta")
                
                timetable = {day: {} for day in self.days}
                for entry in entries:
                    if entry.day in timetable:
                        subj_name = subjects.get(entry.subject_id, "Unknown")
                        teach_name = teachers.get(entry.teacher_id, "Unknown")
                        timetable[entry.day][entry.period] = f"{subj_name}\n({teach_name})"
                        
                for day in self.days:
                    row = [day]
                    for period in range(1, 7):
                        row.append(timetable[day].get(period, "Free"))
                    table.add_row(*row)
                console.print(table)

            elif choice == "6":
                class_id = IntPrompt.ask("Enter Class ID")
                teacher_id = IntPrompt.ask("Enter your Teacher ID")
                
                # Check if this teacher is the class teacher
                classes = self.service.get_all_classes()
                class_obj = next((c for c in classes if c.id == class_id), None)
                
                if not class_obj:
                    console.print("[red]Class not found.[/red]")
                    continue
                    
                if class_obj.teacher_id != teacher_id:
                    console.print("[bold red]Error: Only the designated class teacher can mark attendance for this class.[/bold red]")
                    continue
                
                students = self.service.get_students_by_class(class_id)
                if not students:
                    console.print("[red]No students found for this class.[/red]")
                    continue
                
                date_str = datetime.now().strftime("%Y-%m-%d")
                console.print(f"[bold]Marking attendance for Class {class_id} on {date_str}[/bold]")
                
                for student in students:
                    status = Prompt.ask(f"Student: {student.name} (P/A)", choices=["P", "A"], default="P")
                    self.service.mark_attendance(student.id, date_str, "Present" if status == "P" else "Absent")
                
                console.print("[bold green]Attendance marked successfully![/bold green]")

            elif choice == "7":
                class_id = IntPrompt.ask("Enter Class ID")
                date_str = Prompt.ask("Enter Date (YYYY-MM-DD)", default=datetime.now().strftime("%Y-%m-%d"))
                
                attendance = self.service.get_attendance_for_class(class_id, date_str)
                if not attendance:
                    console.print(f"[yellow]No attendance records found for Class {class_id} on {date_str}.[/yellow]")
                    continue
                    
                students = self.service.get_students_by_class(class_id)
                
                table = Table(title=f"Attendance for Class {class_id} on {date_str}")
                table.add_column("Student ID", style="cyan")
                table.add_column("Name", style="yellow")
                table.add_column("Status", style="green")
                
                for student in students:
                    status = attendance.get(student.id, "Not Marked")
                    color = "green" if status == "Present" else "red" if status == "Absent" else "yellow"
                    table.add_row(str(student.id), student.name, f"[{color}]{status}[/{color}]")
                    
                console.print(table)

            elif choice == "8":
                console.print("[bold green]Goodbye![/bold green]")
                sys.exit()
            else:
                console.print("[red]Invalid option, please try again.[/red]")

if __name__ == "__main__":
    app = SchoolTUI()
    app.run()
