## Gurukul Vidya Mandir Management System (TUI)

This project is a terminal user interface (TUI) application for managing a school, built around the fictional **Gurukul Vidya Mandir**.  
It provides a rich, menu-driven console interface using the `rich` library and stores data in a local SQLite database.

### Features

- **Authentication**
  - Login and registration for users with roles (Teacher, Principal).
- **School entities**
  - Manage teachers, classes, students, subjects, and teacher specializations.
- **Timetable generation**
  - Automatically generates optimized timetables with constraints on teacher load and period conflicts.
- **Student attendance**
  - Mark and view attendance for students per class and date.
- **Teacher attendance**
  - Mark teacher attendance and use it to drive substitute allocation.
- **Substitute allocation**
  - View a daily timetable that automatically assigns backup teachers when primaries are absent.
- **Interactive TUI**
  - Rich, colorful tables, panels, prompts, and a live header with date/time and marquee text.

### Tech Stack

- **Language**: Python 3.10+ (recommended)
- **Database**: SQLite (file-based, e.g. `school.db`)
- **Libraries**:
  - `rich` – for the terminal UI (tables, panels, prompts, live updates).

### Project Structure (High Level)

- `run.py` – entry point; imports and calls `school_app.main`.
- `school_app/__init__.py` – exposes `main()` which runs the TUI.
- `school_app/tui/app.py` – main TUI (`SchoolTUI`) and menu logic.
- `school_app/database/db_manager.py` – SQLite database manager and schema.
- `school_app/services/school_service.py` – business logic/services layer.
- `school_app/models/models.py` – dataclass models for core entities.
- `test_app.py` – basic unit tests for core operations.

## Getting Started (Local Setup)

### 1. Clone the repository

```bash
git clone <your-repo-url>.git
cd zed-base
```

### 2. Create and activate a virtual environment

On macOS / Linux:

```bash
python3 -m venv venv
source venv/bin/activate
```

On Windows (PowerShell):

```bash
python -m venv venv
venv\Scripts\Activate.ps1
```

### 3. Install dependencies

Make sure your virtual environment is **activated**, then run:

```bash
pip install -r requirements.txt
```

This installs the `rich` library, which is required for imports such as:

```python
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, IntPrompt
from rich.live import Live
from rich.text import Text
from rich.align import Align
```

If you previously installed `rich` or `textual` globally, but still saw `ModuleNotFoundError: No module named 'rich'` when running `python3 run.py`, it likely means those packages were installed outside the virtual environment. Running the `pip install -r requirements.txt` command **inside** the activated `venv` fixes that by installing `rich` into the same environment that runs the app.

## Running the Application

With the virtual environment activated and dependencies installed:

```bash
python3 run.py
```

This will:

- Initialize the database file (`school.db`) on first run.
- Start the TUI for the Gurukul Vidya Mandir Management System.
- Prompt you to log in or register and then show the main menu.

### Common Actions in the TUI

- **Initialize/Reset Data** – creates sample teachers, classes, students, subjects, and timetables.
- **View Classes / Teachers / Students** – browse current data in rich tables.
- **Mark Attendance** – record attendance for students or teachers.
- **View Daily Timetable with Substitutes** – see how absent teachers are replaced with backups.

## Running Tests

With the virtual environment active, you can run the unit tests via:

```bash
python -m unittest test_app.py
```

This validates core functionality such as creating teachers, classes, students, and timetable entries.

## Troubleshooting

- **`ModuleNotFoundError: No module named 'rich'`**
  - Ensure your virtual environment is active (`(venv)` visible in the prompt).
  - Run `pip install -r requirements.txt` again inside that environment.
  - Then run `python3 run.py`.

- **Database issues**
  - The app uses `school.db` in the project root. Deleting it will recreate an empty schema on next run.
