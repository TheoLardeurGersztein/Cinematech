import pytest
from rest_framework.test import APIClient

from profiles.models import Profile, ProfileMovie
from tests.conftest import make_client

PROTECTED = [
    "/api/account/me/", "/api/profiles/", "/api/home/", "/api/library/movies/", "/api/library/series/",
    "/api/library/genres/", "/api/library/movies/1/", "/api/library/series/1/", "/api/library/episodes/1/",
    "/api/tmdb/search/?q=a", "/api/tmdb/discover/rows/", "/api/tmdb/movie/1/", "/api/tmdb/tv/1/",
]  # fmt: skip


@pytest.mark.django_db
@pytest.mark.parametrize("url", PROTECTED)
def test_get_requires_authentication(url):
    assert APIClient().get(url).status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize("url", ["/api/progress/movie/1/", "/api/progress/episode/1/"])
def test_progress_requires_authentication(url):
    client = APIClient()
    assert client.put(url, {"position": 1}, format="json").status_code == 401
    assert client.delete(url).status_code == 401


@pytest.mark.django_db
def test_token_and_refresh_are_public(user_a):
    client = APIClient()
    r = client.post("/api/account/token/", {"username": "alice", "password": "pw-alice-1234"}, format="json")
    assert r.status_code == 200 and {"access", "refresh"} <= set(r.data)
    r2 = client.post("/api/account/token/refresh/", {"refresh": r.data["refresh"]}, format="json")
    assert r2.status_code == 200 and "access" in r2.data
    me = APIClient()
    me.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
    assert me.get("/api/account/me/").data == {"id": user_a.id, "username": "alice", "is_staff": False}


@pytest.mark.django_db
def test_profile_crud(user_a):
    client = make_client(user_a)
    created = client.post("/api/profiles/", {"name": "Kids"}, format="json")
    assert created.status_code == 201 and created.data["avatar"] == "violet"
    pid = created.data["id"]
    assert client.patch(f"/api/profiles/{pid}/", {"avatar": "vert"}, format="json").data["avatar"] == "vert"
    assert client.post("/api/profiles/", {"name": "kids"}, format="json").status_code == 400
    assert client.delete(f"/api/profiles/{pid}/").status_code == 204
    assert client.get("/api/profiles/").data == []


@pytest.mark.django_db
def test_profile_isolation(client_a, client_b, profile_a, profile_b, movie):
    assert [p["id"] for p in client_b.get("/api/profiles/").data] == [profile_b.id]
    assert client_b.patch(f"/api/profiles/{profile_a.id}/", {"name": "X"}, format="json").status_code == 404
    assert client_b.delete(f"/api/profiles/{profile_a.id}/").status_code == 404
    assert Profile.objects.filter(pk=profile_a.pk).exists()
    # B cannot act with A's profile id
    intruder = make_client(profile_b.user)
    intruder.credentials(HTTP_X_PROFILE_ID=str(profile_a.id))
    assert intruder.put(f"/api/progress/movie/{movie.id}/", {"position": 5}, format="json").status_code == 403
    assert intruder.delete(f"/api/progress/movie/{movie.id}/").status_code == 403
    assert intruder.get("/api/home/").status_code == 403
    assert client_a.put(f"/api/progress/movie/{movie.id}/", {"position": 5}, format="json").status_code == 200
    # B's own profile sees nothing of A's progress
    assert client_b.get(f"/api/library/movies/{movie.id}/").data["progress"] is None
    assert ProfileMovie.objects.filter(profile=profile_b).count() == 0


@pytest.mark.django_db
def test_profile_header_rules(user_a, profile_a):
    client = make_client(user_a)
    assert client.get("/api/home/").status_code == 400
    assert client.get("/api/home/", HTTP_X_PROFILE_ID="abc").status_code == 400
    assert client.get("/api/home/", HTTP_X_PROFILE_ID="9999").status_code == 403
    assert client.get("/api/home/", HTTP_X_PROFILE_ID=str(profile_a.id)).status_code == 200
