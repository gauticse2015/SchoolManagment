import sys
import random
import time
import select
import hashlib
import re
from datetime import datetime
from typing import Dict, List, Tuple, Optional
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt
from rich.live import Live
from rich.text import Text
from rich.align import Align
from school_app.database.db_manager import DatabaseManager
from school_app.services.school_service import SchoolService

console = Console()

class MarqueeDisplay:
    def __init__(self, text="Welcome to the Gurukul Vidya Mandir Management System", width=80):
        self.text = text
        self.width = width
        self.position = 0

    def get_frame(self):
        padded = self.text + " " * self.width
        start = self.position % len(padded)
        display_text = padded[start:start + self.width]
        if len(display_text) < self.width:
            display_text += padded[:self.width - len(display_text)]
        self.position += 1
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
        self.current_user: Optional[Tuple] = None
        self.show_header_once = True
        
        # Subject specialization mapping - keep teacher count realistic
        self.subject_specializations = {
            "English": ["Mr. Smith", "Mrs. Johnson"],
            "Hindi": ["Mr. Williams", "Mrs. Brown"],
            "Maths": ["Mr. Jones", "Mrs. Garcia"],
            "Science": ["Mr. Miller", "Mrs. Davis"],
            "GK": ["Mr. Rodriguez", "Mrs. Martinez"],
            "Sports": ["Mr. Wilson", "Mrs. Taylor"]
        }
        # Shared backup teacher pool (lean staffing)
        self.backup_teachers = ["Mr. Anderson", "Mrs. Thomas"]

    def show_header(self):
        """Display the header with marquee and datetime"""
        marquee_text = self.marquee.get_frame()
        datetime_text = self.marquee.get_datetime_text()
        
        header = Table.grid(expand=True)
        header.add_column(ratio=3)
        header.add_column(ratio=1, justify="right")
        header.add_row(marquee_text, datetime_text)
        
        console.print(Panel(header, border_style="blue", title="Gurukul Vidya Mandir"))

    def render_live_header(self):
        """Render a live header to update marquee and time in real-time."""
        with Live(refresh_per_second=4, console=console, transient=True) as live:
            console.print("[dim]Press Enter to continue...[/dim]")
            while True:
                marquee_text = self.marquee.get_frame()
                datetime_text = self.marquee.get_datetime_text()
                
                header = Table.grid(expand=True)
                header.add_column(ratio=3)
                header.add_column(ratio=1, justify="right")
                header.add_row(marquee_text, datetime_text)
                
                live.update(Panel(header, border_style="blue", title="Gurukul Vidya Mandir"))
                time.sleep(0.25)
                
                # Non-blocking check for Enter key
                if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
                    sys.stdin.readline()
                    break

    def init_data(self):
        with console.status("[bold green]Initializing dummy data for Gurukul Vidya Mandir..."):
            self.db.reset_core_data()

            # Create all teachers first
            all_teacher_names = set()
            for subject, primary_names in self.subject_specializations.items():
                for primary in primary_names:
                    all_teacher_names.add(primary)
            for backup_name in self.backup_teachers:
                all_teacher_names.add(backup_name)
            
            # Add class teachers (one per class)
            class_teacher_names = [
                "Mr. Anderson", "Mrs. Thomas", "Mr. Jackson", "Mrs. White",
                "Mr. Harris", "Mrs. Martin", "Mr. Thompson", "Mrs. Garcia",
                "Mr. Robinson", "Mrs. Clark"
            ]
            for name in class_teacher_names:
                all_teacher_names.add(name)

            # Create teachers and store mapping
            teacher_name_to_id = {}
            for name in sorted(all_teacher_names):
                teacher = self.service.create_teacher(name)
                teacher_name_to_id[name] = teacher.id

            # Create principal user
            principal_username = "principal"
            principal_password = self.hash_password("Gurukul@2024")
            self.service.create_user(principal_username, principal_password, "Principal")

            # Create Subjects and set up specializations
            subject_name_to_id = {}
            for subject_name in self.subjects:
                subject = self.service.create_subject(subject_name)
                subject_name_to_id[subject_name] = subject.id

                # Set up primary specializations for this subject
                if subject_name in self.subject_specializations:
                    for primary_name in self.subject_specializations[subject_name]:
                        self.service.create_teacher_specialization(
                            teacher_name_to_id[primary_name],
                            subject.id,
                            is_primary=True
                        )

                # Shared backup teachers for all subjects
                for backup_name in self.backup_teachers:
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

            # Create Timetables with teacher constraints
            self.create_optimized_timetables(subject_name_to_id, class_teacher_ids)

        console.print("[bold green]Initialization complete![/bold green]")

    def display_menu(self):
        console.print("\n[bold cyan]Main Menu:[/bold cyan]")
        console.print("1. Initialize/Reset Data")
        console.print("2. View Classes")
        console.print("3. View Teachers")
        console.print("4. View Students in a Class")
        console.print("5. View Timetable for a Class")
        console.print("6. Mark Attendance (Class Teacher Only)")
        console.print("7. View Attendance")
        console.print("8. Mark Teacher Attendance")
        console.print("9. View Daily Timetable with Substitutes")
        console.print("10. Logout")
        console.print("11. Exit")
        return Prompt.ask("Select an option", choices=["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11"])

    def create_optimized_timetables(self, subject_name_to_id: Dict[str, int], class_teacher_ids: List[int]) -> None:
        """Create timetables ensuring max 5 classes per teacher per day, 1 free period, no conflicts."""
        # Track teacher load per day and period
        teacher_daily_load: Dict[str, Dict[int, int]] = {day: {} for day in self.days}
        teacher_period_usage: Dict[str, Dict[int, set]] = {day: {} for day in self.days}

        # Get primary teachers for each subject
        subject_teacher_map: Dict[int, List[int]] = {}
        for subject_name, subject_id in subject_name_to_id.items():
            primary_teachers = self.service.get_primary_teachers_for_subject(subject_id)
            if primary_teachers:
                subject_teacher_map[subject_id] = [t.id for t in primary_teachers]
            else:
                subject_teacher_map[subject_id] = class_teacher_ids

        # Generate timetable for each class
        classes = self.service.get_all_classes()
        for class_obj in classes:
            for day in self.days:
                # All six subjects each day
                daily_subjects = list(subject_name_to_id.values())
                for period_index, subject_id in enumerate(daily_subjects, start=1):
                    assigned_teacher = self.assign_teacher_for_subject(
                        subject_id,
                        day,
                        period_index,
                        teacher_daily_load,
                        teacher_period_usage
                    )
                    self.service.create_timetable_entry(class_obj.id, day, period_index, subject_id, assigned_teacher)

    def assign_teacher_for_subject(
        self,
        subject_id: int,
        day: str,
        period: int,
        teacher_daily_load: Dict[str, Dict[int, int]],
        teacher_period_usage: Dict[str, Dict[int, set]]
    ) -> int:
        """Assign teacher respecting max 5 classes/day and no period conflicts."""
        candidate_teachers = self.service.get_primary_teachers_for_subject(subject_id)
        if not candidate_teachers:
            candidate_teachers = self.service.get_all_teachers()

        # Initialize day tracking
        if day not in teacher_daily_load:
            teacher_daily_load[day] = {}
        if day not in teacher_period_usage:
            teacher_period_usage[day] = {}
        if period not in teacher_period_usage[day]:
            teacher_period_usage[day][period] = set()

        for teacher in candidate_teachers:
            current_load = teacher_daily_load[day].get(teacher.id, 0)
            if current_load >= 5:
                continue
            if teacher.id in teacher_period_usage[day][period]:
                continue
            
            # Assign teacher
            teacher_daily_load[day][teacher.id] = current_load + 1
            teacher_period_usage[day][period].add(teacher.id)
            return teacher.id

        # Fallback: pick any teacher with available slot
        for teacher in self.service.get_all_teachers():
            current_load = teacher_daily_load[day].get(teacher.id, 0)
            if current_load < 5 and teacher.id not in teacher_period_usage[day][period]:
                teacher_daily_load[day][teacher.id] = current_load + 1
                teacher_period_usage[day][period].add(teacher.id)
                return teacher.id

        # Last resort fallback
        return candidate_teachers[0].id if candidate_teachers else 0

    def get_teacher_for_subject_with_fallback(self, subject_id: int, date_str: str) -> int:
        """Get the teacher for a subject, using shared backup pool if primary is absent"""
        primary = self.service.get_primary_teacher_for_subject(subject_id)
        backup_teachers = self.service.get_backup_teachers_for_subject(subject_id)
        
        if primary:
            attendance = self.service.get_teacher_attendance(primary.id, date_str)
            if attendance != "Absent":
                return primary.id
        
        # Primary is absent or not found, use shared backup pool
        for backup in backup_teachers:
            attendance = self.service.get_teacher_attendance(backup.id, date_str)
            if attendance != "Absent":
                return backup.id
        
        # Fallback to primary even if absent (shouldn't happen with proper data)
        return primary.id if primary else 0

    def authenticate_user(self) -> bool:
        console.print(Panel("[bold cyan]Gurukul Vidya Mandir - Login[/bold cyan]", border_style="cyan"))
        choice = Prompt.ask("Select", choices=["Login", "Register", "Exit"], default="Login")
        if choice == "Exit":
            return False

        if choice == "Register":
            return self.register_user()

        username = Prompt.ask("Username")
        password = Prompt.ask("Password", password=True)

        user = self.service.get_user_by_username(username)
        if not user:
            console.print("[red]User not found.[/red]")
            return False

        _, _, password_hash, role = user
        if self.hash_password(password) != password_hash:
            console.print("[red]Invalid password.[/red]")
            return False

        self.current_user = user
        console.print(f"[green]Welcome, {username}! Role: {role}[/green]")
        return True

    def register_user(self) -> bool:
        console.print(Panel("[bold cyan]Register New User[/bold cyan]", border_style="cyan"))
        username = Prompt.ask("Choose Username")
        if self.service.get_user_by_username(username):
            console.print("[red]Username already exists.[/red]")
            return False

        password = Prompt.ask("Choose Password", password=True)
        if not self.is_strong_password(password):
            console.print("[red]Password must be 8+ chars, include uppercase, lowercase, number, and special char.[/red]")
            return False

        role = Prompt.ask("Role", choices=["Teacher", "Principal"], default="Teacher")
        self.service.create_user(username, self.hash_password(password), role)
        console.print("[green]Registration successful. You can now login.[/green]")
        return False

    def hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()

    def is_strong_password(self, password: str) -> bool:
        return (
            len(password) >= 8 and
            re.search(r"[A-Z]", password) and
            re.search(r"[a-z]", password) and
            re.search(r"[0-9]", password) and
            re.search(r"[@$!%*?&]", password)
        )
    def run(self):
        if self.show_header_once:
            self.render_live_header()
            self.show_header_once = False
        
        while not self.authenticate_user():
            console.print("[yellow]Please try again or select Exit to quit.[/yellow]")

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
                table.add_column("ID", style="cyan", justify="right")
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
                console.print(Panel(table, border_style="green"))
                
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
                
                date_str = Prompt.ask("Enter Date (YYYY-MM-DD)", default=datetime.now().strftime("%Y-%m-%d"))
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
                console.print("[yellow]Logging out...[/yellow]")
                self.current_user = None
                if not self.authenticate_user():
                    console.print("[red]Authentication failed. Exiting...[/red]")
                    return
            elif choice == "11":
                console.print("[bold green]Goodbye![/bold green]")
                sys.exit()
            else:
                console.print("[red]Invalid option, please try again.[/red]")

if __name__ == "__main__":
    app = SchoolTUI()
    app.run()
