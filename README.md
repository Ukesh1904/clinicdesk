# ClinicDesk

ClinicDesk is a Django-based appointment booking application for a small clinic.

## Technologies Used

- Python 3.13
- Django 5.2
- SQLite
- django-environ
- Git and GitHub

## Requirements

- Python 3.12 or newer
- pip
- Git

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
python -m pip install -r requirements.txt
```

### 5. Configure environment variables

Create a `.env` file by copying `.env.example`.

**Windows (PowerShell):**

```powershell
Copy-Item .env.example .env
```

**Linux/macOS:**

```bash
cp .env.example .env
```

Generate a new Django secret key:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Replace the `SECRET_KEY` placeholder in `.env` with the generated value.

For local development, set:

```dotenv
DEBUG=True
```

The `.env` file contains private configuration and must never be committed to Git.

### 6. Run database migrations

```bash
python manage.py migrate
```

### 7. Start the development server

```bash
python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

## Django Settings Structure

ClinicDesk uses separate settings modules:

| Settings module | Purpose |
|---|---|
| `config.settings.base` | Shared configuration |
| `config.settings.dev` | Local development |
| `config.settings.prod` | Production configuration |

- `manage.py` defaults to `config.settings.dev`.
- `wsgi.py` and `asgi.py` default to `config.settings.prod`.

Production settings force `DEBUG=False` and enable HTTPS-related security settings.

## Production Configuration

Production requires environment variables to be configured before starting the application.

At minimum, provide:

- `SECRET_KEY`
- `ALLOWED_HOSTS`
- `CSRF_TRUSTED_ORIGINS`

The production settings deliberately refuse to start without `SECRET_KEY`. Using an insecure default could expose the application to security risks. Failing loudly makes missing configuration visible before deployment rather than silently running with an unsafe key.

Production must use a new, independently generated secret key. Never reuse the development key.

## Project Structure

```text
clinicdesk/
├── accounts/
├── clinic/
├── config/
│   └── settings/
│       ├── __init__.py
│       ├── base.py
│       ├── dev.py
│       └── prod.py
├── .env.example
├── .gitignore
├── manage.py
└── requirements.txt
```

## Project Purpose

ClinicDesk is developed as part of a Python/Django developer internship programme.

The application aims to provide a simple appointment booking system for a small clinic.

**Note:** All practice data used in this project must be fictional.
