from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0010_city_model'),
        ('suggestions', '0006_suggestion_submitter_email'),
    ]

    operations = [
        migrations.RemoveField(
            model_name='suggestion',
            name='cities',
        ),
        migrations.AddField(
            model_name='suggestion',
            name='city',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='suggestions',
                to='catalog.city',
                verbose_name='Город',
            ),
        ),
    ]
