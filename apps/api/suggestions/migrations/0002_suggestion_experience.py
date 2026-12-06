from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("catalog", "0010_city_model"),
        ("suggestions", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="suggestion",
            name="experience",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="user_suggestions",
                to="catalog.experience",
                verbose_name="Впечатление (если добавлено)",
            ),
        ),
    ]
