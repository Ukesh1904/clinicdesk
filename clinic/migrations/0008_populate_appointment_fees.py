from django.db import migrations
from django.db.models import OuterRef, Subquery


def populate_appointment_fees(apps, schema_editor):
    Appointment = apps.get_model("clinic", "Appointment")
    Doctor = apps.get_model("clinic", "Doctor")

    database = schema_editor.connection.alias

    doctor_fee = (
        Doctor.objects.using(database)
        .filter(
            pk=OuterRef("doctor_id"),
        )
        .values("consultation_fee")[:1]
    )

    Appointment.objects.using(database).update(
        fee_at_booking=Subquery(doctor_fee),
    )


def reverse_appointment_fees(apps, schema_editor):
    Appointment = apps.get_model("clinic", "Appointment")

    database = schema_editor.connection.alias

    Appointment.objects.using(database).update(
        fee_at_booking=None,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("clinic", "0007_appointment_fee_at_booking"),
    ]

    operations = [
        migrations.RunPython(
            populate_appointment_fees,
            reverse_appointment_fees,
        ),
    ]
