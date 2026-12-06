from django.db import migrations, models


def copy_existing_texts(apps, schema_editor):
    Suggestion = apps.get_model("suggestions", "Suggestion")
    for suggestion in Suggestion.objects.all().iterator():
        title = suggestion.title or ""
        description = suggestion.description or ""
        Suggestion.objects.filter(pk=suggestion.pk).update(
            title_ru=title,
            title_en=title,
            title_ka=title,
            description_ru=description,
            description_en=description,
            description_ka=description,
        )


def noop_reverse(apps, schema_editor):
    return None


class Migration(migrations.Migration):

    dependencies = [
        ("suggestions", "0002_suggestion_experience"),
    ]

    operations = [
        migrations.AddField(
            model_name="suggestion",
            name="title_ru",
            field=models.CharField(max_length=200, null=True),
        ),
        migrations.AddField(
            model_name="suggestion",
            name="title_en",
            field=models.CharField(max_length=200, null=True),
        ),
        migrations.AddField(
            model_name="suggestion",
            name="title_ka",
            field=models.CharField(max_length=200, null=True),
        ),
        migrations.AddField(
            model_name="suggestion",
            name="description_ru",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="suggestion",
            name="description_en",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="suggestion",
            name="description_ka",
            field=models.TextField(blank=True, null=True),
        ),
        migrations.RunPython(copy_existing_texts, noop_reverse),
    ]
