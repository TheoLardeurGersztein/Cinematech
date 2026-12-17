import subprocess

from django.core.management.base import BaseCommand

from media_management import library_scan, media_info, streaming
from media_management.management.commands._library_files import label, library_items


class Command(BaseCommand):
    help = (
        "Make files playable in a browser without re-encoding the video: when the video codec is fine but the "
        "audio (or the container) is not, write <name>.remux.mp4 next to the original (kept) with "
        "`-c:v copy -c:a aac` and point the database to it. Video-incompatible files (HEVC...) are only reported."
    )

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Only log what would be done")

    def handle(self, *args, **options):
        dry = options["dry_run"]
        prefix = "[dry-run] " if dry else ""
        remuxed = 0
        for kind, obj, path in library_items():
            decision = media_info.remux_decision(obj.container, obj.video_codec, obj.audio_codec)
            if decision in ("ok", "unknown"):
                continue
            codecs = f"{obj.container}/{obj.video_codec}/{obj.audio_codec or '-'}"
            if decision == "transcode":
                self.stdout.write(f"{prefix}{label(kind, obj)} ({codecs}): video codec not supported by browsers, "
                                  "would need a transcode: not handled, skipped")  # fmt: skip
                continue
            if path is None:
                self.stderr.write(f"missing file, {label(kind, obj)}")
                continue
            copy_audio = obj.audio_codec in ("aac", "mp3", "")
            self.stdout.write(
                f"{prefix}{label(kind, obj)} ({codecs}): remux to {path.stem}{library_scan.REMUX_SUFFIX} "
                f"(video copy, audio {'copy' if copy_audio else 'aac'})"
            )
            if dry:
                continue
            if self.remux(kind, obj, path, copy_audio):
                remuxed += 1
        self.stdout.write(self.style.SUCCESS(f"{prefix}{remuxed} file(s) remuxed."))

    def remux(self, kind, obj, path, copy_audio):
        target = path.with_name(path.stem + library_scan.REMUX_SUFFIX)
        partial = target.with_name(target.name + ".part")
        command = [
            media_info.ffmpeg_exe(), "-y", "-v", "error", "-i", str(path), "-map", "0:v:0", "-map", "0:a:0?",
            "-c:v", "copy", "-c:a", "copy" if copy_audio else "aac", "-sn", "-movflags", "+faststart",
            "-f", "mp4", str(partial),
        ]  # fmt: skip
        try:
            subprocess.run(command, check=True, capture_output=True, timeout=6 * 3600)
        except (OSError, subprocess.SubprocessError) as exc:
            self.stderr.write(f"failed: {label(kind, obj)}: {exc}")
            partial.unlink(missing_ok=True)
            return False
        partial.replace(target)
        info = media_info.probe(target)
        if info is None or not info.container:
            self.stderr.write(f"remuxed file unreadable, original kept: {label(kind, obj)}")
            target.unlink(missing_ok=True)
            return False
        obj.file_path = streaming.resolve_file(kind, str(target))[1]
        obj.container, obj.video_codec, obj.audio_codec = info.container, info.video_codec, info.audio_codec
        if info.duration is not None:
            obj.duration = info.duration
        obj.save(update_fields=["file_path", "container", "video_codec", "audio_codec", "duration"])
        return True
