# ClinicDesk

ClinicDesk is a Django-based appointment booking application for a small clinic.

## Technologies Used

- Python 3.13.2
- Django 5.2
- SQLite
- Git and GitHub

## Requirements

- Python 3.12 or newer
- pip

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/Ukesh1904/clinicdesk.git
cd clinicdesk
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

**Windows (PowerShell):**

```powershell
.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Run database migrations

```bash
python manage.py migrate
```

### 6. Start the development server

```bash
python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

## Project Purpose

ClinicDesk is developed as part of a Python/Django developer internship programme.

The application aims to provide a simple appointment booking system for a small clinic.

**Note:** All practice data used in this project must be fictional.
