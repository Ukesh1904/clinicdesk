import random
import time
from collections import defaultdict
from datetime import datetime, timedelta
from datetime import time as datetime_time
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from clinic.models import (
    Appointment,
    Department,
    Doctor,
    Patient,
    TimeOff,
    WeeklySchedule,
)

KATHMANDU_TZ = ZoneInfo("Asia/Kathmandu")

DEMO_USER_PREFIX = "demo-doctor-"
DEMO_DEPARTMENT_PREFIX = "demo-department-"
DEMO_PATIENT_PREFIX = "Demo Patient "

DEMO_PASSWORD = "ClinicDeskDemoOnly2027!"  # noqa: S105

BATCH_SIZE = 1000
SLOT_MINUTES = 15

PAST_STATUSES = [
    Appointment.Status.COMPLETED,
    Appointment.Status.NO_SHOW,
    Appointment.Status.CANCELLED,
]

FUTURE_STATUSES = [
    Appointment.Status.BOOKED,
    Appointment.Status.CONFIRMED,
]


class Command(BaseCommand):
    help = "Seed the database with deterministic ClinicDesk demo data."

    def add_arguments(self, parser):
        parser.add_argument("--doctors", type=int, default=30)
        parser.add_argument("--patients", type=int, default=10000)
        parser.add_argument("--days", type=int, default=60)
        parser.add_argument("--seed", type=int, default=42)
        parser.add_argument("--clear", action="store_true")

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo seeding is only allowed when DEBUG=True.")

        doctors_count = options["doctors"]
        patients_count = options["patients"]
        days = options["days"]

        if doctors_count < 1:
            raise CommandError("--doctors must be at least 1.")

        if patients_count < 1:
            raise CommandError("--patients must be at least 1.")

        if days < 2:
            raise CommandError("--days must be at least 2.")

        started_at = time.perf_counter()

        with transaction.atomic():
            if options["clear"]:
                self.clear_demo_data()

            counts = self.seed_data(
                doctors_count=doctors_count,
                patients_count=patients_count,
                days=days,
                seed=options["seed"],
            )

        duration = time.perf_counter() - started_at

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Demo data seeded successfully."))
        self.stdout.write(f"Departments:  {counts['departments']:,}")
        self.stdout.write(f"Doctors:      {counts['doctors']:,}")
        self.stdout.write(f"Patients:     {counts['patients']:,}")
        self.stdout.write(f"Appointments: {counts['appointments']:,}")
        self.stdout.write(f"Duration:     {duration:.2f} seconds")

    def clear_demo_data(self):
        """Delete only records belonging to this demo seeder."""
        demo_user_ids = list(
            User.objects.filter(
                email__startswith=DEMO_USER_PREFIX,
            ).values_list("id", flat=True)
        )

        demo_doctor_ids = list(
            Doctor.objects.filter(
                user_id__in=demo_user_ids,
            ).values_list("id", flat=True)
        )

        demo_patient_ids = list(
            Patient.objects.filter(
                full_name__startswith=DEMO_PATIENT_PREFIX,
            ).values_list("id", flat=True)
        )

        # Remove appointments created by demo doctors for demo patients.
        Appointment.objects.filter(
            doctor_id__in=demo_doctor_ids,
            patient_id__in=demo_patient_ids,
            created_by_id__in=demo_user_ids,
        ).delete()

        TimeOff.objects.filter(doctor_id__in=demo_doctor_ids).delete()
        WeeklySchedule.objects.filter(doctor_id__in=demo_doctor_ids).delete()

        Doctor.objects.filter(id__in=demo_doctor_ids).delete()
        Patient.objects.filter(id__in=demo_patient_ids).delete()

        Department.objects.filter(
            slug__startswith=DEMO_DEPARTMENT_PREFIX,
        ).delete()

        User.objects.filter(id__in=demo_user_ids).delete()

        self.stdout.write("Previous demo data cleared.")

    def seed_data(self, doctors_count, patients_count, days, seed):
        rng = random.Random(seed)  # noqa: S311

        today = timezone.localdate(timezone=KATHMANDU_TZ)

        past_days = days // 2
        future_days = days - past_days

        dates = [today - timedelta(days=offset) for offset in range(past_days, 0, -1)]

        dates.extend(today + timedelta(days=offset) for offset in range(1, future_days + 1))

        departments = self.create_departments(
            count=min(6, doctors_count),
        )

        doctors = self.create_doctors(
            count=doctors_count,
            departments=departments,
        )

        self.create_schedules(doctors)

        patients = self.create_patients(
            count=patients_count,
            rng=rng,
            today=today,
        )

        appointments = self.create_appointments(
            doctors=doctors,
            patients=patients,
            dates=dates,
            rng=rng,
        )

        return {
            "departments": len(departments),
            "doctors": len(doctors),
            "patients": len(patients),
            "appointments": appointments,
        }

    def create_departments(self, count):
        departments = [
            Department(
                name=f"Demo Department {index:02d}",
                slug=f"{DEMO_DEPARTMENT_PREFIX}{index:02d}",
                is_active=True,
            )
            for index in range(1, count + 1)
        ]

        return Department.objects.bulk_create(
            departments,
            batch_size=BATCH_SIZE,
        )

    def create_doctors(self, count, departments):
        password_hash = make_password(DEMO_PASSWORD)

        users = [
            User(
                email=f"{DEMO_USER_PREFIX}{index:03d}@clinicdesk.local",
                full_name=f"Demo Doctor {index:03d}",
                password=password_hash,
                is_active=True,
            )
            for index in range(1, count + 1)
        ]

        users = User.objects.bulk_create(
            users,
            batch_size=BATCH_SIZE,
        )

        doctors = [
            Doctor(
                user_id=user.id,
                department_id=departments[(index - 1) % len(departments)].id,
                nmc_registration_number=str(9000000000 + index),
                consultation_fee=Decimal(str(500 + ((index - 1) % 5) * 100)),
                bio="Demo doctor account.",
                is_active=True,
            )
            for index, user in enumerate(users, start=1)
        ]

        return Doctor.objects.bulk_create(
            doctors,
            batch_size=BATCH_SIZE,
        )

    def create_schedules(self, doctors):
        schedules = []

        # Monday through Saturday, 09:00–18:00.
        for doctor in doctors:
            for weekday in range(6):
                schedules.append(
                    WeeklySchedule(
                        doctor_id=doctor.id,
                        weekday=weekday,
                        start_time=datetime_time(9, 0),
                        end_time=datetime_time(18, 0),
                        slot_length_minutes=SLOT_MINUTES,
                    )
                )

        WeeklySchedule.objects.bulk_create(
            schedules,
            batch_size=BATCH_SIZE,
        )

    def create_patients(self, count, rng, today):
        patients = []

        for index in range(1, count + 1):
            age_days = rng.randint(18 * 365, 85 * 365)

            patients.append(
                Patient(
                    full_name=f"{DEMO_PATIENT_PREFIX}{index:05d}",
                    phone=f"98{index:08d}",
                    date_of_birth=today - timedelta(days=age_days),
                    sex=rng.choice(
                        [
                            Patient.Sex.MALE,
                            Patient.Sex.FEMALE,
                        ]
                    ),
                )
            )

        # bulk_create bypasses Patient.save(), so allocate record numbers
        # directly from the PostgreSQL sequence in one query.
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT nextval('clinic_patient_record_number_seq')
                FROM generate_series(1, %s)
                """,
                [count],
            )
            record_numbers = [row[0] for row in cursor.fetchall()]

        for patient, record_number in zip(
            patients,
            record_numbers,
            strict=True,
        ):
            patient.record_number = record_number

        return Patient.objects.bulk_create(
            patients,
            batch_size=BATCH_SIZE,
        )

    def create_appointments(self, doctors, patients, dates, rng):
        """Build the slot grid in memory and bulk-create appointments."""
        slots_by_start = defaultdict(list)

        # Each doctor works six days per week.
        for local_date in dates:
            if local_date.weekday() > 5:
                continue

            slot_time = datetime_time(9, 0)

            while slot_time < datetime_time(18, 0):
                start = datetime.combine(
                    local_date,
                    slot_time,
                    tzinfo=KATHMANDU_TZ,
                )

                for doctor in doctors:
                    slots_by_start[start].append(doctor)

                slot_time = (
                    datetime.combine(local_date, slot_time) + timedelta(minutes=SLOT_MINUTES)
                ).time()

        patient_ids = [patient.id for patient in patients]
        patient_cursor = 0

        now = timezone.now()
        appointments = []

        for start, available_doctors in sorted(slots_by_start.items()):
            rng.shuffle(available_doctors)

            # Fill approximately 60% of the doctors' slots.
            target_count = max(
                1,
                round(len(available_doctors) * 0.60),
            )

            # A patient can only have one appointment at a given start time.
            target_count = min(target_count, len(patient_ids))

            for doctor in available_doctors[:target_count]:
                patient_id = patient_ids[patient_cursor % len(patient_ids)]
                patient_cursor += 1

                end = start + timedelta(minutes=SLOT_MINUTES)

                status = rng.choice(PAST_STATUSES) if start < now else rng.choice(FUTURE_STATUSES)

                appointments.append(
                    Appointment(
                        patient_id=patient_id,
                        doctor_id=doctor.id,
                        fee_at_booking=doctor.consultation_fee,
                        start=start,
                        end=end,
                        status=status,
                        reason="Demo appointment",
                        created_by_id=doctor.user_id,
                    )
                )

        Appointment.objects.bulk_create(
            appointments,
            batch_size=BATCH_SIZE,
        )

        return len(appointments)
