from datetime import UTC, date, time
from zoneinfo import ZoneInfo

import pytest
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from clinic.factories import DoctorFactory, TimeOffFactory, WeeklyScheduleFactory
from clinic.models import TimeOff, WeeklySchedule
from clinic.scheduling import slots_for


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("start_time", "end_time", "should_overlap"),
    [
        (time(8, 0), time(10, 0), True),  # Overlaps before existing block.
        (time(11, 0), time(13, 0), True),  # Overlaps after existing block.
        (time(8, 0), time(9, 0), False),  # Touches on the left.
        (time(12, 0), time(13, 0), False),  # Touches on the right.
        (time(10, 0), time(11, 0), True),  # Inside existing block.
        (time(8, 0), time(13, 0), True),  # Around existing block.
        (time(9, 0), time(12, 0), True),  # Equal to existing block.
    ],
    ids=[
        "overlap-before",
        "overlap-after",
        "touch-left",
        "touch-right",
        "inside",
        "around",
        "equal",
    ],
)
def test_schedule_overlap_validation(start_time, end_time, should_overlap):
    doctor = DoctorFactory()
    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    candidate = WeeklyScheduleFactory.build(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=start_time,
        end_time=end_time,
    )

    if should_overlap:
        with pytest.raises(ValidationError, match="overlaps"):
            candidate.full_clean()
    else:
        candidate.full_clean()


@pytest.mark.django_db
def test_schedule_can_be_validated_and_saved_again_without_clashing_with_itself():
    schedule = WeeklyScheduleFactory(
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    schedule.full_clean()
    schedule.start_time = time(9, 15)
    schedule.full_clean()
    schedule.save()
    schedule.full_clean()


@pytest.mark.django_db
def test_schedule_rejects_duration_that_is_not_a_whole_number_of_slots():
    schedule = WeeklyScheduleFactory.build(
        doctor=DoctorFactory(),
        start_time=time(9, 0),
        end_time=time(10, 20),
        slot_length_minutes=15,
    )

    with pytest.raises(ValidationError, match="whole number of slots"):
        schedule.full_clean()


@pytest.mark.django_db
def test_schedule_rejects_overlap_only_for_same_doctor_and_weekday():
    doctor_one = DoctorFactory()
    doctor_two = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor_one,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    different_doctor = WeeklyScheduleFactory.build(
        doctor=doctor_two,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(12, 0),
    )
    different_weekday = WeeklyScheduleFactory.build(
        doctor=doctor_one,
        weekday=WeeklySchedule.Weekday.TUESDAY,
        start_time=time(9, 0),
        end_time=time(12, 0),
    )

    different_doctor.full_clean()
    different_weekday.full_clean()


@pytest.mark.django_db
def test_database_rejects_schedule_end_before_start():
    doctor = DoctorFactory()

    with (
        pytest.raises(IntegrityError),
        transaction.atomic(),
    ):
        WeeklySchedule.objects.create(
            doctor=doctor,
            weekday=WeeklySchedule.Weekday.MONDAY,
            start_time=time(12, 0),
            end_time=time(9, 0),
            slot_length_minutes=15,
        )


@pytest.mark.django_db
def test_database_rejects_invalid_schedule_slot_length():
    doctor = DoctorFactory()

    with (
        pytest.raises(IntegrityError),
        transaction.atomic(),
    ):
        WeeklySchedule.objects.create(
            doctor=doctor,
            weekday=WeeklySchedule.Weekday.MONDAY,
            start_time=time(9, 0),
            end_time=time(12, 0),
            slot_length_minutes=12,
        )


@pytest.mark.django_db
def test_database_rejects_schedule_outside_working_hours():
    doctor = DoctorFactory()

    with (
        pytest.raises(IntegrityError),
        transaction.atomic(),
    ):
        WeeklySchedule.objects.create(
            doctor=doctor,
            weekday=WeeklySchedule.Weekday.MONDAY,
            start_time=time(5, 0),
            end_time=time(8, 0),
            slot_length_minutes=15,
        )


@pytest.mark.django_db
def test_database_rejects_time_off_with_last_date_before_first_date():
    doctor = DoctorFactory()

    with (
        pytest.raises(IntegrityError),
        transaction.atomic(),
    ):
        TimeOff.objects.create(
            doctor=doctor,
            first_date=date(2027, 1, 10),
            last_date=date(2027, 1, 5),
            reason="Invalid date range",
        )


@pytest.mark.django_db
def test_time_off_accepts_same_first_and_last_date():
    time_off = TimeOffFactory(
        first_date=date(2027, 1, 5),
        last_date=date(2027, 1, 5),
    )

    time_off.full_clean()


@pytest.mark.django_db
def test_schedule_touching_blocks_can_both_be_saved():
    doctor = DoctorFactory()

    first = WeeklyScheduleFactory(
        doctor=doctor,
        start_time=time(9, 0),
        end_time=time(12, 0),
    )
    second = WeeklyScheduleFactory.build(
        doctor=doctor,
        start_time=time(12, 0),
        end_time=time(15, 0),
    )

    first.full_clean()
    second.full_clean()
    second.save()

    assert WeeklySchedule.objects.filter(doctor=doctor).count() == 2


@pytest.mark.django_db
def test_slots_for_generates_correct_slots():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_length_minutes=15,
    )

    slots = slots_for(doctor, date(2027, 1, 4))

    assert len(slots) == 4
    assert [slot.strftime("%H:%M") for slot in slots] == [
        "09:00",
        "09:15",
        "09:30",
        "09:45",
    ]


