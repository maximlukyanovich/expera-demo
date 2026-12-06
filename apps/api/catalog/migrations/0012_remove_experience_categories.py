from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0011_alter_experience_categories"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="experience",
            name="categories",
        ),
    ]
