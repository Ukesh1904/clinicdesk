from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext

from clinic.models import Appointment, Department, Doctor, Patient

DEMO_USER_PREFIX = "demo-doctor-"
DEMO_DEPARTMENT_PREFIX = "demo-department-"
DEMO_PATIENT_PREFIX = "Demo Patient "


def run_seeder(*, patients=50, doctors=2, days=4, seed=42):
    call_command(
        "seed_demo",
        patients=patients,
        doctors=doctors,
        days=days,
        seed=seed,
        clear=True,
        stdout=StringIO(),
    )


def demo_snapshot():
    patients = list(
        Patient.objects.filter(full_name__startswith=DEMO_PATIENT_PREFIX)
        .order_by("full_name")
        .values_list("full_name", "phone", "date_of_birth", "sex")
    )

    appointments = list(
        Appointment.objects.filter(
            patient__full_name__startswith=DEMO_PATIENT_PREFIX,
            doctor__user__email__startswith=DEMO_USER_PREFIX,
        )
        .order_by("start", "doctor__user__email")
        .values_list(
            "patient__full_name",
            "doctor__user__email",
            "start",
            "end",
            "status",
            "fee_at_booking",
        )
    )

    return patients, appointments


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_seed_demo_generates_deterministic_data():
    run_seeder()
    first_snapshot = demo_snapshot()

    run_seeder()
    second_snapshot = demo_snapshot()

    assert first_snapshot == second_snapshot


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_seed_demo_clear_recreates_requested_counts():
    run_seeder(patients=50)

    assert Patient.objects.filter(full_name__startswith=DEMO_PATIENT_PREFIX).count() == 50

    run_seeder(patients=100)

    assert Patient.objects.filter(full_name__startswith=DEMO_PATIENT_PREFIX).count() == 100

    assert Doctor.objects.filter(user__email__startswith=DEMO_USER_PREFIX).count() == 2

    assert Department.objects.filter(slug__startswith=DEMO_DEPARTMENT_PREFIX).count() == 2


@pytest.mark.django_db
@override_settings(DEBUG=False)
def test_seed_demo_refuses_to_run_when_debug_is_false():
    with pytest.raises(CommandError, match="DEBUG=True"):
        run_seeder()

    assert Patient.objects.filter(full_name__startswith=DEMO_PATIENT_PREFIX).count() == 0


@pytest.mark.django_db
@override_settings(DEBUG=True)
def test_seed_demo_query_count_does_not_grow_with_patient_count():
    # Warm up: ensure both measured runs start with existing demo data.
    run_seeder(patients=50)

    with CaptureQueriesContext(connection) as small_queries:
        run_seeder(patients=50)

    with CaptureQueriesContext(connection) as large_queries:
        run_seeder(patients=500)

    print(f"\n50 patients: {len(small_queries)} queries")
    print(f"500 patients: {len(large_queries)} queries")

    assert len(large_queries) <= len(small_queries) + 1

    assert Patient.objects.filter(full_name__startswith=DEMO_PATIENT_PREFIX).count() == 500
