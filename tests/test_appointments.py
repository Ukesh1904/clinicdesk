from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from clinic.factories import AppointmentFactory, DoctorFactory, PatientFactory
from clinic.models import Appointment

KATHMANDU_TZ = ZoneInfo("Asia/Kathmandu")


@pytest.mark.django_db
def test_database_rejects_overlapping_appointments_for_same_doctor():
    doctor = DoctorFactory()
    start = datetime(2027, 1, 4, 9, 0, tzinfo=KATHMANDU_TZ)

    AppointmentFactory(
        doctor=doctor,
        start=start,
        end=start + timedelta(hours=1),
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        AppointmentFactory(
            doctor=doctor,
            start=start + timedelta(minutes=30),
            end=start + timedelta(minutes=90),
        )


@pytest.mark.django_db
def test_database_rejects_overlapping_appointments_for_same_patient():
    patient = PatientFactory()
    doctor_one = DoctorFactory()
    doctor_two = DoctorFactory()
    start = datetime(2027, 1, 4, 9, 0, tzinfo=KATHMANDU_TZ)

    AppointmentFactory(
        patient=patient,
        doctor=doctor_one,
        start=start,
        end=start + timedelta(hours=1),
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        AppointmentFactory(
            patient=patient,
            doctor=doctor_two,
            start=start + timedelta(minutes=15),
            end=start + timedelta(minutes=45),
        )


@pytest.mark.django_db
def test_database_allows_touching_appointments():
    doctor = DoctorFactory()
    patient = PatientFactory()
    start = datetime(2027, 1, 4, 9, 0, tzinfo=KATHMANDU_TZ)

    AppointmentFactory(
        doctor=doctor,
        patient=patient,
        start=start,
        end=start + timedelta(hours=1),
    )

    AppointmentFactory(
        doctor=doctor,
        patient=patient,
        start=start + timedelta(hours=1),
        end=start + timedelta(hours=2),
    )

    assert Appointment.objects.filter(doctor=doctor, patient=patient).count() == 2


@pytest.mark.django_db
def test_cancelled_appointment_frees_doctor_and_patient_time_slot():
    doctor = DoctorFactory()
    patient = PatientFactory()
    start = datetime(2027, 1, 4, 9, 0, tzinfo=KATHMANDU_TZ)

    AppointmentFactory(
        doctor=doctor,
        patient=patient,
        start=start,
        end=start + timedelta(hours=1),
        status=Appointment.Status.CANCELLED,
    )

    active_appointment = AppointmentFactory(
        doctor=doctor,
        patient=patient,
        start=start,
        end=start + timedelta(hours=1),
        status=Appointment.Status.BOOKED,
    )

    assert active_appointment.status == Appointment.Status.BOOKED


@pytest.mark.django_db
def test_different_doctors_can_have_appointments_at_same_time():
    start = datetime(2027, 1, 4, 9, 0, tzinfo=KATHMANDU_TZ)

    first = AppointmentFactory(
        doctor=DoctorFactory(),
        patient=PatientFactory(),
        start=start,
        end=start + timedelta(hours=1),
    )

    second = AppointmentFactory(
        doctor=DoctorFactory(),
        patient=PatientFactory(),
        start=start,
        end=start + timedelta(hours=1),
    )

    assert first.doctor_id != second.doctor_id
    assert first.start == second.start


@pytest.mark.django_db
def test_for_local_day_uses_kathmandu_day_boundaries():
    local_date = date(2027, 1, 4)

    appointment_at_0010 = AppointmentFactory(
        start=datetime.combine(local_date, time(0, 10), tzinfo=KATHMANDU_TZ),
    )

    appointment_previous_day = AppointmentFactory(
        start=datetime.combine(
            date(2027, 1, 3),
            time(23, 59),
            tzinfo=KATHMANDU_TZ,
        ),
    )

    appointments = Appointment.objects.for_local_day(local_date)

    assert appointment_at_0010 in appointments
    assert appointment_previous_day not in appointments


@pytest.mark.django_db
def test_appointment_queryset_active_upcoming_and_overlapping():
    now = timezone.now()

    upcoming = AppointmentFactory(
        start=now + timedelta(hours=1),
        end=now + timedelta(hours=2),
    )

    cancelled = AppointmentFactory(
        start=now + timedelta(hours=3),
        end=now + timedelta(hours=4),
        status=Appointment.Status.CANCELLED,
    )

    assert upcoming in Appointment.objects.active()
    assert cancelled not in Appointment.objects.active()

    assert upcoming in Appointment.objects.upcoming(now)
    assert cancelled not in Appointment.objects.upcoming(now)

    overlapping = Appointment.objects.overlapping(
        now + timedelta(minutes=90),
        now + timedelta(hours=3, minutes=30),
    )

    assert upcoming in overlapping
    assert cancelled not in overlapping


@pytest.mark.django_db
def test_appointment_preserves_doctor_fee_at_booking():
    doctor = DoctorFactory(consultation_fee=Decimal("500.00"))

    appointment = AppointmentFactory(doctor=doctor)

    assert appointment.fee_at_booking == Decimal("500.00")

    doctor.consultation_fee = Decimal("750.00")
    doctor.save(update_fields=["consultation_fee"])

    appointment.refresh_from_db()

    assert doctor.consultation_fee == Decimal("750.00")
    assert appointment.fee_at_booking == Decimal("500.00")
