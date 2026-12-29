from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from clinic.models import TimeOff, WeeklySchedule

KATHMANDU_TZ = ZoneInfo("Asia/Kathmandu")


def slots_for(doctor, local_date: date) -> list[datetime]:
    """
    Generate appointment start times for a doctor on a given local date.

    Returns timezone-aware datetimes in Asia/Kathmandu.
    Returns an empty list when the doctor is on time off.
    """
    # Check whether the requested date falls within a time-off period.
    is_on_time_off = TimeOff.objects.filter(
        doctor_id=doctor.pk,
        first_date__lte=local_date,
        last_date__gte=local_date,
    ).exists()

    if is_on_time_off:
        return []

    # Fetch all schedule blocks for this weekday in one query.
    schedules = WeeklySchedule.objects.filter(
        doctor_id=doctor.pk,
        weekday=local_date.weekday(),
    ).order_by("start_time")

    slots = []

    for schedule in schedules:
        current_slot = datetime.combine(
            local_date,
            schedule.start_time,
            tzinfo=KATHMANDU_TZ,
        )

        block_end = datetime.combine(
            local_date,
            schedule.end_time,
            tzinfo=KATHMANDU_TZ,
        )

        slot_duration = timedelta(minutes=schedule.slot_length_minutes)

        while current_slot + slot_duration <= block_end:
            slots.append(current_slot)
            current_slot += slot_duration

    return slots
