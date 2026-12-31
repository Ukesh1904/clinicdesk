from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.utils import timezone


@pytest.mark.django_db(transaction=True)
def test_patient_and_appointment_data_migrations():
    migrate_from = [("clinic", "0003_appointment")]
    migrate_to = [("clinic", "0009_require_appointment_fee_at_booking")]

    executor = MigrationExecutor(connection)

    try:
        # Move the database back to the state before Day 10 migrations.
        executor.migrate(migrate_from)

        old_apps = executor.loader.project_state(migrate_from).apps

        User = old_apps.get_model("accounts", "User")
        Department = old_apps.get_model("clinic", "Department")
        Doctor = old_apps.get_model("clinic", "Doctor")
        Patient = old_apps.get_model("clinic", "Patient")
        Appointment = old_apps.get_model("clinic", "Appointment")

        # Create historical users.
        creator = User.objects.create(
            email="migration-creator@example.com",
            password="!",
            full_name="Migration Creator",
        )
        doctor_user_one = User.objects.create(
            email="migration-doctor-one@example.com",
            password="!",
            full_name="Doctor One",
        )
        doctor_user_two = User.objects.create(
            email="migration-doctor-two@example.com",
            password="!",
            full_name="Doctor Two",
        )

        department = Department.objects.create(
            name="Migration Department",
            slug="migration-department",
            is_active=True,
        )

        doctor_one = Doctor.objects.create(
            user=doctor_user_one,
            department=department,
            nmc_registration_number="900001",
            consultation_fee=Decimal("500.00"),
            bio="",
            is_active=True,
        )
        doctor_two = Doctor.objects.create(
            user=doctor_user_two,
            department=department,
            nmc_registration_number="900002",
            consultation_fee=Decimal("750.00"),
            bio="",
            is_active=True,
        )

        # Create patients in insertion order.
        patient_one = Patient.objects.create(
            full_name="Migration Patient One",
            phone="9841234501",
            date_of_birth=date(1995, 1, 1),
            sex="male",
        )
        patient_two = Patient.objects.create(
            full_name="Migration Patient Two",
            phone="9841234502",
            date_of_birth=date(1996, 1, 1),
            sex="female",
        )

        # Make patient_two older despite having a higher ID.
        now = timezone.now()
        Patient.objects.filter(pk=patient_one.pk).update(
            created_at=now,
        )
        Patient.objects.filter(pk=patient_two.pk).update(
            created_at=now - timedelta(days=1),
        )

        start = now + timedelta(days=1)

        Appointment.objects.create(
            patient=patient_one,
            doctor=doctor_one,
            start=start,
            end=start + timedelta(minutes=30),
            reason="Migration test",
            created_by=creator,
        )
        Appointment.objects.create(
            patient=patient_two,
            doctor=doctor_two,
            start=start + timedelta(hours=1),
            end=start + timedelta(hours=1, minutes=30),
            reason="Migration test",
            created_by=creator,
        )

        # Apply all Day 10 migrations.
        executor = MigrationExecutor(connection)
        executor.migrate(migrate_to)

        new_apps = executor.loader.project_state(migrate_to).apps

        NewPatient = new_apps.get_model("clinic", "Patient")
        NewAppointment = new_apps.get_model("clinic", "Appointment")

        migrated_patient_one = NewPatient.objects.get(pk=patient_one.pk)
        migrated_patient_two = NewPatient.objects.get(pk=patient_two.pk)

        # Numbers follow created_at order, then ID.
        assert migrated_patient_two.record_number < migrated_patient_one.record_number
        assert migrated_patient_one.record_number != migrated_patient_two.record_number

        # Existing appointment fees are copied from their doctors.
        migrated_appointment_one = NewAppointment.objects.get(
            patient_id=patient_one.pk,
        )
        migrated_appointment_two = NewAppointment.objects.get(
            patient_id=patient_two.pk,
        )

        assert migrated_appointment_one.fee_at_booking == Decimal("500.00")
        assert migrated_appointment_two.fee_at_booking == Decimal("750.00")

    finally:
        # Restore the database to the latest migration state.
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
