from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("clinic", "0008_populate_appointment_fees"),
    ]

    operations = [
        migrations.AlterField(
            model_name="appointment",
            name="fee_at_booking",
            field=models.DecimalField(
                decimal_places=2,
                editable=False,
                max_digits=7,
            ),
        ),
    ]
