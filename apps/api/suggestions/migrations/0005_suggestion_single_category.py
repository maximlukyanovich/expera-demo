from django.db import migrations, models
import django.db.models.deletion


def copy_first_category_to_fk(apps, schema_editor):
    Suggestion = apps.get_model("suggestions", "Suggestion")
    through_model = Suggestion.categories.through

    first_category_by_suggestion_id = {}
    for suggestion_id, category_id in through_model.objects.order_by(
        "suggestion_id",
        "id",
    ).values_list("suggestion_id", "category_id"):
        if suggestion_id not in first_category_by_suggestion_id:
            first_category_by_suggestion_id[suggestion_id] = category_id

    for suggestion_id, category_id in first_category_by_suggestion_id.items():
        Suggestion.objects.filter(pk=suggestion_id).update(category_id=category_id)


def noop_reverse(apps, schema_editor):
    return None


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0010_city_model"),
        ("suggestions", "0004_rename_suggestion_anon_created_idx_suggestions_suggest_8cd00f_idx_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="suggestion",
            name="category",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="suggestions_single",
                to="catalog.category",
                verbose_name="Категория",
            ),
        ),
        migrations.RunPython(copy_first_category_to_fk, noop_reverse),
        migrations.RemoveField(
            model_name="suggestion",
            name="categories",
        ),
        migrations.AlterField(
            model_name="suggestion",
            name="category",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="suggestions",
                to="catalog.category",
                verbose_name="Категория",
            ),
        ),
    ]