@pytest.mark.django_db
def test_slots_for_supports_multiple_blocks_in_one_day():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_length_minutes=15,
    )
    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(14, 0),
        end_time=time(15, 0),
        slot_length_minutes=15,
    )

    slots = slots_for(doctor, date(2027, 1, 4))

    assert len(slots) == 8
    assert slots[0].strftime("%H:%M") == "09:00"
    assert slots[3].strftime("%H:%M") == "09:45"
    assert slots[4].strftime("%H:%M") == "14:00"
    assert slots[-1].strftime("%H:%M") == "14:45"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "requested_date",
    [
        date(2027, 1, 4),  # First day of time off.
        date(2027, 1, 6),  # Last day of time off.
    ],
)
def test_slots_for_returns_empty_during_time_off(requested_date):
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_length_minutes=15,
    )

    TimeOffFactory(
        doctor=doctor,
        first_date=date(2027, 1, 4),
        last_date=date(2027, 1, 6),
    )

    assert slots_for(doctor, requested_date) == []


@pytest.mark.django_db
def test_slots_for_returns_kathmandu_aware_datetimes():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(9, 30),
        slot_length_minutes=15,
    )

    slots = slots_for(doctor, date(2027, 1, 4))

    assert slots[0].tzinfo == ZoneInfo("Asia/Kathmandu")
    assert slots[0].utcoffset().total_seconds() == 5 * 3600 + 45 * 60


@pytest.mark.django_db
def test_nine_am_kathmandu_equals_three_fifteen_am_utc():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(9, 30),
        slot_length_minutes=15,
    )

    slots = slots_for(doctor, date(2027, 1, 4))

    assert slots[0].astimezone(UTC).strftime("%H:%M") == "03:15"


@pytest.mark.django_db
def test_slots_for_uses_at_most_two_queries(django_assert_num_queries):
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_length_minutes=15,
    )
    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(14, 0),
        end_time=time(15, 0),
        slot_length_minutes=15,
    )
    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.MONDAY,
        start_time=time(16, 0),
        end_time=time(17, 0),
        slot_length_minutes=15,
    )

    with django_assert_num_queries(2):
        slots = slots_for(doctor, date(2027, 1, 4))

    assert len(slots) == 12


@pytest.mark.django_db
def test_slots_for_returns_empty_when_no_schedule_exists():
    doctor = DoctorFactory()

    assert slots_for(doctor, date(2027, 1, 4)) == []


@pytest.mark.django_db
def test_slots_for_returns_empty_on_middle_date_of_time_off():
    doctor = DoctorFactory()

    WeeklyScheduleFactory(
        doctor=doctor,
        weekday=WeeklySchedule.Weekday.TUESDAY,
        start_time=time(9, 0),
        end_time=time(10, 0),
        slot_length_minutes=15,
    )

    TimeOffFactory(
        doctor=doctor,
        first_date=date(2027, 1, 4),
        last_date=date(2027, 1, 6),
    )

    assert slots_for(doctor, date(2027, 1, 5)) == []
