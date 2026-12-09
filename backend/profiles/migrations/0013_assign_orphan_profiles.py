"""Profiles must belong to a user (0014 makes the column NOT NULL).

Orphan profiles (user is NULL) are assigned to the first superuser if one exists,
otherwise deleted (their progress rows are deleted with them). No-op when there are none.
"""

from django.db import migrations


def assign_orphans(apps, schema_editor):
    Profile = apps.get_model("profiles", "Profile")
    User = apps.get_model("auth", "User")
    orphans = Profile.objects.filter(user__isnull=True)
    if not orphans.exists():
        return
    owner = User.objects.filter(is_superuser=True).order_by("pk").first()
    if owner is None:
        orphans.delete()
    else:
        orphans.update(user=owner)


class Migration(migrations.Migration):
    dependencies = [
        ("profiles", "0012_remove_continuewatchinglist_continue_watching_movies_and_more"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [migrations.RunPython(assign_orphans, migrations.RunPython.noop)]
