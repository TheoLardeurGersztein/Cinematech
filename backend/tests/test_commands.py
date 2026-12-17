import json
from pathlib import Path

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError

from media_management import library_scan
from media_management.models import Episode, Movie, Series
from profiles.models import Profile, ProfileEpisode, ProfileMovie

FIXTURE = Path(library_scan.__file__).parent / "fixtures" / "demo_catalog.json"


@pytest.mark.django_db
def test_seed_demo_is_idempotent_and_complete(settings):
    settings.DEBUG = True
    call_command("seed_demo")
    counts = (Movie.objects.count(), Series.objects.count(), Episode.objects.count(), Profile.objects.count(),
              ProfileMovie.objects.count(), ProfileEpisode.objects.count())  # fmt: skip
    call_command("seed_demo")
    assert counts == (Movie.objects.count(), Series.objects.count(), Episode.objects.count(), Profile.objects.count(),
                      ProfileMovie.objects.count(), ProfileEpisode.objects.count())  # fmt: skip
    catalog = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert counts[0] == len(catalog["movies"]) >= 24 and counts[1:3] == (3, 24) and counts[3] == 3
    theo = get_user_model().objects.get(username="theo")
    assert theo.is_superuser and theo.is_staff and theo.check_password("theotheo")
    assert not get_user_model().objects.get(username="helo").is_staff
    assert sorted(Profile.objects.filter(user=theo).values_list("name", "avatar")) == [
        ("Enfants", "vert"),
        ("Theo", "violet"),
    ]
    assert not Movie.objects.exclude(file_path=None).exists()
    helo = Profile.objects.get(name="Helo")
    arcane = Series.objects.get(title="Arcane")
    assert (
        ProfileEpisode.objects.filter(
            profile=helo, episode__series=arcane, episode__season_number=1, completed=True
        ).count()
        == 4
    )
    call_command("seed_demo", "--reset")
    assert Movie.objects.count() == len(catalog["movies"]) and Profile.objects.count() == 3


@pytest.mark.django_db
def test_seed_demo_refuses_outside_debug(settings):
    settings.DEBUG = False
    with pytest.raises(CommandError):
        call_command("seed_demo")


@pytest.mark.django_db
def test_scan_library_movies(settings, monkeypatch, tmp_path):
    from media_management import tmdb

    settings.MEDIA_MOVIES_DIR.mkdir()
    (settings.MEDIA_MOVIES_DIR / "The.Matrix.1999.1080p.mkv").write_bytes(b"x")
    (settings.MEDIA_MOVIES_DIR / "Unknown.Film.2001.mp4").write_bytes(b"x")
    (settings.MEDIA_MOVIES_DIR / "notes.txt").write_text("not a video")
    monkeypatch.setattr(library_scan, "probe_duration", lambda path: 8160)

    def fake_match(kind, title, year=None):
        return {"id": 603, "title": "Matrix"} if "matrix" in title.lower() else None

    monkeypatch.setattr(tmdb, "find_best_match", fake_match)
    monkeypatch.setattr(tmdb, "detail", lambda kind, i: {
        "tmdb_id": 603, "title": "Matrix", "poster": "p", "backdrop": "b", "overview": "o", "vote_average": 8.2,
        "original_language": "en", "release_date": "1999-03-31", "runtime": 136, "genre_ids": [28], "genres": ["Action"]})  # fmt: skip

    dry = library_scan.scan_movies(dry_run=True)
    assert len(dry.added) == 1 and Movie.objects.count() == 0
    report = library_scan.scan_movies()
    assert len(report.added) == 1 and len(report.not_found) == 1
    movie = Movie.objects.get()
    assert movie.tmdb_id == 603 and movie.duration == 8160 and movie.file_path == "The.Matrix.1999.1080p.mkv"
    assert movie.runtime == 136 and list(movie.genres.values_list("name", flat=True)) == ["Action"]
    again = library_scan.scan_movies()
    assert Movie.objects.count() == 1 and len(again.already_exists) == 1 and not again.added
    call_command("scan_library", "--movies", "--dry-run")


@pytest.mark.django_db
def test_scan_library_series(settings, monkeypatch):
    from media_management import tmdb

    folder = settings.MEDIA_SERIES_DIR / "Breaking Bad"
    folder.mkdir(parents=True)
    (folder / "Breaking.Bad.S01E01.mkv").write_bytes(b"x")
    (folder / "Breaking.Bad.S01E02.mkv").write_bytes(b"x")
    monkeypatch.setattr(library_scan, "probe_duration", lambda path: 2700)
    monkeypatch.setattr(tmdb, "find_best_match", lambda kind, title, year=None: {"id": 1396, "name": "Breaking Bad"})
    monkeypatch.setattr(tmdb, "detail", lambda kind, i: {
        "tmdb_id": 1396, "title": "Breaking Bad", "poster": "p", "backdrop": "b", "overview": "o", "vote_average": 8.9,
        "original_language": "en", "release_date": "2008-01-20", "number_of_seasons": 5, "number_of_episodes": 62,
        "genre_ids": [18], "genres": ["Drame"]})  # fmt: skip
    monkeypatch.setattr(tmdb, "season", lambda i, n: {"episodes": [
        {"episode_number": 1, "name": "Pilot", "overview": "o", "runtime": 58, "air_date": "2008-01-20"}]})  # fmt: skip
    report = library_scan.scan_series()
    assert len(report.added) == 2
    assert list(Episode.objects.order_by("episode_number").values_list("title", "duration")) == [
        ("Pilot", 2700),
        ("Episode 2", 2700),
    ]
    assert len(library_scan.scan_series().already_exists) == 2 and Episode.objects.count() == 2


@pytest.mark.django_db
def test_scan_takes_first_guess_when_guessit_returns_lists(settings, monkeypatch):
    """guessit returns a list when a name holds several candidates (two years, two titles)."""
    (settings.MEDIA_SERIES_DIR / "Show").mkdir(parents=True)
    (settings.MEDIA_SERIES_DIR / "Show" / "Show.S01E01.mkv").write_bytes(b"x")
    (settings.MEDIA_MOVIES_DIR).mkdir(parents=True, exist_ok=True)
    (settings.MEDIA_MOVIES_DIR / "Film.mkv").write_bytes(b"x")
    guesses = {"title": ["Show", "Alt"], "year": [2019, 2020], "season": [1, 2], "episode": [1, 2]}
    monkeypatch.setattr(library_scan, "guessit", lambda name, options: guesses)
    searched = []
    monkeypatch.setattr(
        library_scan.tmdb, "find_best_match", lambda kind, title, year=None: searched.append((kind, title, year))
    )
    series = library_scan.scan_series(dry_run=True)
    movies = library_scan.scan_movies(dry_run=True)
    assert searched == [("tv", "Show", 2019), ("movie", "Show", 2019)]
    assert len(series.not_found) == 1 and len(movies.not_found) == 1
