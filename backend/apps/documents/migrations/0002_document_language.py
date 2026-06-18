"""Add language field to Document model."""
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('documents', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='document',
            name='language',
            field=models.CharField(default='English', help_text='Detected language of the document', max_length=100),
        ),
    ]
