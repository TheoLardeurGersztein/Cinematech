from datetime import timedelta

import pytest
from django.utils import timezone

from media_management.models import Movie, Series
from profiles.models import ProfileEpisode, ProfileMovie
from tests.conftest import make_client


def put(client, kind, obj, body):
    return client.put(f"/api/progress/{kind}/{obj.id}/", body, format="json")


@pytest.mark.django_db
def test_library_is_read_only(client_a, movie, series):
    assert client_a.post("/api/library/movies/", {"title": "x"}, format="json").status_code == 405
    assert client_a.delete(f"/api/library/movies/{movie.id}/").status_code == 405
    assert client_a.put(f"/api/library/series/{series.id}/", {}, format="json").status_code == 405
    assert client_a.patch("/api/library/episodes/1/", {}, format="json").status_code == 405


@pytest.mark.django_db
def test_movie_list_and_detail(client_a, movie):
    data = client_a.get("/api/library/movies/").data
    assert data["count"] == 1
    item = data["results"][0]
    assert item["media_type"] == "movie" and item["year"] == 1999 and item["genres"] == ["Action"]
    assert item["runtime"] == 17 and item["next_episode"] is None and item["progress"] is None
    detail = client_a.get(f"/api/library/movies/{movie.id}/").data
    assert detail["stream_url"].startswith(f"/api/stream/movie/{movie.id}/?exp=")
    movie.file_path = None
    movie.save()
    assert client_a.get(f"/api/library/movies/{movie.id}/").data["stream_url"] is None


@pytest.mark.django_db
def test_filters_search_ordering_pagination(client_a, movie, genres):
    Movie.objects.create(title="Zorro", release_date=None, vote_average=9.5)
    assert client_a.get("/api/library/movies/?search=elephant").data["count"] == 1  # accent-insensitive
    assert client_a.get("/api/library/movies/?search=ÉLÉPH").data["count"] == 1
    assert client_a.get("/api/library/movies/?genre=28").data["count"] == 1
    assert client_a.get("/api/library/movies/?year=1999").data["count"] == 1
    titles = [m["title"] for m in client_a.get("/api/library/movies/?ordering=-rating").data["results"]]
    assert titles == ["Zorro", "Éléphant"]
    assert client_a.get("/api/library/movies/?ordering=bogus").status_code == 400
    assert client_a.get("/api/library/movies/?page_size=1").data["next"]
    assert client_a.get("/api/library/genres/?type=movie").data == [{"id": 28, "name": "Action"}]
    assert client_a.get("/api/library/genres/?type=nope").status_code == 400


@pytest.mark.django_db
def test_movie_progress_thresholds_and_delete(client_a, movie, profile_a):
    r = put(client_a, "movie", movie, {"position": 500})
    assert r.data["completed"] is False and r.data["percent"] == 50 and r.data["duration"] == 1000
    assert put(client_a, "movie", movie, {"position": 899}).data["completed"] is False
    assert put(client_a, "movie", movie, {"position": 900}).data["completed"] is True
    assert put(client_a, "movie", movie, {"position": 950, "completed": False}).data["completed"] is False
    done = put(client_a, "movie", movie, {"completed": True}).data
    assert done["completed"] is True and done["position"] == 1000
    assert put(client_a, "movie", movie, {}).status_code == 400
    assert put(client_a, "movie", movie, {"position": -1}).status_code == 400
    assert client_a.get(f"/api/library/movies/{movie.id}/").data["progress"]["completed"] is True
    assert client_a.delete(f"/api/progress/movie/{movie.id}/").status_code == 204
    assert not ProfileMovie.objects.filter(profile=profile_a).exists()
    assert client_a.get(f"/api/library/movies/{movie.id}/").data["progress"] is None
    assert client_a.delete("/api/progress/movie/99999/").status_code == 404


@pytest.mark.django_db
def test_episode_threshold_85(client_a, episodes):
    assert put(client_a, "episode", episodes[0], {"position": 84}).data["completed"] is False
    assert put(client_a, "episode", episodes[0], {"position": 85}).data["completed"] is True
    assert client_a.delete(f"/api/progress/episode/{episodes[0].id}/").status_code == 204
    assert not ProfileEpisode.objects.exists()


