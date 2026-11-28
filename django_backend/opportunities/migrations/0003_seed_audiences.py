from django.db import migrations


AUDIENCES = [
    ("everyone", "Everyone"),
    ("students", "Students"),
    ("refugees", "Refugees"),
    ("displaced-people", "Displaced people"),
    ("early-career", "Early-career applicants"),
    ("professionals", "Professionals"),
    ("entrepreneurs", "Entrepreneurs"),
    ("researchers", "Researchers"),
]


def seed_audiences(apps, schema_editor):
    Audience = apps.get_model("opportunities", "Audience")
    Audience.objects.using(schema_editor.connection.alias).bulk_create(
        [
            Audience(slug=slug, name=name, display_order=index)
            for index, (slug, name) in enumerate(AUDIENCES)
        ],
        ignore_conflicts=True,
    )


def unseed_audiences(apps, schema_editor):
    Audience = apps.get_model("opportunities", "Audience")
    Audience.objects.using(schema_editor.connection.alias).filter(
        slug__in=[slug for slug, _ in AUDIENCES]
    ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("opportunities", "0002_audience_opportunity_audiences"),
    ]

    operations = [
        migrations.RunPython(seed_audiences, unseed_audiences),
    ]
