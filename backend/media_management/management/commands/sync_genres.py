from django.core.management.base import BaseCommand

from media_management import tmdb
from media_management.models import MovieGenre, SeriesGenre


def sync_genres() -> dict:
    """Upsert genres from TMDB (primary key = TMDB id). Returns {'movie': n, 'tv': n}."""
    counts = {}
    for kind, model in (("movie", MovieGenre), ("tv", SeriesGenre)):
        genres = tmdb.genres(kind)
        for genre in genres:
            model.objects.update_or_create(id=genre["id"], defaults={"name": genre["name"]})
        counts[kind] = len(genres)
    return counts


class Command(BaseCommand):
    help = "Synchronise movie and series genres with TMDB (names in TMDB_LANGUAGE)."

    def handle(self, *args, **options):
        try:
            counts = sync_genres()
        except tmdb.TmdbError as exc:
            self.stderr.write(self.style.ERROR(f"TMDB error: {exc}"))
            return
        self.stdout.write(self.style.SUCCESS(f"Genres synchronised: {counts['movie']} movie, {counts['tv']} series."))
