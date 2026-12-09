import unicodedata

from django.db import models
from django.utils import timezone


def normalize_text(value: str) -> str:
    """Lower-case and strip accents, used for accent-insensitive search."""
    decomposed = unicodedata.normalize("NFKD", value or "")
    return "".join(char for char in decomposed if not unicodedata.combining(char)).casefold()


class MovieGenre(models.Model):
    """Primary key = TMDB genre id (filled by `sync_genres`)."""

    name = models.CharField(max_length=50)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class SeriesGenre(models.Model):
    """Primary key = TMDB genre id (filled by `sync_genres`)."""

    name = models.CharField(max_length=50)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Movie(models.Model):
    tmdb_id = models.IntegerField(unique=True, null=True, blank=True)
    title = models.CharField(max_length=255)
    search_title = models.CharField(max_length=255, blank=True, default="", editable=False)
    director = models.CharField(max_length=100, null=True, blank=True)
    release_date = models.DateField(null=True, blank=True)
    synopsis = models.TextField(null=True, blank=True)
    genres = models.ManyToManyField(MovieGenre, blank=True)
    poster = models.URLField(null=True, blank=True)
    backdrop = models.URLField(null=True, blank=True)
    runtime = models.PositiveIntegerField(null=True, blank=True, help_text="Minutes (TMDB metadata).")
    vote_average = models.FloatField(null=True, blank=True)
    duration = models.IntegerField(null=True, blank=True, help_text="Seconds, measured on the video file.")
    country_of_origin = models.CharField(max_length=100, null=True, blank=True)
    original_language = models.CharField(max_length=100, null=True, blank=True)
    file_path = models.CharField(max_length=500, unique=True, null=True, blank=True)
    container = models.CharField(max_length=20, null=True, blank=True, editable=False)
    video_codec = models.CharField(max_length=30, null=True, blank=True, editable=False)
    audio_codec = models.CharField(max_length=30, null=True, blank=True, editable=False, help_text="Empty: no audio.")
    added_at = models.DateTimeField(default=timezone.now)

    def save(self, *args, **kwargs):
        self.search_title = normalize_text(self.title)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"search_title"}
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Series(models.Model):
    tmdb_id = models.IntegerField(unique=True, null=True, blank=True)
    title = models.CharField(max_length=255)
    search_title = models.CharField(max_length=255, blank=True, default="", editable=False)
    director = models.CharField(max_length=100, null=True, blank=True)
    first_air_date = models.DateField(null=True, blank=True)
    synopsis = models.TextField(null=True, blank=True)
    number_of_episodes = models.IntegerField(null=True, blank=True)
    number_of_seasons = models.IntegerField(null=True, blank=True)
    genres = models.ManyToManyField(SeriesGenre, blank=True)
    poster = models.URLField(null=True, blank=True)
    backdrop = models.URLField(null=True, blank=True)
    vote_average = models.FloatField(null=True, blank=True)
    country_of_origin = models.CharField(max_length=100, null=True, blank=True)
    original_language = models.CharField(max_length=100, null=True, blank=True)
    added_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Series"
        verbose_name_plural = "Series"

    def save(self, *args, **kwargs):
        self.search_title = normalize_text(self.title)
        if kwargs.get("update_fields") is not None:
            kwargs["update_fields"] = set(kwargs["update_fields"]) | {"search_title"}
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Episode(models.Model):
    title = models.CharField(max_length=255, blank=True, default="")
    series = models.ForeignKey(Series, on_delete=models.CASCADE, related_name="episodes")
    season_number = models.PositiveIntegerField()
    episode_number = models.PositiveIntegerField()
    release_date = models.DateField(null=True, blank=True)
    overview = models.TextField(null=True, blank=True)
    runtime = models.PositiveIntegerField(null=True, blank=True, help_text="Minutes (TMDB metadata).")
    duration = models.IntegerField(null=True, blank=True, help_text="Seconds, measured on the video file.")
    file_path = models.CharField(max_length=500, unique=True, null=True, blank=True)
    container = models.CharField(max_length=20, null=True, blank=True, editable=False)
    video_codec = models.CharField(max_length=30, null=True, blank=True, editable=False)
    audio_codec = models.CharField(max_length=30, null=True, blank=True, editable=False, help_text="Empty: no audio.")

    class Meta:
        ordering = ["series_id", "season_number", "episode_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["series", "season_number", "episode_number"], name="unique_episode_per_series"
            )
        ]

    def __str__(self):
        return f"{self.series.title} - S{self.season_number}E{self.episode_number}"


class Subtitle(models.Model):
    """A WebVTT track of a movie or an episode (exactly one of them), cached under SUBTITLES_CACHE_DIR."""

    SIDECAR = "sidecar"
    EMBEDDED = "embedded"
    SOURCES = [(SIDECAR, "Sidecar file"), (EMBEDDED, "Embedded stream")]

    movie = models.ForeignKey(Movie, null=True, blank=True, on_delete=models.CASCADE, related_name="subtitles")
    episode = models.ForeignKey(Episode, null=True, blank=True, on_delete=models.CASCADE, related_name="subtitles")
    lang = models.CharField(max_length=12, default="und")
    label = models.CharField(max_length=100)
    file_path = models.CharField(max_length=500, help_text="Relative to SUBTITLES_CACHE_DIR.")
    source = models.CharField(max_length=10, choices=SOURCES, default=SIDECAR)
    source_ref = models.CharField(max_length=500, blank=True, default="", help_text="Sidecar name or stream:<n>.")

    class Meta:
        ordering = ["lang", "id"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(movie__isnull=False, episode__isnull=True)
                    | models.Q(movie__isnull=True, episode__isnull=False)
                ),
                name="subtitle_exactly_one_owner",
            )
        ]

    def __str__(self):
        return f"{self.lang} ({self.label}) for {self.movie or self.episode}"
