import time

import pytest
from rest_framework.test import APIClient

from media_management import streaming


@pytest.fixture
def video(settings, movie):
    settings.MEDIA_MOVIES_DIR.mkdir(parents=True, exist_ok=True)
    (settings.MEDIA_MOVIES_DIR / "elephant.mp4").write_bytes(bytes(range(256)) * 4)  # 1024 bytes
    return movie


def signed(kind, pk, exp=None):
    exp = exp or int(time.time()) + 100
    return f"/api/stream/{kind}/{pk}/?exp={exp}&sig={streaming._signature(kind, pk, exp)}"


@pytest.mark.django_db
def test_valid_signature_serves_file_without_jwt(video):
    r = APIClient().get(signed("movie", video.id))
    assert r.status_code == 200 and r["Accept-Ranges"] == "bytes"
    assert len(b"".join(r.streaming_content)) == 1024


@pytest.mark.django_db
def test_range_returns_206(video):
    r = APIClient().get(signed("movie", video.id), HTTP_RANGE="bytes=10-19")
    assert r.status_code == 206 and r["Content-Range"] == "bytes 10-19/1024"
    assert b"".join(r.streaming_content) == bytes(range(10, 20))
    r = APIClient().get(signed("movie", video.id), HTTP_RANGE="bytes=1000-")
    assert r.status_code == 206 and r["Content-Length"] == "24"
    assert APIClient().get(signed("movie", video.id), HTTP_RANGE="bytes=5000-").status_code == 416


@pytest.mark.django_db
def test_expired_tampered_and_missing_signature(video):
    client = APIClient()
    assert client.get(signed("movie", video.id, exp=int(time.time()) - 5)).status_code == 403
    assert client.get(signed("movie", video.id).replace("sig=", "sig=0")).status_code == 403
    other = signed("movie", video.id).replace(f"/movie/{video.id}/", f"/movie/{video.id + 1}/")
    assert client.get(other).status_code == 403
    assert client.get(f"/api/stream/movie/{video.id}/").status_code == 403
    assert client.get(signed("episode", video.id)).status_code in (403, 404)  # signed for the wrong kind/id is unusable
    assert client.get("/api/stream/other/1/?exp=1&sig=a").status_code == 404


@pytest.mark.django_db
def test_x_accel_redirect(video, settings):
    settings.STREAM_USE_X_ACCEL = True
    r = APIClient().get(signed("movie", video.id))
    assert r.status_code == 200 and r["X-Accel-Redirect"] == "/_protected/movies/elephant.mp4"


@pytest.mark.django_db
def test_path_outside_media_dir_is_refused(video):
    video.file_path = "../../etc/passwd"
    video.save()
    assert APIClient().get(signed("movie", video.id)).status_code == 404
