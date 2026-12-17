import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


def mark_completed(apps, schema_editor):
    """Backfill `completed` from old watched_time using the 90 % / 85 % thresholds."""
    ProfileMovie = apps.get_model("profiles", "ProfileMovie")
    ProfileEpisode = apps.get_model("profiles", "ProfileEpisode")
    for obj in ProfileMovie.objects.select_related("movie").iterator():
        duration = obj.movie.duration
        if duration and obj.position >= duration * 0.9:
            ProfileMovie.objects.filter(pk=obj.pk).update(completed=True)
    for obj in ProfileEpisode.objects.select_related("episode").iterator():
        duration = obj.episode.duration
        if duration and obj.position >= duration * 0.85:
            ProfileEpisode.objects.filter(pk=obj.pk).update(completed=True)


class Migration(migrations.Migration):
    dependencies = [
        ("profiles", "0013_assign_orphan_profiles"),
        ("media_management", "0019_catalog_metadata"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.DeleteModel(name="ContinueWatchingList"),
        migrations.AddField(
            model_name="profile",
            name="avatar",
            field=models.CharField(default="violet", max_length=32),
        ),
        migrations.AlterField(
            model_name="profile",
            name="user",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="profiles",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RenameField("profilemovie", "watched_time", "position"),
        migrations.RenameField("profileepisode", "watched_time", "position"),
        migrations.AlterField(
            model_name="profilemovie",
            name="position",
            field=models.IntegerField(default=0, help_text="Seconds."),
        ),
        migrations.AlterField(
            model_name="profileepisode",
            name="position",
            field=models.IntegerField(default=0, help_text="Seconds."),
        ),
        migrations.AddField(
            model_name="profilemovie",
            name="completed",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="profileepisode",
            name="completed",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="profilemovie",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="profileepisode",
            name="updated_at",
            field=models.DateTimeField(auto_now=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.RunPython(mark_completed, migrations.RunPython.noop),
    ]
