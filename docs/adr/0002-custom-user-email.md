# ADR-0002: Custom User Model Using Email

## Status
Proposed

## Context
ClinicDesk requires users to authenticate using email addresses
instead of Django's default username field.
Email addresses should be normalized and unique regardless of case.

## Decision
Use a custom `accounts.User` model based on Django's AbstractUser.
Remove the username field and use email as USERNAME_FIELD.
Normalize email addresses to lowercase in UserManager.
Enforce case-insensitive uniqueness with a database constraint.
Set AUTH_USER_MODEL to `accounts.User`.

## Consequences
Users authenticate using email addresses.
The custom manager controls user and superuser creation.
The database prevents case-insensitive duplicate email addresses.
Changing the user model after migrations becomes more complex.

## Alternatives considered
Django's default User model was considered.
It was not selected because it uses username-based authentication.
