from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Destination",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=120)),
                ("interest_type", models.CharField(choices=[
                    ("beach", "Beach"),
                    ("hill", "Hill"),
                    ("heritage", "Heritage"),
                    ("adventure", "Adventure"),
                    ("city", "City"),
                ], max_length=20)),
                ("base_cost_per_day", models.PositiveIntegerField()),
                ("ideal_days", models.PositiveIntegerField()),
                ("pace", models.CharField(choices=[
                    ("relaxed", "Relaxed"),
                    ("balanced", "Balanced"),
                    ("fast", "Fast"),
                ], max_length=20)),
                ("travel_mode", models.CharField(max_length=80)),
                ("highlights", models.TextField(help_text="Comma-separated list of highlights")),
                ("hotel_name", models.CharField(max_length=120)),
                ("hotel_price_per_night", models.PositiveIntegerField()),
                ("hotel_rating", models.DecimalField(decimal_places=1, max_digits=3)),
                ("food_tips", models.CharField(max_length=200)),
                ("safety_tips", models.CharField(max_length=200)),
                ("active", models.BooleanField(default=True)),
            ],
            options={
                "ordering": ["name"],
            },
        ),
    ]
