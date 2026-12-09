import datetime

import pytest
from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework.test import APIClient

from media_management.models import Episode, Movie, MovieGenre, Series, SeriesGenre
from profiles.models import Profile


@pytest.fixture(autouse=True)
def _isolation(settings, tmp_path):
    settings.TMDB_READ_TOKEN = "test-token"
    settings.TMDB_LANGUAGE = "fr-FR"
    settings.STREAM_USE_X_ACCEL = False
    settings.MEDIA_MOVIES_DIR = tmp_path / "movies"
    settings.MEDIA_SERIES_DIR = tmp_path / "series"
    settings.SUBTITLES_CACHE_DIR = tmp_path / "subtitles"
    cache.clear()


def make_client(user, profile=None):
    client = APIClient()
    client.force_authenticate(user)
    if profile is not None:
        client.credentials(HTTP_X_PROFILE_ID=str(profile.pk))
    return client


@pytest.fixture
def user_a(db):
    return get_user_model().objects.create_user("alice", password="pw-alice-1234")


@pytest.fixture
def user_b(db):
    return get_user_model().objects.create_user("bob", password="pw-bob-1234")


@pytest.fixture
def profile_a(user_a):
    return Profile.objects.create(user=user_a, name="Alice")


@pytest.fixture
def profile_b(user_b):
    return Profile.objects.create(user=user_b, name="Bob")


@pytest.fixture
def client_a(user_a, profile_a):
    return make_client(user_a, profile_a)


@pytest.fixture
def client_b(user_b, profile_b):
    return make_client(user_b, profile_b)


@pytest.fixture
def genres(db):
    return MovieGenre.objects.create(id=28, name="Action"), SeriesGenre.objects.create(id=18, name="Drame")


@pytest.fixture
def movie(genres):
    m = Movie.objects.create(
        title="Éléphant", tmdb_id=1, release_date=datetime.date(1999, 3, 31), duration=1000, runtime=17,
        backdrop="https://x/b.jpg", poster="https://x/p.jpg", vote_average=8.0, file_path="elephant.mp4",
    )  # fmt: skip
    m.genres.add(genres[0])
    return m


@pytest.fixture
def series(genres):
    s = Series.objects.create(
        title="Show", tmdb_id=10, first_air_date=datetime.date(2020, 1, 1), backdrop="https://x/b.jpg"
    )
    s.genres.add(genres[1])
    return s


@pytest.fixture
def episodes(series):
    """S1E1, S1E2, S2E1 (duration 100 s each; S1E1 has no file)."""
    return [
        Episode.objects.create(series=series, season_number=1, episode_number=1, title="One", duration=100),
        Episode.objects.create(series=series, season_number=1, episode_number=2, title="Two", duration=100, file_path="s/e2.mp4"),
        Episode.objects.create(series=series, season_number=2, episode_number=1, title="Three", duration=100),
    ]  # fmt: skip
