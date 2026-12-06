import uuid

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0013_experience_available_months_and_remove_periods"),
    ]

    operations = [
        migrations.AddField(
            model_name="category",
            name="icon",
            field=models.CharField(blank=True, max_length=16, verbose_name="Иконка (emoji)"),
        ),
        migrations.AddField(
            model_name="subcategory",
            name="icon",
            field=models.CharField(blank=True, max_length=16, verbose_name="Иконка (emoji)"),
        ),
        migrations.CreateModel(
            name="Tag",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("slug", models.SlugField(unique=True)),
                ("title_ru", models.CharField(max_length=120, verbose_name="Название (RU)")),
                ("title_en", models.CharField(max_length=120, verbose_name="Название (EN)")),
                ("title_ka", models.CharField(blank=True, max_length=120, verbose_name="Название (KA)")),
                ("icon", models.CharField(blank=True, max_length=16, verbose_name="Иконка (emoji)")),
                ("is_active", models.BooleanField(default=True)),
                ("sort_order", models.IntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={
                "verbose_name": "Тег",
                "verbose_name_plural": "Теги",
                "ordering": ["sort_order", "title_ru", "slug"],
            },
        ),
        migrations.CreateModel(
            name="ExperienceTag",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                (
                    "experience",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="experience_tags",
                        to="catalog.experience",
                        verbose_name="Впечатление",
                    ),
                ),
                (
                    "tag",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="tag_experiences",
                        to="catalog.tag",
                        verbose_name="Тег",
                    ),
                ),
            ],
            options={
                "verbose_name": "Связь впечатление-тег",
                "verbose_name_plural": "Связи впечатление-тег",
                "db_table": "experience_tags",
                "unique_together": {("experience", "tag")},
            },
        ),
        migrations.AddField(
            model_name="experience",
            name="tags",
            field=models.ManyToManyField(blank=True, related_name="experiences", through="catalog.ExperienceTag", to="catalog.tag", verbose_name="Теги"),
        ),
    ]
