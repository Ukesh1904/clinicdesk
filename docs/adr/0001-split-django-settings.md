# ADR-0001: Split Django Settings

## Status
Proposed

## Context
ClinicDesk needs separate configurations for development,
testing, and production.
Some settings are shared, while others must differ by environment.

## Decision
Use a split settings structure under `config/settings/`.
Keep shared configuration in `base.py`.
Use `dev.py`, `prod.py`, and `test.py` to inherit from `base.py`.
Production explicitly disables DEBUG and requires a real SECRET_KEY.
Testing uses a fixed test-only secret key and a faster password hasher.

## Consequences
Shared settings are maintained in one place.
Each environment can override settings independently.
Developers must select the appropriate settings module when running Django.
Changes to base settings can affect every environment.

## Alternatives considered
A single settings.py file was considered.
It was not selected because environment-specific configuration
would become harder to maintain and review.
