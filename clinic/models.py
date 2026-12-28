import calendar
import contextlib
import re
from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone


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
        super().save(*args, **kwargs)

    def full_clean(self, exclude=None, validate_unique=True, validate_constraints=True):
        with contextlib.suppress(ValidationError):
            self.phone = normalise_phone(self.phone)

        super().full_clean(
            exclude=exclude,
            validate_unique=validate_unique,
            validate_constraints=validate_constraints,
        )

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
