"""Demo data for local development: users, profiles, catalog (from a committed fixture) and progress.

Works offline. DEV ONLY: users get trivial passwords set with set_password(), which intentionally
bypasses the password validators.
"""

import json
import re
import subprocess
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from media_management import media_info, streaming, subtitles
from media_management.models import Episode, Movie, MovieGenre, Series, SeriesGenre, Subtitle
from media_management.tmdb import parse_date
from profiles.models import Profile, ProfileEpisode, ProfileMovie
from profiles.services import effective_duration, save_progress

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "demo_catalog.json"
MOVIE_SECONDS = 60
EPISODE_SECONDS = 40
SUBTITLED_MOVIES = 2  # the first demo movies and the first episode get a French demo subtitle

USERS = {
    "theo": {"password": "theotheo", "staff": True, "profiles": [("Theo", "violet"), ("Enfants", "vert")]},
    "helo": {"password": "helohelo", "staff": False, "profiles": [("Helo", "rose")]},
}

# profile name -> movies [(title fragment, percent or "done")], episodes [(series, season, episode, percent or "done")]
PROGRESS = {
    "Theo": {
        "movies": [
            ("Nosferatu", "done"),
            ("Pulp Fiction", "done"),
            ("Matrix", 35),
            ("Inception", 60),
            ("Interstellar", 20),
        ],
        "episodes": [("Breaking Bad", 1, 1, "done"), ("Breaking Bad", 1, 2, 50)],
    },
    "Enfants": {"movies": [("Le Roi lion", 40)], "episodes": []},
    "Helo": {
        "movies": [("Shrek", "done"), ("Alien", 50), ("Parasite", 10)],
        "episodes": [("Arcane", 1, n, "done") for n in (1, 2, 3, 4)] + [("Avatar", 1, 1, 70)],
    },
}


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "media"


def generate_video(path: Path, seconds: int, frequency: int) -> None:
    import imageio_ffmpeg

    path.parent.mkdir(parents=True, exist_ok=True)
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
        "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=15",
        "-f", "lavfi", "-i", f"sine=frequency={frequency}:sample_rate=22050",
        "-t", str(seconds), "-c:v", "libx264", "-preset", "ultrafast", "-b:v", "80k", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "32k", "-movflags", "+faststart", str(path),
    ]  # fmt: skip
    subprocess.run(command, check=True, timeout=300)


