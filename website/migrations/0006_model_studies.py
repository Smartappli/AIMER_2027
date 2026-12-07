import django.db.models.deletion
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('website', '0005_hospital_teams'),
    ]

    operations = [
        migrations.CreateModel(
            name='StudySite',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('position', models.PositiveIntegerField()),
                ('declined', models.BooleanField(default=False)),
            ],
            options={
                'ordering': ['position'],
            },
        ),
        migrations.AddField(
            model_name='imagingjob',
            name='aggregate',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='imagingjob',
            name='checkpoint_shared',
            field=models.BooleanField(default=False, editable=False),
        ),
        migrations.AddField(
            model_name='imagingjob',
            name='dataset',
            field=models.SlugField(blank=True, max_length=80),
        ),
        migrations.AddField(
            model_name='imagingjob',
            name='iteration',
            field=models.PositiveSmallIntegerField(default=1),
        ),
        migrations.AddField(
            model_name='imagingjob',
            name='parent_model',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='adaptations', to='website.imagingjob'),
        ),
        migrations.AlterField(
            model_name='imagingjob',
            name='state',
            field=models.CharField(choices=[('upload', 'Transfert'), ('queued', 'En attente'), ('running', 'En cours'), ('done', 'Terminé'), ('failed', 'Échec'), ('cancelled', 'Annulé')], default='upload', max_length=10),
        ),
        migrations.AlterField(
            model_name='imagingjob',
            name='task',
            field=models.CharField(choices=[('segment', 'Entraînement de segmentation'), ('count', 'Comptage d’instances'), ('federated', 'Entraînement fédéré'), ('train_counter', 'Entraînement du modèle de comptage')], max_length=16),
        ),
        migrations.CreateModel(
            name='ModelStudy',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=100)),
                ('mode', models.CharField(choices=[('individual', 'Versions individuelles'), ('successive', 'Modèle commun successif'), ('average', 'Moyenne fédérée Flower')], max_length=12)),
                ('created', models.DateTimeField(auto_now_add=True)),
                ('rounds', models.PositiveSmallIntegerField(default=1)),
                ('cancelled', models.BooleanField(default=False)),
                ('seed', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='model_studies', to='website.imagingjob')),
            ],
        ),
        migrations.AddField(
            model_name='imagingjob',
            name='model_study',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='training_jobs', to='website.modelstudy'),
        ),
        migrations.AddConstraint(
            model_name='imagingjob',
            constraint=models.UniqueConstraint(condition=models.Q(('aggregate', True)), fields=('model_study', 'iteration'), name='one_aggregate_per_study_round'),
        ),
        migrations.AddField(
            model_name='studysite',
            name='job',
            field=models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name='study_site', to='website.imagingjob'),
        ),
        migrations.AddField(
            model_name='studysite',
            name='study',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='sites', to='website.modelstudy'),
        ),
        migrations.AddField(
            model_name='studysite',
            name='tenant',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='study_invitations', to='website.client'),
        ),
        migrations.AddConstraint(
            model_name='studysite',
            constraint=models.UniqueConstraint(fields=('study', 'tenant'), name='unique_study_site'),
        ),
        migrations.AddConstraint(
            model_name='studysite',
            constraint=models.UniqueConstraint(fields=('study', 'position'), name='unique_study_position'),
        ),
    ]
