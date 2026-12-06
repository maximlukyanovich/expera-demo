from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ("catalog", "0010_city_model"),
    ]

    operations = [
        migrations.CreateModel(
            name="Suggestion",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("title", models.CharField(max_length=200)),
                ("title_normalized", models.CharField(db_index=True, max_length=200)),
                ("description", models.TextField(blank=True)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("new", "New"),
                            ("review", "Review"),
                            ("planned", "Planned"),
                            ("added", "Added"),
                            ("rejected", "Rejected"),
                        ],
                        default="new",
                        max_length=20,
                    ),
                ),
                (
                    "source",
                    models.CharField(
                        choices=[
                            ("user_submitted", "User submitted"),
                            ("admin_seeded", "Admin seeded"),
                        ],
                        default="user_submitted",
                        max_length=20,
                    ),
                ),
                ("is_public", models.BooleanField(default=False)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "categories",
                    models.ManyToManyField(
                        blank=True,
                        related_name="suggestions",
                        to="catalog.category",
                        verbose_name="Категории",
                    ),
                ),
                (
                    "cities",
                    models.ManyToManyField(
                        blank=True,
                        related_name="suggestions",
                        to="catalog.city",
                        verbose_name="Города",
                    ),
                ),
            ],
            options={
                "verbose_name": "Запрос пользователя",
                "verbose_name_plural": "Запросы пользователей",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="SuggestionVote",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("anon_id", models.CharField(max_length=36)),
                ("ip_hash", models.CharField(max_length=64)),
                ("ua_hash", models.CharField(max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "suggestion",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="votes",
                        to="suggestions.suggestion",
                    ),
                ),
            ],
            options={
                "verbose_name": "Голос интереса",
                "verbose_name_plural": "Голоса интереса",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="suggestionvote",
            index=models.Index(fields=["suggestion", "anon_id", "created_at"], name="suggestion_anon_created_idx"),
        ),
        migrations.AddIndex(
            model_name="suggestionvote",
            index=models.Index(fields=["ip_hash", "created_at"], name="suggestion_ip_created_idx"),
        ),
    ]
