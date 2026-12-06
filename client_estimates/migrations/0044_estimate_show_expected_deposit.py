from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("client_estimates", "0043_event_schedule"),
    ]

    operations = [
        migrations.AddField(
            model_name="estimate",
            name="show_expected_deposit",
            field=models.BooleanField(
                default=True,
                help_text="Shows the expected deposit line on the printed totals page.",
                verbose_name="Show expected deposit",
            ),
        ),
    ]
