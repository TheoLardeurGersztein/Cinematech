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

    class Meta:
        ordering = ["series_id", "season_number", "episode_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["series", "season_number", "episode_number"], name="unique_episode_per_series"
            )
        ]

    def __str__(self):
        return f"{self.series.title} - S{self.season_number}E{self.episode_number}"
