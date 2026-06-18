"""Add multi-document support to ChatSession."""
import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('chat', '0001_initial'),
        ('documents', '0002_document_language'),
    ]

    operations = [
        migrations.AlterField(
            model_name='chatsession',
            name='document',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='chat_sessions',
                to='documents.document',
            ),
        ),
        migrations.AddField(
            model_name='chatsession',
            name='documents',
            field=models.ManyToManyField(
                blank=True,
                related_name='chat_sessions_multi',
                to='documents.document',
            ),
        ),
    ]
