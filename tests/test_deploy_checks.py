import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_production_deploy_check_has_no_warnings():
    environment = os.environ.copy()

    # Remove inherited settings so the check uses only explicit fake values.
    for variable in (
        "SECRET_KEY",
        "DEBUG",
        "ALLOWED_HOSTS",
        "CSRF_TRUSTED_ORIGINS",
        "DATABASE_URL",
        "DJANGO_SETTINGS_MODULE",
    ):
        environment.pop(variable, None)

    environment.update(
        {
            "SECRET_KEY": (
                "clinicdesk-local-ci-check-secret-key-2026-very-long-random-placeholder"
            ),
            "DATABASE_URL": ("postgres://clinicdesk:ci-password@127.0.0.1:5432/clinicdesk"),
            "ALLOWED_HOSTS": "localhost,127.0.0.1",
            "DJANGO_SETTINGS_MODULE": "config.settings.prod",
        }
    )

    result = subprocess.run(
        [
            sys.executable,
            "manage.py",
            "check",
            "--deploy",
            "--fail-level",
            "WARNING",
            "--settings=config.settings.prod",
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, (
        "Production deploy check reported warnings or errors.\n"
        f"STDOUT:\n{result.stdout}\n"
        f"STDERR:\n{result.stderr}"
    )
