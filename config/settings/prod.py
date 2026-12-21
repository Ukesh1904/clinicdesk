from .base import *

# Production must have a real secret key.
# No default is provided intentionally.
SECRET_KEY = env("SECRET_KEY")

# Never enable DEBUG in production.
DEBUG = False

# Secure cookies
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# HTTPS security
SECURE_SSL_REDIRECT = True

# Start with a short HSTS period.
# Increase it only after HTTPS is confirmed to work correctly.
SECURE_HSTS_SECONDS = 3600

# Apply HSTS to subdomains only when all are HTTPS-only.
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# Advertise preload support; do not submit a real domain for preload yet.
SECURE_HSTS_PRELOAD = True

# Trust the HTTPS protocol header from the reverse proxy (e.g. Nginx).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Prevent browsers from guessing content types.
SECURE_CONTENT_TYPE_NOSNIFF = True
