
# ClinicDesk

ClinicDesk is a Django-based appointment booking application for a small clinic.

## Technologies Used

- Python 3.13
- Django 5.2
- PostgreSQL 17
- Docker Compose
- django-environ
- psycopg 3
- Git and GitHub

## Requirements

- Python 3.12 or newer
- pip
- Git
- Docker Desktop or Docker Engine with Docker Compose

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
python -m pip install -r requirements-dev.txt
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

Update the `SECRET_KEY` placeholder in `.env`.

Configure the PostgreSQL credentials in `.env`. Keep `POSTGRES_DB`, `POSTGRES_USER`, and `POSTGRES_PASSWORD` consistent with the credentials in `DATABASE_URL`.

The `.env` file contains private configuration and must never be committed to Git.

### 6. Start PostgreSQL

Start the PostgreSQL container in the background:

```bash
docker compose up -d
```

Check the container status:

```bash
docker compose ps
```

Wait until the database reports a healthy status before continuing.

PostgreSQL is published on `127.0.0.1:5432` and is accessible locally.

### 7. Run database migrations

```bash
python manage.py migrate
```

### 8. Run tests

Install the development dependencies if you have not already done so:

```bash
python -m pip install -r requirements-dev.txt
```

Run the complete test suite:

```bash
pytest
```

Tests use the PostgreSQL database configured through `DATABASE_URL`.

### 9. Start the development server

```bash
python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

### 10. Health check

ClinicDesk provides a database health endpoint:

```text
GET /healthz/
```

Successful response:

```json
{
  "status": "ok"
}
```

Returns HTTP `200` when the database is available and HTTP `503` when the database check fails.

Health-check responses are not cached.

### 11. Stop PostgreSQL

Stop the containers without deleting database data:

```bash
docker compose down
```

To restart PostgreSQL later:

```bash
docker compose up -d
```

**Warning:** To permanently remove the PostgreSQL container and its stored database volume, run:

```bash
docker compose down -v
```

This permanently deletes the local PostgreSQL data. Use it only when you intentionally want to reset the development database.

## Django Settings Structure

ClinicDesk uses separate settings modules:

| Settings module | Purpose |
|---|---|
| `config.settings.base` | Shared configuration |
| `config.settings.dev` | Local development |
| `config.settings.prod` | Production configuration |
| `config.settings.test` | Automated testing |

- `manage.py` defaults to `config.settings.dev`.
- `wsgi.py` and `asgi.py` default to `config.settings.prod`.

Production settings force `DEBUG=False` and enable HTTPS-related security settings.

## Production Configuration

Production requires environment variables to be configured before starting the application.

At minimum, provide:

- `SECRET_KEY`
- `ALLOWED_HOSTS`
- `CSRF_TRUSTED_ORIGINS`
- `DATABASE_URL`

The production settings deliberately refuse to start without `SECRET_KEY`. Using an insecure default could expose the application to security risks.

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
│       ├── prod.py
│       └── test.py
├── compose.yaml
├── .env.example
├── .gitignore
├── manage.py
├── requirements.txt
└── requirements-dev.txt
```

## Project Purpose

ClinicDesk is developed as part of a Python/Django developer internship programme.

The application aims to provide a simple appointment booking system for a small clinic.

**Note:** All practice data used in this project must be fictional.
