from .base import *

# Fixed fake key used only during automated tests.
SECRET_KEY = "clinicdesk-test-only-secret-key"

# Tests should run quickly.
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]

# Keep test emails in memory.
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
