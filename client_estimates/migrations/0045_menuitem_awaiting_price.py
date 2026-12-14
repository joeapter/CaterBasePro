from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("client_estimates", "0044_estimate_show_expected_deposit"),
    ]

    operations = [
        migrations.AddField(
            model_name="menuitem",
            name="awaiting_price",
            field=models.BooleanField(
                default=False,
                help_text=(
                    "Package-only item with no price yet. Hidden from the regular estimate menu "
                    "(it can still be used in preset menus). Cleared automatically once a cost is entered."
                ),
                verbose_name="Awaiting price",
            ),
        ),
        migrations.CreateModel(
            name="AwaitingPriceMenuItem",
            fields=[],
            options={
                "verbose_name": "Menu item awaiting price",
                "verbose_name_plural": "Menu items awaiting prices",
                "proxy": True,
                "indexes": [],
                "constraints": [],
            },
            bases=("client_estimates.menuitem",),
        ),
    ]
