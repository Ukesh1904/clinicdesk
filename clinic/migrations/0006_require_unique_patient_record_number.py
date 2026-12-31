from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("clinic", "0005_populate_patient_record_numbers"),
    ]

    operations = [
        migrations.AlterField(
            model_name="patient",
            name="record_number",
            field=models.PositiveBigIntegerField(
                editable=False,
                unique=True,
            ),
        ),
    ]
