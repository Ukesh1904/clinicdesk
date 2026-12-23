import pytest
from django.db import IntegrityError, transaction

from accounts.models import User
from accounts.tests.factories import UserFactory


@pytest.mark.django_db
def test_user_factory_hashes_password():
    user = UserFactory()

    assert user.check_password("factory-test-password")


@pytest.mark.django_db
def test_create_user_normalizes_email():
    user = User.objects.create_user(
        email="  TEST@Example.COM  ",
        password="test-password-123",
    )

    assert user.email == "test@example.com"


@pytest.mark.django_db
@pytest.mark.parametrize("email", [None, "", "   "])
def test_create_user_rejects_empty_email(email):
    with pytest.raises(ValueError, match="An email address is required"):
        User.objects.create_user(
            email=email,
            password="test-password-123",
        )


@pytest.mark.django_db
def test_create_superuser_sets_permission_flags():
    user = User.objects.create_superuser(
        email="admin@example.com",
        password="test-password-123",
    )

    assert user.is_staff is True
    assert user.is_superuser is True


@pytest.mark.django_db
def test_create_superuser_rejects_is_staff_false():
    with pytest.raises(ValueError, match="is_staff=True"):
        User.objects.create_superuser(
            email="admin@example.com",
            password="test-password-123",
            is_staff=False,
        )


@pytest.mark.django_db
def test_create_superuser_rejects_is_superuser_false():
    with pytest.raises(ValueError, match="is_superuser=True"):
        User.objects.create_superuser(
            email="admin@example.com",
            password="test-password-123",
            is_superuser=False,
        )


@pytest.mark.django_db
def test_database_rejects_case_insensitive_duplicate_emails():
    UserFactory(email="admin@example.com")

    # Intentionally bypass the custom manager to test the database constraint.
    with pytest.raises(IntegrityError), transaction.atomic():
        User(email="ADMIN@example.com").save()
