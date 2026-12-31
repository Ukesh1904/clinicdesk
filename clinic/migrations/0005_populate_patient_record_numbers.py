from django.db import migrations


def populate_patient_record_numbers(apps, schema_editor):
    Patient = apps.get_model("clinic", "Patient")
    database = schema_editor.connection.alias

    with schema_editor.connection.cursor() as cursor:
        patients = Patient.objects.using(database).order_by("created_at", "pk").iterator()

        for patient in patients:
            cursor.execute("SELECT nextval('clinic_patient_record_number_seq')")
            patient.record_number = cursor.fetchone()[0]
            patient.save(using=database, update_fields=["record_number"])


def reverse_patient_record_numbers(apps, schema_editor):
    Patient = apps.get_model("clinic", "Patient")
    database = schema_editor.connection.alias

    Patient.objects.using(database).update(record_number=None)


class Migration(migrations.Migration):
    dependencies = [
        ("clinic", "0004_patient_record_number"),
    ]

    operations = [
        # Store the sequence value as an integer, not formatted text.
        # Formatting belongs in the application layer (CD-000123).
        migrations.RunSQL(
            sql="""
                CREATE SEQUENCE clinic_patient_record_number_seq
                START WITH 1
                INCREMENT BY 1
            """,
            reverse_sql="""
                DROP SEQUENCE IF EXISTS clinic_patient_record_number_seq
            """,
        ),
        migrations.RunPython(
            populate_patient_record_numbers,
            reverse_patient_record_numbers,
        ),
    ]
