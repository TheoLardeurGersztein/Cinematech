"""Data fixes required before the unique constraints of 0019 can be applied.

Safe on an empty database. On existing data:
- movies without title get "Sans titre";
- empty-string file paths become NULL;
- when several movies/episodes share a file_path, or several series share a tmdb_id, only the
  oldest keeps it (the others get NULL);
- duplicated (series, season, episode) rows are deleted, keeping the oldest one.
"""

from django.db import migrations
from django.db.models import Count, Min


def _null_duplicates(model, field):
    if field == "file_path":
        model.objects.filter(file_path="").update(file_path=None)
    duplicated = (
        model.objects.exclude(**{f"{field}__isnull": True})
        .values(field)
        .annotate(n=Count("pk"), first=Min("pk"))
        .filter(n__gt=1)
    )
    for row in duplicated:
        model.objects.filter(**{field: row[field]}).exclude(pk=row["first"]).update(**{field: None})


def cleanup(apps, schema_editor):
    Movie = apps.get_model("media_management", "Movie")
    Series = apps.get_model("media_management", "Series")
    Episode = apps.get_model("media_management", "Episode")

    Movie.objects.filter(title__isnull=True).update(title="Sans titre")
    Movie.objects.filter(title="").update(title="Sans titre")
    _null_duplicates(Movie, "file_path")
    _null_duplicates(Episode, "file_path")
    _null_duplicates(Series, "tmdb_id")

    duplicated = (
        Episode.objects.values("series_id", "season_number", "episode_number")
        .annotate(n=Count("pk"), first=Min("pk"))
        .filter(n__gt=1)
    )
    for row in duplicated:
        Episode.objects.filter(
            series_id=row["series_id"],
            season_number=row["season_number"],
            episode_number=row["episode_number"],
        ).exclude(pk=row["first"]).delete()


class Migration(migrations.Migration):
    dependencies = [("media_management", "0017_delete_downloading_movie")]

    operations = [migrations.RunPython(cleanup, migrations.RunPython.noop)]
