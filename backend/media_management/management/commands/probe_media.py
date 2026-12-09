from django.core.management.base import BaseCommand

from media_management import media_info
from media_management.management.commands._library_files import label, library_items


class Command(BaseCommand):
    help = "Analyse the video files (container, codecs, duration) of movies and episodes already in the database."

    def add_arguments(self, parser):
        parser.add_argument("--missing-only", action="store_true", help="Only files without container info")

    def handle(self, *args, **options):
        done = failed = skipped = 0
        for kind, obj, path in library_items():
            if options["missing_only"] and obj.container is not None:
                skipped += 1
                continue
            if path is None:
                self.stderr.write(f"missing file, {label(kind, obj)}")
                failed += 1
                continue
            info = media_info.probe(path)
            if info is None:
                self.stderr.write(f"unreadable, {label(kind, obj)}")
                failed += 1
                continue
            obj.container, obj.video_codec, obj.audio_codec = info.container, info.video_codec, info.audio_codec
            fields = ["container", "video_codec", "audio_codec"]
            if info.duration is not None and info.duration != obj.duration:
                obj.duration = info.duration
                fields.append("duration")
            obj.save(update_fields=fields)
            compatible = media_info.browser_compatible(info.container, info.video_codec, info.audio_codec)
            self.stdout.write(
                f"{label(kind, obj)} -> {info.container}/{info.video_codec}/{info.audio_codec or '-'}"
                f" browser_compatible={compatible}"
            )
            done += 1
        self.stdout.write(self.style.SUCCESS(f"Probed {done}, skipped {skipped}, failed {failed}."))