def next_episode(client, series):
    return client.get(f"/api/library/series/{series.id}/").data["next_episode"]


@pytest.mark.django_db
def test_next_episode_rules(client_a, series, episodes):
    e1, e2, e3 = episodes
    assert next_episode(client_a, series)["id"] == e1.id  # nothing watched -> first
    put(client_a, "episode", e1, {"position": 30})
    nxt = next_episode(client_a, series)
    assert nxt["id"] == e1.id and nxt["progress"]["percent"] == 30  # unfinished last touched
    put(client_a, "episode", e1, {"completed": True})
    assert next_episode(client_a, series)["id"] == e2.id
    put(client_a, "episode", e2, {"completed": True})
    assert next_episode(client_a, series)["id"] == e3.id  # across seasons
    put(client_a, "episode", e3, {"completed": True})
    assert next_episode(client_a, series) is None  # nothing after
    listed = client_a.get("/api/library/series/").data["results"][0]
    assert listed["next_episode"] is None
    assert client_a.get("/api/library/series/?status=completed").data["count"] == 1
    assert client_a.get("/api/library/series/?status=in_progress").data["count"] == 0


@pytest.mark.django_db
def test_series_detail_and_status_filters(client_a, series, episodes, movie):
    detail = client_a.get(f"/api/library/series/{series.id}/").data
    assert [s["season_number"] for s in detail["seasons"]] == [1, 2]
    assert detail["seasons"][0]["episodes"][0]["stream_url"] is None
    assert detail["seasons"][0]["episodes"][1]["stream_url"].startswith("/api/stream/episode/")
    assert client_a.get("/api/library/series/?status=unwatched").data["count"] == 1
    put(client_a, "episode", episodes[0], {"position": 10})
    assert client_a.get("/api/library/series/?status=in_progress").data["count"] == 1
    assert client_a.get("/api/library/movies/?status=unwatched").data["count"] == 1
    put(client_a, "movie", movie, {"position": 10})
    assert client_a.get("/api/library/movies/?status=in_progress").data["count"] == 1


@pytest.mark.django_db
def test_status_requires_profile(user_a, movie):
    assert make_client(user_a).get("/api/library/movies/?status=completed").status_code == 400
    assert make_client(user_a).get("/api/library/movies/").data["results"][0]["progress"] is None


@pytest.mark.django_db
def test_episode_detail_neighbours(client_a, series, episodes):
    e1, e2, e3 = episodes
    data = client_a.get(f"/api/library/episodes/{e2.id}/").data
    assert data["previous_episode_id"] == e1.id and data["next_episode_id"] == e3.id
    assert data["series"] == {"id": series.id, "title": "Show", "poster": None, "backdrop": "https://x/b.jpg"}
    assert client_a.get(f"/api/library/episodes/{e1.id}/").data["previous_episode_id"] is None
    assert client_a.get(f"/api/library/episodes/{e3.id}/").data["next_episode_id"] is None
    assert client_a.get("/api/library/episodes/99999/").status_code == 404


@pytest.mark.django_db
def test_home_rows(client_a, movie, series, episodes, genres):
    home = client_a.get("/api/home/").data
    keys = [r["key"] for r in home["rows"]]
    assert keys == ["recent_movies", "recent_series", "genre"]
    assert home["rows"][2]["genre"] == {"id": 28, "name": "Action"}
    assert home["featured"] is not None
    put(client_a, "movie", movie, {"position": 100})
    put(client_a, "episode", episodes[0], {"completed": True})
    # Both writes can land in the same clock tick: date the movie activity
    # explicitly so "most recent first" is deterministic.
    ProfileMovie.objects.update(updated_at=timezone.now() - timedelta(minutes=5))
    home = client_a.get("/api/home/").data
    assert home["rows"][0]["key"] == "continue_watching"
    items = home["rows"][0]["items"]
    assert {i["media_type"] for i in items} == {"movie", "series"}
    assert items[0]["media_type"] == "series"  # most recent activity first
    put(client_a, "movie", movie, {"completed": True})
    put(client_a, "episode", episodes[1], {"completed": True})
    put(client_a, "episode", episodes[2], {"completed": True})
    home = client_a.get("/api/home/").data
    assert home["rows"][0]["key"] == "recent_movies"  # everything finished -> no continue row
    assert Series.objects.count() == 1
