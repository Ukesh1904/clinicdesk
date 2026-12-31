import calendar
import contextlib
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.postgres.constraints import ExclusionConstraint
from django.contrib.postgres.fields import DateTimeRangeField, RangeBoundary
from django.contrib.postgres.fields.ranges import RangeOperators
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import connection, models
from django.db.models import F, Func, Q
from django.db.models.functions import Lower
from django.utils import timezone

KATHMANDU_TZ = ZoneInfo("Asia/Kathmandu")


def generate_patient_record_number():
    """Get the next patient record number from PostgreSQL."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT nextval('clinic_patient_record_number_seq')")
        return cursor.fetchone()[0]


def normalise_phone(value):
    """Normalize supported Nepali mobile numbers to 10 digits."""
    if not isinstance(value, str):
        raise ValidationError("Enter a valid Nepali mobile number.")

    phone = re.sub(r"[ -]", "", value.strip())

    if phone.startswith("+977"):
        phone = phone[4:]

    if not re.fullmatch(r"9[78]\d{8}", phone):
        raise ValidationError("Enter a valid 10-digit Nepali mobile number starting with 97 or 98.")

    return phone


class Department(models.Model):
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="clinic_department_name_ci_unique",
            ),
        ]

    def __str__(self):
        return self.name


class Doctor(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="doctor_profile",
    )

    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,
        related_name="doctors",
    )

    nmc_registration_number = models.CharField(
        max_length=20,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[0-9]+$",
                message="NMC registration number must contain digits only.",
            )
        ],
    )

    consultation_fee = models.DecimalField(max_digits=7, decimal_places=2)
    bio = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["user__full_name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(consultation_fee__gte=0) & Q(consultation_fee__lte=10000),
                name="clinic_doctor_fee_range",
            ),
            models.CheckConstraint(
                condition=Q(nmc_registration_number__regex=r"^[0-9]+$"),
                name="clinic_doctor_nmc_digits",
            ),
        ]

    def __str__(self):
        return f"Dr. {self.user.full_name or self.user.email}"


class Patient(models.Model):
    class Sex(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"
        OTHER = "other", "Other"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="patient_profile",
        null=True,
        blank=True,
    )

    record_number = models.PositiveBigIntegerField(
        unique=True,
        editable=False,
    )

    full_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=10)
    date_of_birth = models.DateField()
    sex = models.CharField(max_length=10, choices=Sex.choices)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["full_name"]
        constraints = [
            models.UniqueConstraint(
                Lower("full_name"),
                "phone",
                "date_of_birth",
                name="clinic_patient_identity_unique",
            ),
            models.CheckConstraint(
                condition=Q(phone__regex=r"^(97|98)[0-9]{8}$"),
                name="clinic_patient_phone_valid",
            ),
        ]

    def __str__(self):
        return self.full_name

    def save(self, *args, **kwargs):
        self.phone = normalise_phone(self.phone)

        if self._state.adding and self.record_number is None:
            self.record_number = generate_patient_record_number()

        super().save(*args, **kwargs)

    def full_clean(self, exclude=None, validate_unique=True, validate_constraints=True):
        with contextlib.suppress(ValidationError):
            self.phone = normalise_phone(self.phone)

        super().full_clean(
            exclude=exclude,
            validate_unique=validate_unique,
            validate_constraints=validate_constraints,
        )

    @property
    def formatted_record_number(self):
        if self.record_number is None:
            return None

        return f"CD-{self.record_number:06d}"

    def clean(self):
        super().clean()

        try:
            self.phone = normalise_phone(self.phone)
        except ValidationError as exc:
            raise ValidationError({"phone": exc.messages}) from exc

        today = timezone.localdate()
        cutoff_year = today.year - 120
        cutoff_day = min(
            today.day,
            calendar.monthrange(cutoff_year, today.month)[1],
        )
        earliest_date = date(cutoff_year, today.month, cutoff_day)

        if self.date_of_birth:
            if self.date_of_birth > today:
                raise ValidationError({"date_of_birth": "Date of birth cannot be in the future."})

            if self.date_of_birth < earliest_date:
                raise ValidationError({"date_of_birth": "Patient cannot be older than 120 years."})


class WeeklySchedule(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, "Monday"
        TUESDAY = 1, "Tuesday"
        WEDNESDAY = 2, "Wednesday"
        THURSDAY = 3, "Thursday"
        FRIDAY = 4, "Friday"
        SATURDAY = 5, "Saturday"
        SUNDAY = 6, "Sunday"

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.PROTECT,
        related_name="weekly_schedules",
    )

    weekday = models.IntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_length_minutes = models.PositiveSmallIntegerField()

    class Meta:
        ordering = ["weekday", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=models.F("start_time")),
                name="clinic_schedule_end_after_start",
            ),
            models.CheckConstraint(
                condition=Q(slot_length_minutes__in=[10, 15, 20, 30]),
                name="clinic_schedule_valid_slot_length",
            ),
            models.CheckConstraint(
                condition=Q(start_time__gte=time(6, 0)) & Q(end_time__lte=time(21, 0)),
                name="clinic_schedule_working_hours",
            ),
        ]

    def __str__(self):
        return (
            f"{self.doctor} - {self.get_weekday_display()} "
            f"({self.start_time:%H:%M}-{self.end_time:%H:%M})"
        )

    def clean(self):
        super().clean()

        if not all(
            [
                self.doctor_id,
                self.weekday is not None,
                self.start_time,
                self.end_time,
                self.slot_length_minutes,
            ]
        ):
            return

        if self.end_time <= self.start_time:
            raise ValidationError({"end_time": "End time must be later than start time."})

        if self.start_time < time(6, 0) or self.end_time > time(21, 0):
            raise ValidationError({"start_time": "Schedules must be between 06:00 and 21:00."})

        if self.slot_length_minutes not in [10, 15, 20, 30]:
            raise ValidationError(
                {"slot_length_minutes": "Choose a slot length of 10, 15, 20 or 30 minutes."}
            )

        start_seconds = (
            self.start_time.hour * 3600 + self.start_time.minute * 60 + self.start_time.second
        )
        end_seconds = self.end_time.hour * 3600 + self.end_time.minute * 60 + self.end_time.second
        duration_seconds = end_seconds - start_seconds
        slot_seconds = self.slot_length_minutes * 60

        if duration_seconds % slot_seconds:
            raise ValidationError(
                {"end_time": "Schedule duration must be a whole number of slots."}
            )

        overlapping_schedules = WeeklySchedule.objects.filter(
            doctor_id=self.doctor_id,
            weekday=self.weekday,
            start_time__lt=self.end_time,
            end_time__gt=self.start_time,
        )

        if self.pk:
            overlapping_schedules = overlapping_schedules.exclude(pk=self.pk)

        if overlapping_schedules.exists():
            raise ValidationError(
                {"start_time": "This schedule overlaps another block for this doctor."}
            )


class TimeOff(models.Model):
    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.PROTECT,
        related_name="time_off_periods",
    )

    first_date = models.DateField()
    last_date = models.DateField()
    reason = models.CharField(max_length=255)

    class Meta:
        ordering = ["first_date"]
        constraints = [
            models.CheckConstraint(
                condition=Q(last_date__gte=models.F("first_date")),
                name="clinic_time_off_valid_date_range",
            ),
        ]

    def __str__(self):
        return f"{self.doctor} - {self.first_date} to {self.last_date}"


class AppointmentQuerySet(models.QuerySet):
    """Query helpers for appointment availability and scheduling."""

    def active(self):
        """Return appointments that have not been cancelled."""
        return self.exclude(status=Appointment.Status.CANCELLED)

    def upcoming(self, now):
        """Return active appointments starting at or after the given instant."""
        return self.active().filter(start__gte=now)

    def overlapping(self, start, end):
        """Return active appointments that overlap the supplied interval."""
        return self.active().filter(start__lt=end, end__gt=start)

    def for_local_day(self, local_date):
        """Return appointments starting within a Kathmandu calendar day."""
        day_start = datetime.combine(local_date, time.min, tzinfo=KATHMANDU_TZ)
        next_day_start = datetime.combine(
            local_date + timedelta(days=1),
            time.min,
            tzinfo=KATHMANDU_TZ,
        )

        return self.filter(
            start__gte=day_start,
            start__lt=next_day_start,
        )


class Appointment(models.Model):
    class Status(models.TextChoices):
        BOOKED = "booked", "Booked"
        CONFIRMED = "confirmed", "Confirmed"
        CHECKED_IN = "checked_in", "Checked in"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"
        NO_SHOW = "no_show", "No show"

    patient = models.ForeignKey(
        Patient,
        on_delete=models.PROTECT,
        related_name="appointments",
    )

    doctor = models.ForeignKey(
        Doctor,
        on_delete=models.PROTECT,
        related_name="appointments",
    )

    fee_at_booking = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        editable=False,
    )

    start = models.DateTimeField()
    end = models.DateTimeField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.BOOKED,
    )

    reason = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_appointments",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = AppointmentQuerySet.as_manager()

    class Meta:
        ordering = ["start"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end__gt=F("start")),
                name="clinic_appointment_end_after_start",
            ),
            ExclusionConstraint(
                name="clinic_appointment_doctor_no_overlap",
                expressions=[
                    ("doctor", RangeOperators.EQUAL),
                    (
                        Func(
                            F("start"),
                            F("end"),
                            RangeBoundary(),
                            function="TSTZRANGE",
                            output_field=DateTimeRangeField(),
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=~Q(status="cancelled"),
            ),
            ExclusionConstraint(
                name="clinic_appointment_patient_no_overlap",
                expressions=[
                    ("patient", RangeOperators.EQUAL),
                    (
                        Func(
                            F("start"),
                            F("end"),
                            RangeBoundary(),
                            function="TSTZRANGE",
                            output_field=DateTimeRangeField(),
                        ),
                        RangeOperators.OVERLAPS,
                    ),
                ],
                condition=~Q(status="cancelled"),
            ),
        ]
        indexes = [
            models.Index(
                fields=["doctor", "start"],
                name="clinic_appt_doctor_start_idx",
            ),
            models.Index(
                fields=["patient", "start"],
                name="clinic_appt_patient_start_idx",
            ),
        ]

    def __str__(self):
        return f"{self.patient} - {self.doctor} - {self.start:%Y-%m-%d %H:%M}"

    def save(self, *args, **kwargs):
        if self._state.adding and self.fee_at_booking is None:
            self.fee_at_booking = self.doctor.consultation_fee

        super().save(*args, **kwargs)
