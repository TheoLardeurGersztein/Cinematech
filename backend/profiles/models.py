from django.conf import settings
from django.db import models

from media_management.models import Episode, Movie, Series


class Profile(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profiles")
    name = models.CharField(max_length=100)
    avatar = models.CharField(max_length=32, default="violet")

    def __str__(self):
        return self.name


class ProfileMovie(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    movie = models.ForeignKey(Movie, on_delete=models.CASCADE)
    liked = models.BooleanField(null=True)  # not used yet (wave 2)
    position = models.IntegerField(default=0, help_text="Seconds.")
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("profile", "movie")

    def __str__(self):
        return f"{self.profile} - {self.movie}"


class ProfileSeries(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    series = models.ForeignKey(Series, on_delete=models.CASCADE)
    liked = models.BooleanField(null=True)  # not used yet (wave 2)

    def __str__(self):
        return f"{self.profile} - {self.series}"


class ProfileEpisode(models.Model):
    profile = models.ForeignKey(Profile, on_delete=models.CASCADE)
    episode = models.ForeignKey(Episode, on_delete=models.CASCADE)
    position = models.IntegerField(default=0, help_text="Seconds.")
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("profile", "episode")

    def __str__(self):
        return f"{self.profile} - {self.episode}"
