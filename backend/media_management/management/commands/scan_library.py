from django.core.management.base import BaseCommand

from media_management import library_scan


class Command(BaseCommand):
    help = (
        "Import video files from MEDIA_MOVIES_DIR / MEDIA_SERIES_DIR: parse names with guessit, "
        "match on TMDB, measure durations. Idempotent."
    )

    def add_arguments(self, parser):
        parser.add_argument("--movies", action="store_true", help="Scan movies only")
        parser.add_argument("--series", action="store_true", help="Scan series only")
        parser.add_argument("--dry-run", action="store_true", help="Report what would happen, write nothing")

    def handle(self, *args, **options):
        both = not options["movies"] and not options["series"]
        dry = options["dry_run"]
        prefix = "[dry-run] " if dry else ""
        if both or options["movies"]:
            self.stdout.write(library_scan.scan_movies(dry_run=dry).summary(prefix + "Movies"))
        if both or options["series"]:
            self.stdout.write(library_scan.scan_series(dry_run=dry).summary(prefix + "Series"))
