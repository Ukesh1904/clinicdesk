
# Changing the User Model Mid-Project

Changing `AUTH_USER_MODEL` after migrations have been applied can be complex.
Other models may already contain foreign keys and many-to-many relationships
that reference the original user model.
Django cannot automatically move existing users or repair every affected
database relationship and migration dependency.
A live database requires a planned schema and data migration, preserving
user records, password hashes, permissions, and related records.
The migration should be tested against a database copy, with a backup and
rollback plan before deployment.
For this local development project, resetting the database is acceptable
because it contains no real user data and no app migrations depend on `auth.User`.
The custom user model must be created in `accounts/0001_initial.py`.
