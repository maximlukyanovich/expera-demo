from django.db import migrations, models
import django.db.models.deletion
import uuid


def forwards(apps, schema_editor):
    City = apps.get_model("catalog", "City")
    Experience = apps.get_model("catalog", "Experience")

    seed = [
        ("tbilisi", "Tbilisi"),
        ("batumi", "Batumi"),
    ]

    city_by_slug = {}
    for slug, title in seed:
        city, _ = City.objects.get_or_create(
            slug=slug,
            defaults={
                "title": title,
                "is_active": True,
            },
        )
        city_by_slug[slug] = city

    for experience in Experience.objects.all():
        if experience.city in city_by_slug:
            experience.city_ref = city_by_slug[experience.city]
            experience.save(update_fields=["city_ref"])


def backwards(apps, schema_editor):
    City = apps.get_model("catalog", "City")
    Experience = apps.get_model("catalog", "Experience")

    city_by_id = {city.id: city.slug for city in City.objects.all()}

    for experience in Experience.objects.all():
        if experience.city_ref_id in city_by_id:
            experience.city = city_by_id[experience.city_ref_id]
            experience.save(update_fields=["city"])


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0009_experience_meeting_point_coords"),
    ]

    operations = [
        migrations.CreateModel(
            name="City",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("slug", models.SlugField(unique=True)),
                ("title", models.CharField(max_length=120)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Город",
                "verbose_name_plural": "Города",
                "ordering": ["title"],
            },
        ),
        migrations.AddField(
            model_name="experience",
            name="city_ref",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="experiences",
                to="catalog.city",
                verbose_name="Город",
            ),
        ),
        migrations.RunPython(forwards, backwards),
        migrations.RemoveField(
            model_name="experience",
            name="city",
        ),
        migrations.RenameField(
            model_name="experience",
            old_name="city_ref",
            new_name="city",
        ),
        migrations.AlterField(
            model_name="experience",
            name="city",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="experiences",
                to="catalog.city",
                verbose_name="Город",
            ),
        ),
    ]
