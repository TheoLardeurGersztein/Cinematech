from django.core.management.base import BaseCommand

from media_management import media_info, subtitles
from media_management.management.commands._library_files import label, library_items


class Command(BaseCommand):
    help = "Extract the embedded text subtitle streams (subrip, ass, mov_text...) of the videos to cached WebVTT."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Extract again streams that are already known")

    def handle(self, *args, **options):
        extracted = 0
        for kind, obj, path in library_items():
            if path is None:
                continue
            info = media_info.probe(path)
            if info is None or not info.subtitle_streams:
                continue
            for message in subtitles.extract_embedded(obj, path, info, force=options["force"]):
                self.stdout.write(f"{label(kind, obj)}: {message}")
                extracted += message.count("extracted")
        self.stdout.write(self.style.SUCCESS(f"{extracted} subtitle track(s) extracted."))
