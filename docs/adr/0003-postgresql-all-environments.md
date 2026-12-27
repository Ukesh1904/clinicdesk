# ADR-0003: PostgreSQL in Every Environment

## Status
Proposed

## Context
ClinicDesk needs a consistent database engine across development,
testing, and production.
Using different database engines can hide database-specific issues.

## Decision
Use PostgreSQL as the database engine in every environment.
Use PostgreSQL 17 through Docker Compose for local development.
Read database connection settings through DATABASE_URL.
Use the shared database configuration from base.py.

## Consequences
Development and testing use the same database engine as production.
Database-specific behavior can be tested earlier.
Developers need PostgreSQL available when running database tests.
Docker Compose provides a repeatable local database setup.

## Alternatives considered
SQLite for development and testing was considered.
It was not selected because it could behave differently from PostgreSQL.
