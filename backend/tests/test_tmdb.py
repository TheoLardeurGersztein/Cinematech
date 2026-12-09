import pytest
import requests
import responses
from rest_framework.test import APIClient

from media_management import tmdb
from media_management.models import Movie

API = "https://api.themoviedb.org/3"


@pytest.fixture
def api_client(user_a):
    from tests.conftest import make_client

    return make_client(user_a)


@pytest.mark.django_db
@responses.activate
def test_404_maps_to_404_and_timeout_to_502(api_client):
    responses.add(responses.GET, f"{API}/movie/1", status=404, json={"status_code": 34})
    assert api_client.get("/api/tmdb/movie/1/").status_code == 404
    responses.add(responses.GET, f"{API}/tv/2", body=requests.exceptions.ConnectTimeout())
    assert api_client.get("/api/tmdb/tv/2/").status_code == 502
    responses.add(responses.GET, f"{API}/tv/3", status=500)
    assert api_client.get("/api/tmdb/tv/3/").status_code == 502


@pytest.mark.django_db
@responses.activate
def test_query_is_url_encoded_and_bearer_sent(api_client):
    responses.add(responses.GET, f"{API}/search/movie", json={"page": 1, "total_pages": 1, "results": [
        {"id": 5, "title": "Fast & Furious", "release_date": "2001-06-22", "poster_path": "/p.jpg", "overview": "o", "vote_average": 6.54}
    ]})  # fmt: skip
    movie = Movie.objects.create(title="Fast", tmdb_id=5)
    r = api_client.get("/api/tmdb/search/?q=Fast%20%26%20Furious%20%C3%A9")
    request = responses.calls[0].request
    assert "query=Fast+%26+Furious+%C3%A9" in request.url or "query=Fast%20%26%20Furious%20%C3%A9" in request.url
    assert request.headers["Authorization"] == "Bearer test-token"
    item = r.data["results"][0]
    assert item["title"] == "Fast & Furious" and item["year"] == 2001 and item["library_id"] == movie.id
    assert item["poster"] == "https://image.tmdb.org/t/p/w500/p.jpg" and item["backdrop"] is None
    assert api_client.get("/api/tmdb/search/").status_code == 400


@pytest.mark.django_db
@responses.activate
def test_year_only_sent_when_given():
    responses.add(responses.GET, f"{API}/search/movie", json={"results": []})
    tmdb.find_best_match("movie", "Alien", None)
    assert "primary_release_year" not in responses.calls[0].request.url
    tmdb.find_best_match("movie", "Alien", 1979)
    assert "primary_release_year=1979" in responses.calls[1].request.url


@pytest.mark.django_db
@responses.activate
def test_series_discover_uses_real_genre_ids_and_cache(api_client):
    responses.add(
        responses.GET,
        f"{API}/genre/tv/list",
        json={"genres": [{"id": 18, "name": "Drame"}, {"id": 16, "name": "Animation"}]},
    )
    for gid, tid in ((18, 111), (16, 222)):
        responses.add(
            responses.GET, f"{API}/discover/tv", match=[responses.matchers.query_param_matcher({
                "with_genres": str(gid), "sort_by": "popularity.desc", "vote_count.gte": "200",
                "language": "fr-FR", "include_adult": "false", "page": "1"})],
            json={"results": [{"id": tid, "name": f"S{tid}", "first_air_date": "2020-01-01"}]},
        )  # fmt: skip
    rows = api_client.get("/api/tmdb/discover/rows/?type=tv").data
    assert [r["genre"]["id"] for r in rows] == [18, 16]
    assert [r["items"][0]["tmdb_id"] for r in rows] == [111, 222]
    assert rows[0]["items"][0]["media_type"] == "series"
    calls = len(responses.calls)
    api_client.get("/api/tmdb/discover/rows/?type=tv")
    assert len(responses.calls) == calls  # served from cache


@pytest.mark.django_db
@responses.activate
def test_detail_shape(api_client):
    responses.add(responses.GET, f"{API}/movie/603", json={
        "id": 603, "title": "Matrix", "release_date": "1999-03-31", "runtime": 136, "genres": [{"id": 28, "name": "Action"}],
        "credits": {"cast": [{"name": "Keanu Reeves"}]}, "videos": {"results": [
            {"site": "YouTube", "type": "Teaser", "key": "t"}, {"site": "YouTube", "type": "Trailer", "key": "vKQi3bBA1y8"}]},
        "original_language": "en"})  # fmt: skip
    data = api_client.get("/api/tmdb/movie/603/").data
    assert data["trailer_youtube_key"] == "vKQi3bBA1y8" and data["cast"] == ["Keanu Reeves"]
    assert data["genres"] == ["Action"] and data["runtime"] == 136 and data["library_id"] is None
    assert "genre_ids" not in data


def test_client_requires_token(settings):
    settings.TMDB_READ_TOKEN = ""
    with pytest.raises(tmdb.TmdbError):
        tmdb.genres("movie")


def test_anonymous_stream_is_not_tmdb():
    assert APIClient().get("/api/tmdb/search/?q=x").status_code == 401
