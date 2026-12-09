import time

import pytest
from rest_framework.test import APIClient

from media_management import library_scan, media_info, streaming, subtitles
from media_management.models import Movie, Subtitle


def test_srt_to_vtt_timestamps_multiline_and_bom():
    srt = "﻿1\r\n00:00:01,5 --> 00:00:03,250\r\nLigne un\r\nLigne {\\an8}deux\r\n\r\n2\r\n01:02:03,004 --> 01:02:05,000\r\nSuite\r\n"
    vtt = subtitles.srt_to_vtt(srt)
    assert vtt.startswith("WEBVTT\n\n")
    assert "00:00:01.500 --> 00:00:03.250\nLigne un\nLigne deux\n" in vtt
    assert "01:02:03.004 --> 01:02:05.000\nSuite" in vtt
    assert "\r" not in vtt and "," not in vtt.split("\n", 2)[2].split("-->")[0]


def test_to_vtt_decoding_and_passthrough():
    assert "é" in subtitles.to_vtt("1\n00:00:01,000 --> 00:00:02,000\né\n".encode("cp1252"), ".srt")
    vtt = "WEBVTT\r\n\r\n00:01.000 --> 00:02.000\r\nHi\r\n"
    assert subtitles.to_vtt(vtt.encode(), ".vtt") == "WEBVTT\n\n00:01.000 --> 00:02.000\nHi\n"
    assert subtitles.srt_to_vtt("") == "WEBVTT\n\n"


@pytest.fixture
def subtitle(movie, settings):
    return subtitles.store_subtitle(movie, "fr", "Français", Subtitle.SIDECAR, "x.fr.srt", "WEBVTT\n\nhello\n")


def signed(pk, exp=None):
    exp = exp or int(time.time()) + 100
    return f"/api/stream/subtitle/{pk}/?exp={exp}&sig={streaming._signature('subtitle', pk, exp)}"


@pytest.mark.django_db
def test_subtitle_endpoint_valid_and_expired(subtitle):
    response = APIClient().get(signed(subtitle.pk))
    assert response.status_code == 200 and response["Content-Type"].startswith("text/vtt")
    assert b"".join(response.streaming_content).startswith(b"WEBVTT")
    assert APIClient().get(signed(subtitle.pk, exp=int(time.time()) - 5)).status_code == 403
    assert APIClient().get(f"/api/stream/subtitle/{subtitle.pk}/").status_code == 403
    assert APIClient().get(signed(subtitle.pk + 99)).status_code == 404


@pytest.mark.django_db
def test_subtitle_path_escape_refused(subtitle):
    Subtitle.objects.filter(pk=subtitle.pk).update(file_path="../../secret.txt")
    assert APIClient().get(signed(subtitle.pk)).status_code == 404


@pytest.mark.django_db
def test_subtitles_in_movie_and_episode_payloads(client_a, movie, episodes, subtitle):
    subtitles.store_subtitle(episodes[1], "en", "English", Subtitle.SIDECAR, "e.en.srt", "WEBVTT\n\n")
    payload = client_a.get(f"/api/library/movies/{movie.id}/").json()["subtitles"]
    assert [(s["lang"], s["label"]) for s in payload] == [("fr", "Français")]
    assert payload[0]["url"].startswith(f"/api/stream/subtitle/{subtitle.pk}/?exp=")
    assert client_a.get(f"/api/library/episodes/{episodes[1].id}/").json()["subtitles"][0]["lang"] == "en"
    series = client_a.get(f"/api/library/series/{episodes[1].series_id}/").json()
    assert series["seasons"][0]["episodes"][1]["subtitles"][0]["lang"] == "en"


@pytest.mark.django_db
def test_subtitle_needs_exactly_one_owner(movie, episodes):
    from django.db import IntegrityError, transaction

    for kwargs in ({}, {"movie": movie, "episode": episodes[0]}):
        with pytest.raises(IntegrityError), transaction.atomic():
            Subtitle.objects.create(lang="fr", label="x", file_path="x.vtt", **kwargs)


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Film.2010.srt", ("und", "Sous-titres")),
        ("Film.2010.fr.srt", ("fr", "Français")),
        ("Film.2010.eng.vtt", ("en", "English")),
        ("Film.2010.fr.forced.srt", ("fr", "Français (forcés)")),
        ("film.2010.FRENCH.SRT", ("fr", "Français")),
        ("Film.2010.nfo", None),
        ("Autre.fr.srt", None),
    ],
)
def test_parse_sidecar_name(tmp_path, name, expected):
    assert subtitles.parse_sidecar_name(tmp_path / "Film.2010.mkv", tmp_path / name) == expected


@pytest.mark.django_db
def test_scan_detects_and_updates_sidecars(settings, movie):
    settings.MEDIA_MOVIES_DIR.mkdir(parents=True)
    video = settings.MEDIA_MOVIES_DIR / "elephant.mp4"
    video.write_bytes(b"x" * 10)
    (settings.MEDIA_MOVIES_DIR / "elephant.fr.srt").write_text(
        "1\n00:00:01,000 --> 00:00:02,000\nSalut\n", encoding="utf-8"
    )
    (settings.MEDIA_MOVIES_DIR / "elephant.srt").write_text("1\n00:00:01,000 --> 00:00:02,000\nHi\n", encoding="utf-8")
    report = library_scan.scan_movies()
    assert report.already_exists or report.updated
    assert sorted(Movie.objects.get(pk=movie.pk).subtitles.values_list("lang", flat=True)) == ["fr", "und"]
    stored = Subtitle.objects.get(lang="fr")
    assert "Salut" in (subtitles.cache_dir() / stored.file_path).read_text(encoding="utf-8")
    library_scan.scan_movies()  # idempotent
    assert Subtitle.objects.count() == 2
    (settings.MEDIA_MOVIES_DIR / "elephant.srt").unlink()
    library_scan.scan_movies()
    assert list(Subtitle.objects.values_list("lang", flat=True)) == ["fr"]


@pytest.mark.django_db
def test_extract_embedded_skips_image_streams(settings, movie, monkeypatch):
    video = settings.MEDIA_MOVIES_DIR
    video.mkdir(parents=True)
    path = video / "elephant.mp4"
    path.write_bytes(b"x")
    info = media_info.MediaInfo(
        subtitle_streams=(
            media_info.SubtitleStream(2, "subrip", "fr"),
            media_info.SubtitleStream(3, "hdmv_pgs_subtitle", "en"),
        )
    )

    class Done:
        stdout = b"WEBVTT\n\n00:00.000 --> 00:01.000\nHi\n"

    monkeypatch.setattr(subtitles.subprocess, "run", lambda *a, **k: Done())
    monkeypatch.setattr(media_info, "ffmpeg_exe", lambda: "ffmpeg")
    messages = subtitles.extract_embedded(movie, path, info)
    assert any("extracted stream 2" in m for m in messages) and any("not a text subtitle" in m for m in messages)
    assert Subtitle.objects.get().source_ref == "stream:2"
    assert subtitles.extract_embedded(movie, path, info) == [m for m in messages if "not a text" in m]
