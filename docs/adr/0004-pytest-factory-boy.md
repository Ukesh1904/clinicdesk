# ADR-0004: pytest and factory_boy for Testing

## Status
Proposed

## Context
ClinicDesk needs automated tests for models and application behavior.
Tests need a consistent way to create realistic test objects.
Repeated manual object creation can make tests harder to maintain.

## Decision
Use pytest as the test runner.
Use pytest-django for Django integration.
Use factory_boy to create reusable test objects.
Define the account UserFactory in `accounts/tests/factories.py`.
Use database-enabled pytest markers for tests requiring database access.

## Consequences
Tests can use reusable factories instead of repeating setup code.
pytest provides concise test functions and useful reporting.
Database tests require a working PostgreSQL instance.
Factory changes can affect tests that depend on generated objects.

## Alternatives considered
Django's built-in unittest-based test runner was considered.
It was not selected because the project uses pytest and its ecosystem.
