from datetime import date
from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from accounts.tests.factories import UserFactory
from clinic.factories import DepartmentFactory, DoctorFactory, PatientFactory
from clinic.models import Patient, normalise_phone


@pytest.mark.parametrize(
    ("raw_phone", "expected"),
    [
        ("9841234567", "9841234567"),
        ("984 123 4567", "9841234567"),
        ("984-123-4567", "9841234567"),
        ("+977 984-1234567", "9841234567"),
        ("+9779841234567", "9841234567"),
        ("974-123-4567", "9741234567"),
    ],
)
def test_normalise_phone_accepts_valid_numbers(raw_phone, expected):
    assert normalise_phone(raw_phone) == expected


@pytest.mark.parametrize(
    "raw_phone",
    [
        "1234567890",
        "9641234567",
        "984123456",
        "98412345678",
        "+91 9841234567",
        "00977 9841234567",
        "984.123.4567",
        "",
    ],
)
def test_normalise_phone_rejects_invalid_numbers(raw_phone):
    with pytest.raises(ValidationError):
        normalise_phone(raw_phone)


@pytest.mark.django_db
def test_patient_full_clean_normalises_phone():
    patient = PatientFactory.build(phone="+977 984-1234567")

    patient.full_clean()

    assert patient.phone == "9841234567"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "invalid_phone",
    [
        "1234567890",
        "984123456",
        "98412345678",
        "+91 9841234567",
        "984.123.4567",
        "",
    ],
)
def test_patient_full_clean_rejects_invalid_phone(invalid_phone):
    patient = PatientFactory.build(phone=invalid_phone)

    with pytest.raises(ValidationError):
        patient.full_clean()


@pytest.mark.django_db
def test_patient_full_clean_rejects_future_date_of_birth():
    patient = PatientFactory.build(date_of_birth=date(timezone.localdate().year + 1, 1, 1))

    with pytest.raises(ValidationError) as exc_info:
        patient.full_clean()

    assert "date_of_birth" in exc_info.value.message_dict


@pytest.mark.django_db
def test_patient_full_clean_rejects_age_over_120():
    today = timezone.localdate()
    patient = PatientFactory.build(
        date_of_birth=date(today.year - 121, today.month, min(today.day, 28))
    )

    with pytest.raises(ValidationError) as exc_info:
        patient.full_clean()

    assert "date_of_birth" in exc_info.value.message_dict


@pytest.mark.django_db
def test_department_name_is_case_insensitively_unique_in_database():
    DepartmentFactory.create(name="Cardiology", slug="cardiology")

    with pytest.raises(IntegrityError), transaction.atomic():
        DepartmentFactory.create(name="CARDIOLOGY", slug="cardiology-upper")


@pytest.mark.django_db
@pytest.mark.parametrize(
    "fee",
    [Decimal("-0.01"), Decimal("10000.01")],
)
def test_doctor_fee_database_constraint_rejects_out_of_range_values(fee):
    with pytest.raises(IntegrityError), transaction.atomic():
        DoctorFactory.create(consultation_fee=fee)


@pytest.mark.django_db
def test_doctor_nmc_registration_number_must_be_unique_in_database():
    DoctorFactory.create(nmc_registration_number="123456")

    with pytest.raises(IntegrityError), transaction.atomic():
        DoctorFactory.create(nmc_registration_number="123456")


@pytest.mark.django_db
def test_doctor_nmc_registration_number_database_constraint_rejects_letters():
    with pytest.raises(IntegrityError), transaction.atomic():
        DoctorFactory.create(nmc_registration_number="ABC123")


@pytest.mark.django_db
def test_doctor_user_is_one_to_one_in_database():
    user = UserFactory.create()
    DoctorFactory.create(user=user)

    with pytest.raises(IntegrityError), transaction.atomic():
        DoctorFactory.create(user=user)


@pytest.mark.django_db
def test_patient_identity_is_case_insensitively_unique_in_database():
    PatientFactory.create(
        full_name="Ram Sharma",
        phone="9841234567",
        date_of_birth=date(1995, 1, 1),
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        PatientFactory.create(
            full_name="RAM SHARMA",
            phone="9841234567",
            date_of_birth=date(1995, 1, 1),
        )


@pytest.mark.django_db
def test_patient_database_constraint_rejects_invalid_phone():
    patient = PatientFactory.create(phone="9841234567")

    with pytest.raises(IntegrityError), transaction.atomic():
        Patient.objects.filter(pk=patient.pk).update(phone="1234567890")


@pytest.mark.django_db
def test_patient_user_is_one_to_one_in_database():
    user = UserFactory.create()
    PatientFactory.create(user=user)

    with pytest.raises(IntegrityError), transaction.atomic():
        PatientFactory.create(user=user)


@pytest.mark.django_db
def test_new_patients_receive_unique_record_numbers():
    first_patient = PatientFactory.create()
    second_patient = PatientFactory.create()

    assert first_patient.record_number is not None
    assert second_patient.record_number is not None
    assert first_patient.record_number != second_patient.record_number


@pytest.mark.django_db
def test_patient_formatted_record_number():
    patient = PatientFactory.create()

    assert patient.formatted_record_number == f"CD-{patient.record_number:06d}"
