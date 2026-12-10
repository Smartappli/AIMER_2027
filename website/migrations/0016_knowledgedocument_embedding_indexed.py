from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("website", "0015_study_poisoning_profile")]

    operations = [
        migrations.AddField(
            model_name="knowledgedocument",
            name="embedding_indexed",
            field=models.BooleanField(default=False),
        ),
    ]
