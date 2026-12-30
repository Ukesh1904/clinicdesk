
# ClinicDesk Data Model

## Overview

The following diagram describes the implemented database structure for ClinicDesk.
It covers departments, doctors, patients, weekly schedules, time off, and appointments.

## Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o| DOCTOR : "has profile"
    USER o|--o| PATIENT : "may have profile"
    USER ||--o{ APPOINTMENT : "creates"
    DEPARTMENT ||--o{ DOCTOR : "contains"
    DOCTOR ||--o{ WEEKLY_SCHEDULE : "has"
    DOCTOR ||--o{ TIME_OFF : "records"
    DOCTOR ||--o{ APPOINTMENT : "receives"
    PATIENT ||--o{ APPOINTMENT : "books"

    DEPARTMENT {
        bigint id PK
        varchar name UK
        varchar slug UK
        boolean is_active
    }

    DOCTOR {
        bigint id PK
        bigint user_id FK, UK
        bigint department_id FK
        varchar nmc_registration_number UK
        decimal consultation_fee
        text bio
        boolean is_active
    }

    PATIENT {
        bigint id PK
        bigint user_id FK, UK, nullable
        varchar full_name
        varchar phone
        date date_of_birth
        varchar sex
        datetime created_at
        datetime updated_at
    }

    WEEKLY_SCHEDULE {
        bigint id PK
        bigint doctor_id FK
        smallint weekday
        time start_time
        time end_time
        smallint slot_length_minutes
    }

    TIME_OFF {
        bigint id PK
        bigint doctor_id FK
        date first_date
        date last_date
        text reason
    }

    APPOINTMENT {
        bigint id PK
        bigint doctor_id FK
        bigint patient_id FK
        bigint created_by_id FK
        datetime start
        datetime end
        varchar status
        text reason
        datetime created_at
        datetime updated_at
    }
```

## Relationships and deletion policies

| Relationship | on_delete | Reason |
|---|---|---|
| Doctor → User | PROTECT | A user account cannot be deleted while it owns a doctor profile. |
| Doctor → Department | PROTECT | A department cannot be deleted while doctors belong to it. |
| Patient → User | SET_NULL | Preserve the patient record if their login account is deleted. |
| WeeklySchedule → Doctor | PROTECT | Prevent deletion of a doctor while schedule records reference them. |
| TimeOff → Doctor | PROTECT | Prevent deletion of a doctor while time-off records reference them. |
| Appointment → Doctor | PROTECT | Preserve appointments and their doctor relationship. |
| Appointment → Patient | PROTECT | Preserve appointments and their patient relationship. |
| Appointment → User (created_by) | PROTECT | Preserve the user relationship for appointment creation history. |

## Data integrity rules

### Department
- Department names must be unique regardless of letter case.

### Doctor
- Each user can have at most one doctor profile.
- NMC registration numbers contain digits only and are unique.
- Consultation fees must be between NPR 0 and NPR 10,000.

### Patient
- A patient may exist without a user account.
- Phone numbers are stored as exactly 10 digits, starting with 97 or 98.
- Patient names are compared without regard to letter case.
- The combination of full name, phone, and date of birth must be unique.
- Date of birth cannot be in the future or more than 120 years ago.

### WeeklySchedule
- A schedule must end after it starts.
- Slot lengths are restricted to 10, 15, 20, or 30 minutes.
- Schedules must fit within the permitted operating hours of 06:00–21:00.
- A doctor's schedules on the same weekday cannot overlap.
- Schedule duration must be divisible by the slot length.

### TimeOff
- The last date cannot be earlier than the first date.
- Time off applies inclusively to its first and last dates.

### Appointment
- An appointment must end after it starts.
- Appointment statuses are booked, confirmed, checked in, completed, cancelled, and no-show.
- Active appointments cannot overlap for the same doctor.
- Active appointments cannot overlap for the same patient.
- Cancelled appointments do not block a doctor's or patient's time.
- Appointment time ranges use half-open intervals `[start, end)`, allowing one appointment to begin exactly when another ends.
- Appointments store their creation user and timestamps for record history.

## Why appointment constraints belong in the database

Validating appointment availability in Python before saving is not sufficient to prevent double booking. Two requests can arrive at nearly the same time and both check that a doctor or patient has no conflicting appointment. Both requests may pass Python validation because neither transaction has committed its appointment yet. This creates a race condition in which both requests attempt to reserve the same time slot. Database-level exclusion constraints protect against this by checking conflicting ranges as part of the database write operation. PostgreSQL rejects a conflicting insert or update, even when requests execute concurrently. The half-open time range `[start, end)` permits adjacent appointments without treating them as overlapping. Cancelled appointments are excluded from these constraints, so their time slots become available again.

## Implementation scope

**Day 7**
- Department
- Doctor
- Patient

**Day 8**
- WeeklySchedule
- TimeOff
- Appointment slot generation

**Day 9**
- Appointment model
- PostgreSQL exclusion constraints
- Doctor and patient double-booking prevention
- Appointment queryset methods and Kathmandu-local day filtering
