from datetime import date, time, timedelta
from decimal import Decimal

import factory
from django.utils import timezone
from factory.django import DjangoModelFactory

from accounts.tests.factories import UserFactory
from clinic.models import (
    Appointment,
    Department,
    Doctor,
    Patient,
    TimeOff,
    WeeklySchedule,
)


class DepartmentFactory(DjangoModelFactory):
    class Meta:
        model = Department

    name = factory.Sequence(lambda n: f"Department {n}")
    slug = factory.Sequence(lambda n: f"department-{n}")
    is_active = True


class DoctorFactory(DjangoModelFactory):
    class Meta:
        model = Doctor

    user = factory.SubFactory(UserFactory)
    department = factory.SubFactory(DepartmentFactory)
    nmc_registration_number = factory.Sequence(lambda n: f"{n + 100000:06d}")
    consultation_fee = Decimal("500.00")
    bio = "Experienced medical professional."
    is_active = True


class PatientFactory(DjangoModelFactory):
    class Meta:
        model = Patient

    full_name = factory.Sequence(lambda n: f"Test Patient {n}")
    phone = factory.Sequence(lambda n: f"984123{n:04d}")
    date_of_birth = date(1995, 1, 1)
    sex = Patient.Sex.MALE


class WeeklyScheduleFactory(DjangoModelFactory):
    class Meta:
        model = WeeklySchedule

    doctor = factory.SubFactory(DoctorFactory)
    weekday = WeeklySchedule.Weekday.MONDAY
    start_time = time(9, 0)
    end_time = time(12, 0)
    slot_length_minutes = 15


class TimeOffFactory(DjangoModelFactory):
    class Meta:
        model = TimeOff

    doctor = factory.SubFactory(DoctorFactory)
    first_date = date(2027, 1, 4)
    last_date = date(2027, 1, 6)
    reason = "Annual leave"


class AppointmentFactory(DjangoModelFactory):
    class Meta:
        model = Appointment

    patient = factory.SubFactory(PatientFactory)
    doctor = factory.SubFactory(DoctorFactory)
    start = factory.LazyFunction(lambda: timezone.now() + timedelta(days=1))
    end = factory.LazyAttribute(lambda obj: obj.start + timedelta(minutes=30))
    status = Appointment.Status.BOOKED
    reason = "General consultation"
    created_by = factory.SubFactory(UserFactory)