class Command(BaseCommand):
    help = "Create demo users (theo, helo), profiles, a TMDB-based catalog and watch progress. Idempotent."

    def add_arguments(self, parser):
        parser.add_argument("--with-media", action="store_true", help="Generate small synthetic videos")
        parser.add_argument("--reset", action="store_true", help="Remove the demo data first")
        parser.add_argument("--force", action="store_true", help="Run even when DEBUG is false")

    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force"]:
            raise CommandError("seed_demo only runs with DJANGO_DEBUG=true (or --force).")
        catalog = json.loads(FIXTURE.read_text(encoding="utf-8"))
        with transaction.atomic():
            if options["reset"]:
                self.reset(catalog)
            self.seed_users()
            self.seed_catalog(catalog)
        if options["with_media"]:
            self.seed_media(catalog)
        with transaction.atomic():
            self.seed_progress()
        self.stdout.write(
            self.style.SUCCESS(
                f"Demo ready: {Movie.objects.count()} movies, {Series.objects.count()} series, "
                f"{Episode.objects.count()} episodes. Users: theo (staff), helo."
            )
        )

    # --- reset ---------------------------------------------------------------------------------
    def reset(self, catalog):
        get_user_model().objects.filter(username__in=USERS).delete()
        movie_ids = [m["tmdb_id"] for m in catalog["movies"]]
        series_ids = [s["tmdb_id"] for s in catalog["series"]]
        for kind, qs in (("movie", Movie.objects.filter(tmdb_id__in=movie_ids)),
                         ("episode", Episode.objects.filter(series__tmdb_id__in=series_ids))):  # fmt: skip
            for file_path in qs.exclude(file_path=None).values_list("file_path", flat=True):
                resolved = streaming.resolve_file(kind, file_path)
                if resolved and resolved[0].is_file():
                    resolved[0].unlink()
        Movie.objects.filter(tmdb_id__in=movie_ids).delete()
        Series.objects.filter(tmdb_id__in=series_ids).delete()
        self.stdout.write("Demo data removed.")

    # --- users and profiles --------------------------------------------------------------------
    def seed_users(self):
        User = get_user_model()
        for username, spec in USERS.items():
            user, _ = User.objects.get_or_create(username=username)
            user.set_password(spec["password"])  # dev only: bypasses the validators on purpose
            user.is_staff = user.is_superuser = spec["staff"]
            user.save()
            for name, avatar in spec["profiles"]:
                Profile.objects.get_or_create(user=user, name=name, defaults={"avatar": avatar})

    # --- catalog -------------------------------------------------------------------------------
    def seed_catalog(self, catalog):
        for kind, model in (("movie", MovieGenre), ("tv", SeriesGenre)):
            for genre in catalog["genres"][kind]:
                model.objects.update_or_create(id=genre["id"], defaults={"name": genre["name"]})
        now = timezone.now()
        for index, data in enumerate(catalog["movies"]):
            movie, created = Movie.objects.update_or_create(
                tmdb_id=data["tmdb_id"],
                defaults={
                    "title": data["title"],
                    "release_date": parse_date(data["release_date"]),
                    "synopsis": data["overview"],
                    "poster": data["poster"],
                    "backdrop": data["backdrop"],
                    "runtime": data["runtime"],
                    "vote_average": data["vote_average"],
                    "original_language": data["original_language"],
                },
            )
            if created:
                movie.added_at = now - timedelta(hours=index)
                movie.save(update_fields=["added_at"])
            movie.genres.set(MovieGenre.objects.filter(id__in=data["genre_ids"]))
        for index, data in enumerate(catalog["series"]):
            series, created = Series.objects.update_or_create(
                tmdb_id=data["tmdb_id"],
                defaults={
                    "title": data["title"],
                    "first_air_date": parse_date(data["first_air_date"]),
                    "synopsis": data["overview"],
                    "poster": data["poster"],
                    "backdrop": data["backdrop"],
                    "vote_average": data["vote_average"],
                    "original_language": data["original_language"],
                    "number_of_seasons": data["number_of_seasons"],
                    "number_of_episodes": data["number_of_episodes"],
                },
            )
            if created:
                series.added_at = now - timedelta(hours=index)
                series.save(update_fields=["added_at"])
            series.genres.set(SeriesGenre.objects.filter(id__in=data["genre_ids"]))
            for season in data["seasons"]:
                for ep in season["episodes"]:
                    Episode.objects.update_or_create(
                        series=series,
                        season_number=season["season_number"],
                        episode_number=ep["episode_number"],
                        defaults={
                            "title": ep["title"],
                            "overview": ep["overview"],
                            "runtime": ep["runtime"],
                            "release_date": parse_date(ep["release_date"]),
                        },
                    )

    # --- synthetic media -----------------------------------------------------------------------
    def seed_media(self, catalog):
        jobs = []  # (model instance, kind, relative path, seconds)
        for movie in Movie.objects.filter(tmdb_id__in=[m["tmdb_id"] for m in catalog["movies"]]).order_by("id"):
            year = movie.release_date.year if movie.release_date else "x"
            jobs.append((movie, "movie", f"{slugify(movie.title)}-{year}.mp4", MOVIE_SECONDS))
        episodes = Episode.objects.filter(series__tmdb_id__in=[s["tmdb_id"] for s in catalog["series"]])
        for episode in episodes.select_related("series"):
            name = f"{slugify(episode.series.title)}/S{episode.season_number:02d}E{episode.episode_number:02d}.mp4"
            jobs.append((episode, "episode", name, EPISODE_SECONDS))

        def build(item):
            index, (obj, kind, rel, seconds) = item
            path = streaming.base_dir(kind) / rel
            if not path.is_file():
                generate_video(path, seconds, 220 + (index % 12) * 40)
            return obj, rel, media_info.probe(path)

        self.stdout.write(f"Generating {len(jobs)} synthetic videos (existing ones are kept)...")
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(build, enumerate(jobs)))
        for obj, rel, info in results:
            obj.file_path = rel
            if info is not None:
                obj.duration = info.duration
                obj.container, obj.video_codec, obj.audio_codec = info.container, info.video_codec, info.audio_codec
            obj.save(update_fields=["file_path", "duration", "container", "video_codec", "audio_codec"])
        self.seed_subtitles([job[0] for job in jobs if job[1] == "movie"][:SUBTITLED_MOVIES], jobs)

    def seed_subtitles(self, movies, jobs):
        episodes = [job[0] for job in jobs if job[1] == "episode"][:1]
        for obj in movies + episodes:
            seconds = MOVIE_SECONDS if isinstance(obj, Movie) else EPISODE_SECONDS
            cues = []
            for number, start in enumerate(range(0, seconds - 3, 4), start=1):
                cue = f"{number}\n00:00:{start:02d},000 --> 00:00:{start + 3:02d},500\n"
                cues.append(cue + f"Sous-titre de démonstration n°{number}\n{obj}")
            vtt = subtitles.srt_to_vtt("\n\n".join(cues))
            subtitles.store_subtitle(obj, "fr", "Français", Subtitle.SIDECAR, subtitles.DEMO_REF, vtt)
        self.stdout.write(f"French demo subtitles: {len(movies)} movie(s), {len(episodes)} episode(s).")

    # --- progress ------------------------------------------------------------------------------
    def seed_progress(self):
        for profile_name, spec in PROGRESS.items():
            profile = Profile.objects.filter(name=profile_name, user__username__in=USERS).first()
            if profile is None:
                continue
            ProfileMovie.objects.filter(profile=profile).delete()
            ProfileEpisode.objects.filter(profile=profile).delete()
            for title, value in spec["movies"]:
                movie = Movie.objects.filter(title__icontains=title).first()
                if movie is not None:
                    self._save(profile, movie, value)
            for title, season, number, value in spec["episodes"]:
                episode = Episode.objects.filter(
                    series__title__icontains=title, season_number=season, episode_number=number
                ).first()
                if episode is not None:
                    self._save(profile, episode, value)

    @staticmethod
    def _save(profile, target, value):
        if value == "done":
            save_progress(profile, target, None, True)
            return
        duration = effective_duration(target.duration, target.runtime) or 1
        save_progress(profile, target, int(duration * value / 100), None)
