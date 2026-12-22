import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_production_settings(**overrides):
    """Run production settings in a fresh Python process."""
    environment = os.environ.copy()

    for variable in (
        "SECRET_KEY",
        "DEBUG",
        "ALLOWED_HOSTS",
        "CSRF_TRUSTED_ORIGINS",
        "DJANGO_SETTINGS_MODULE",
    ):
        environment.pop(variable, None)

    environment.update(
        {
            "DJANGO_SETTINGS_MODULE": "config.settings.prod",
            **overrides,
        }
    )

    return subprocess.run(
        [
            sys.executable,
            "-c",
            "import json; "
            "from django.conf import settings; "
            "print(json.dumps({"
            "'DEBUG': settings.DEBUG, "
            "'ALLOWED_HOSTS': settings.ALLOWED_HOSTS"
            "}))",
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )


def test_production_settings_require_secret_key():
    result = run_production_settings()

    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr


def test_production_settings_never_enable_debug():
    result = run_production_settings(
        SECRET_KEY="test-production-secret-key",
        DEBUG="True",
    )

    assert result.returncode == 0
    settings = json.loads(result.stdout)

    assert settings["DEBUG"] is False


def test_allowed_hosts_are_parsed_as_a_list():
    result = run_production_settings(
        SECRET_KEY="test-production-secret-key",
        ALLOWED_HOSTS="a.example,b.example",
    )

    assert result.returncode == 0
    settings = json.loads(result.stdout)

    assert settings["ALLOWED_HOSTS"] == [
        "a.example",
        "b.example",
    ]
