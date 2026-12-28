# ClinicDesk Data Model

## Overview

The following diagram describes the planned database structure.
Day 7 implements Department, Doctor, and Patient.
WeeklySchedule, TimeOff, and Appointment are planned for later development.

## Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o| DOCTOR : "has profile"
    USER o|--o| PATIENT : "may have profile"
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
    }

    TIME_OFF {
        bigint id PK
        bigint doctor_id FK
        date start_date
        date end_date
        text reason
    }

    APPOINTMENT {
        bigint id PK
        bigint doctor_id FK
        bigint patient_id FK
        datetime scheduled_at
        varchar status
        decimal consultation_fee
    }
```

## Relationships and deletion policies

| Relationship | on_delete | Reason |
|---|---|---|
| Doctor → User | PROTECT | A user account cannot be deleted while it owns a doctor profile. |
| Doctor → Department | PROTECT | A department cannot be deleted while doctors belong to it. |
| Patient → User | SET_NULL | Preserve the patient record if their login account is deleted. |
| WeeklySchedule → Doctor | CASCADE | A doctor's schedule has no meaning after the doctor profile is deleted. |
| TimeOff → Doctor | CASCADE | A doctor's time-off records are operational records, not patient medical history. |
| Appointment → Doctor | PROTECT | Preserve appointments and their doctor relationship. |
| Appointment → Patient | PROTECT | Preserve appointments and their patient relationship. |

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

## Implementation scope

**Day 7**
- Department
- Doctor
- Patient

**Planned later**
- WeeklySchedule
- TimeOff
- Appointment

The database constraints are intended to protect data integrity even when
validation through Django forms or model methods is bypassed.
