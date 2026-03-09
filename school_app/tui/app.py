import sys
import random
import time
import threading
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt, Confirm
from rich.live import Live
from rich.layout import Layout
from rich.text import Text
from school_app.database.db_manager import DatabaseManager
from school_app.services.school_service import SchoolService

console = Console()

class MarqueeDisplay:
    def __init__(self, text="Welcome to the Gurukul Vidya Mandir Management System", width=80):
        self.text = text
        self.width = width
        self.position = 0
        self.running = True
        
    def get_frame(self):
        # Create a scrolling effect from left to right
        display_text = " " * self.position + self.text
        if len(display_text) < self.width:
            display_text += " " * (self.width - len(display_text))
        else:
            display_text = display_text[:self.width]
        
        self.position += 1
        if self.position > self.width:
            self.position = 0
            
        return Text(display_text, style="bold yellow on blue")
    
    def get_datetime_text(self):
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")
        return Text(f"📅 {date_str}  🕐 {time_str}", style="bold white on green")


class SchoolTUI:
    def __init__(self):
        self.db = DatabaseManager()
        self.service = SchoolService(self.db)
        self.days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
        self.subjects = ["English", "Hindi", "Maths", "Science", "GK", "Sports"]
        self.marquee = MarqueeDisplay()
        
        # Subject specialization mapping - each subject gets 2 teachers (primary + backup)
        self.subject_specializations = {
            "English": [("Mr. Smith", "Mrs. Johnson")],
            "Hindi": [("Mr. Williams", "Mrs. Brown")],
            "Maths": [("Mr. Jones", "Mrs. Garcia")],
            "Science": [("Mr. Miller", "Mrs. Davis")],
            "GK": [("Mr. Rodriguez", "Mrs. Martinez")],
            "Sports": [("Mr. Wilson", "Mrs. Taylor")]
        }

    def show_header(self):
        """Display the header with marquee and datetime"""
        marquee_text = self.marquee.get_frame()
        datetime_text = self.marquee.get_datetime_text()
        
        # Create a layout with marquee on left and datetime on right
        header = Table.grid(expand=True)
        header.add_column(ratio=3)
        header.add_column(ratio=1, justify="right")
        header.add_row(marquee_text, datetime_text)
        
        console.print(Panel(header, border_style="blue"))

    def init_data(self):
        with console.status("[bold green]Initializing dummy data for Gurukul Vidya Mandir...") as status:
            # Create all teachers first
            all_teacher_names = set()
            for subject, teachers_list in self.subject_specializations.items():
                for primary, backup in teachers_list:
                    all_teacher_names.add(primary)
                    all_teacher_names.add(backup)
            
            # Add class teachers (one per class)
            class_teacher_names = ["Mr. Anderson", "Mrs. Thomas", "Mr. Jackson", "Mrs. White", 
                                   "Mr. Harris", "Mrs. Martin", "Mr. Thompson", "Mrs. Garcia",
                                   "Mr. Robinson", "Mrs. Clark"]
            for name in class_teacher_names:
                all_teacher_names.add(name)
            
            # Create teachers and store mapping
            teacher_name_to_id = {}
            for name in all_teacher_names:
                teacher = self.service.create_teacher(name)
                teacher_name_to_id[name] = teacher.id
            
            # Create Subjects and set up specializations
            subject_name_to_id = {}
            for subject_name in self.subjects:
                subject = self.service.create_subject(subject_name)
                subject_name_to_id[subject_name] = subject.id
                
                # Set up specializations for this subject
                if subject_name in self.subject_specializations:
                    for primary_name, backup_name in self.subject_specializations[subject_name]:
                        # Primary teacher
                        self.service.create_teacher_specialization(
                            teacher_name_to_id[primary_name], 
                            subject.id, 
                            is_primary=True
                        )
                        # Backup teacher
                        self.service.create_teacher_specialization(
                            teacher_name_to_id[backup_name], 
                            subject.id, 
                            is_primary=False
                        )

            # Create Classes and assign class teachers
            class_teacher_ids = [teacher_name_to_id[name] for name in class_teacher_names]
            for i in range(1, 11):
                class_name = f"Class {i}"
                class_teacher_id = class_teacher_ids[i-1] if i-1 < len(class_teacher_ids) else class_teacher_ids[0]
                class_obj = self.service.create_class(class_name, class_teacher_id)
                
                # Create 10 Students for each class
                for j in range(1, 11):
                    student_name = f"Student {i}-{j}"
                    self.service.create_student(student_name, class_obj.id)
                
                # Create Timetable for each class - each subject taught by specialist
                for day in self.days:
                    # 6 periods per day, each subject once per day
                    daily_subjects = list(self.subjects)  # All 6 subjects
                    for period in range(1, 7):
                        subject_name = daily_subjects[period - 1]
                        subject_id = subject_name_to_id[subject_name]
                        
                        # Get primary teacher for this subject
                        primary_teacher = self.service.get_primary_teacher_for_subject(subject_id)
                        teacher_id = primary_teacher.id if primary_teacher else class_teacher_id
                        
                        self.service.create_timetable_entry(class_obj.id, day, period, subject_id, teacher_id)
                        
        console.print("[bold green]Initialization complete![/bold green]")

    def display_menu(self):
        self.show_header()
        console.print("\n[bold cyan]Main Menu:[/bold cyan]")
        console.print("1. Initialize/Reset Data")
        console.print("2. View Classes")
        console.print("3. View Teachers")
        console.print("4. View Students in a Class")
        console.print("5. View Timetable for a Class")
        console.print("6. Mark Attendance (Class Teacher Only)")
        console.print("7. View Attendance")
        console.print("8. Mark Teacher Attendance")
        console.print("9. View Today's Timetable with Substitutes")
        console.print("10. Exit")
        return Prompt.ask("Select an option", choices=["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"])

    def get_teacher_for_subject_with_fallback(self, subject_id: int, date_str: str) -> int:
        """Get the teacher for a subject, using backup if primary is absent"""
        primary = self.service.get_primary_teacher_for_subject(subject_id)
        backup = self.service.get_backup_teacher_for_subject(subject_id)
        
        if primary:
            attendance = self.service.get_teacher_attendance(primary.id, date_str)
            if attendance != "Absent":
                return primary.id
        
        # Primary is absent or not found, use backup
        if backup:
            return backup.id
        
        # Fallback to primary even if absent (shouldn't happen with proper data)
        return primary.id if primary else 0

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
                table.add_column("Specializations", style="yellow")
                
                subjects = {s.id: s.name for s in self.service.get_all_subjects()}
                
                for t in teachers:
                    # Get specializations for this teacher
                    specs = []
                    for subject_id, subject_name in subjects.items():
                        specializations = self.service.get_specialization_by_subject(subject_id)
                        for spec in specializations:
                            if spec.teacher_id == t.id:
                                role = "Primary" if spec.is_primary else "Backup"
                                specs.append(f"{subject_name}({role})")
                    
                    spec_str = ", ".join(specs) if specs else "Class Teacher"
                    table.add_row(str(t.id), t.name, spec_str)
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
                # Mark teacher attendance
                teacher_id = IntPrompt.ask("Enter Teacher ID")
                teacher = self.service.get_teacher_by_id(teacher_id)
                if not teacher:
                    console.print("[red]Teacher not found.[/red]")
                    continue
                    
                date_str = Prompt.ask("Enter Date (YYYY-MM-DD)", default=datetime.now().strftime("%Y-%m-%d"))
                status = Prompt.ask(f"Mark attendance for {teacher.name}", choices=["Present", "Absent"], default="Present")
                
                self.service.mark_teacher_attendance(teacher_id, date_str, status)
                console.print(f"[bold green]{teacher.name} marked as {status} for {date_str}![/bold green]")

            elif choice == "9":
                # View today's timetable with substitutes
                class_id = IntPrompt.ask("Enter Class ID")
                date_str = Prompt.ask("Enter Date (YYYY-MM-DD)", default=datetime.now().strftime("%Y-%m-%d"))
                
                # Get day of week
                day_of_week = datetime.strptime(date_str, "%Y-%m-%d").strftime("%A")
                if day_of_week not in self.days:
                    console.print(f"[yellow]{day_of_week} is not a school day.[/yellow]")
                    continue
                
                entries = self.service.get_timetable_for_class_and_day(class_id, day_of_week)
                if not entries:
                    console.print("[red]No timetable found for this class.[/red]")
                    continue
                
                subjects = {s.id: s.name for s in self.service.get_all_subjects()}
                teachers = {t.id: t.name for t in self.service.get_all_teachers()}
                teacher_attendance = self.service.get_all_teacher_attendance_for_date(date_str)
                
                table = Table(title=f"Timetable for Class {class_id} on {date_str} ({day_of_week})")
                table.add_column("Period", style="cyan")
                table.add_column("Subject", style="magenta")
                table.add_column("Scheduled Teacher", style="yellow")
                table.add_column("Status", style="green")
                table.add_column("Substitute/Actual Teacher", style="blue")
                
                for entry in entries:
                    subject_name = subjects.get(entry.subject_id, "Unknown")
                    scheduled_teacher = teachers.get(entry.teacher_id, "Unknown")
                    
                    # Check if scheduled teacher is absent
                    is_absent = teacher_attendance.get(entry.teacher_id) == "Absent"
                    
                    if is_absent:
                        status = "[red]Absent[/red]"
                        # Get substitute teacher
                        substitute_id = self.get_teacher_for_subject_with_fallback(entry.subject_id, date_str)
                        substitute_name = teachers.get(substitute_id, "Unknown")
                        if substitute_id == entry.teacher_id:
                            substitute_name = "[red]No backup available![/red]"
                        actual_teacher = f"[bold blue]{substitute_name} (Substitute)[/bold blue]"
                    else:
                        status = "[green]Present[/green]"
                        actual_teacher = scheduled_teacher
                    
                    table.add_row(
                        str(entry.period),
                        subject_name,
                        scheduled_teacher,
                        status,
                        actual_teacher
                    )
                
                console.print(table)

            elif choice == "10":
                console.print("[bold green]Goodbye![/bold green]")
                sys.exit()
            else:
                console.print("[red]Invalid option, please try again.[/red]")

if __name__ == "__main__":
    app = SchoolTUI()
    app.run()
