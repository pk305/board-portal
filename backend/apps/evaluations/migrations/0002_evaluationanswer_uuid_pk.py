"""M09-R1: replace EvaluationAnswer's sequential integer key with a random UUID.

Sequential keys let anyone with database or API access group an anonymous
respondent's answers by consecutive IDs. Nothing references EvaluationAnswer by
foreign key, so the key can be swapped in place.
"""
import uuid

from django.db import migrations, models


def fill_uuids(apps, schema_editor):
    EvaluationAnswer = apps.get_model("evaluations", "EvaluationAnswer")
    for pk in EvaluationAnswer.objects.values_list("pk", flat=True):
        EvaluationAnswer.objects.filter(pk=pk).update(uid=uuid.uuid4())


class Migration(migrations.Migration):

    dependencies = [
        ("evaluations", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="evaluationanswer",
            name="uid",
            field=models.UUIDField(null=True, editable=False),
        ),
        migrations.RunPython(fill_uuids),
        # Swap the key in the database (dropping the old column drops its key constraint),
        # and record the same end state - a UUID "id" primary key - in Django's model state.
        migrations.SeparateDatabaseAndState(
            database_operations=[
                migrations.RunSQL(
                    sql=[
                        "ALTER TABLE evaluations_evaluationanswer DROP COLUMN id",
                        "ALTER TABLE evaluations_evaluationanswer RENAME COLUMN uid TO id",
                        "ALTER TABLE evaluations_evaluationanswer ALTER COLUMN id SET NOT NULL",
                        "ALTER TABLE evaluations_evaluationanswer ADD PRIMARY KEY (id)",
                    ],
                ),
            ],
            state_operations=[
                migrations.RemoveField(model_name="evaluationanswer", name="uid"),
                migrations.AlterField(
                    model_name="evaluationanswer",
                    name="id",
                    field=models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False),
                ),
            ],
        ),
    ]
