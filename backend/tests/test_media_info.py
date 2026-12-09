import pytest
from django.core.management import call_command

from media_management import media_info
from media_management.models import Movie

FFMPEG_MKV = """\
Input #0, matroska,webm, from 'Movie.2010.mkv':
  Metadata:
    title           : Movie
  Duration: 01:42:03.52, start: 0.000000, bitrate: 5123 kb/s
  Stream #0:0(eng): Video: hevc (Main 10), yuv420p10le(tv), 1920x1080, 23.98 fps (default)
  Stream #0:1(fre): Audio: ac3, 48000 Hz, 5.1(side), fltp, 640 kb/s (default)
  Stream #0:2(eng): Audio: aac (LC), 48000 Hz, stereo, fltp
  Stream #0:3(fre): Subtitle: subrip (srt) (default)
  Stream #0:4(eng): Subtitle: hdmv_pgs_subtitle
At least one output file must be specified
"""
FFMPEG_MP4 = """\
Input #0, mov,mp4,m4a,3gp,3g2,mj2, from 'demo.mp4':
  Duration: 00:01:00.04, start: 0.000000, bitrate: 120 kb/s
  Stream #0:0[0x1](und): Video: h264 (High) (avc1 / 0x31637661), yuv420p, 320x180, 15 fps
  Stream #0:1[0x2](und): Audio: aac (LC) (mp4a / 0x6134706D), 22050 Hz, mono, fltp, 32 kb/s
"""
FFPROBE_JSON = {
    "format": {"format_name": "matroska,webm", "duration": "6123.520000"},
    "streams": [
        {"index": 0, "codec_type": "video", "codec_name": "vp9"},
        {"index": 1, "codec_type": "audio", "codec_name": "opus"},
        {"index": 2, "codec_type": "subtitle", "codec_name": "ass", "tags": {"language": "fre", "title": "Complet"}},
    ],
}


def test_parse_ffmpeg_stderr_mkv():
    info = media_info.parse_ffmpeg_stderr(FFMPEG_MKV, ".mkv")
    assert (info.container, info.video_codec, info.audio_codec, info.duration) == ("mkv", "hevc", "ac3", 6124)
    assert [(s.index, s.codec, s.lang, s.is_text) for s in info.subtitle_streams] == [
        (3, "subrip", "fr", True),
        (4, "hdmv_pgs_subtitle", "en", False),
    ]


def test_parse_ffmpeg_stderr_mp4_and_garbage():
    info = media_info.parse_ffmpeg_stderr(FFMPEG_MP4, ".mp4")
    assert (info.container, info.video_codec, info.audio_codec, info.duration) == ("mp4", "h264", "aac", 60)
    empty = media_info.parse_ffmpeg_stderr("nope", ".mp4")
    assert empty.container is None and empty.video_codec is None and empty.audio_codec is None


def test_parse_ffprobe_json():
    info = media_info.parse_ffprobe_json(FFPROBE_JSON, ".webm")
    assert (info.container, info.video_codec, info.audio_codec, info.duration) == ("webm", "vp9", "opus", 6124)
    assert info.subtitle_streams[0].lang == "fr" and info.subtitle_streams[0].title == "Complet"
    assert media_info.parse_ffprobe_json(FFPROBE_JSON, ".mkv").container == "mkv"
    silent = media_info.parse_ffprobe_json({"format": {}, "streams": [FFPROBE_JSON["streams"][0]]}, ".mp4")
    assert silent.audio_codec == ""


@pytest.mark.parametrize(
    "container, video, audio, expected",
    [
        ("mp4", "h264", "aac", True),
        ("mkv", "h264", "ac3", False),
        ("mkv", "hevc", "aac", False),
        ("webm", "vp9", "opus", True),
        ("mkv", "av1", "vorbis", True),
        ("mp4", "h264", "", True),
        ("avi", "h264", "mp3", False),
        ("mp4", "h264", "dts", False),
        (None, "h264", "aac", None),
        ("mp4", None, "aac", None),
        ("mp4", "h264", None, None),
    ],
)
def test_browser_compatible_matrix(container, video, audio, expected):
    assert media_info.browser_compatible(container, video, audio) is expected


def test_remux_decision():
    assert media_info.remux_decision("mkv", "h264", "ac3") == "remux"
    assert media_info.remux_decision("mkv", "hevc", "aac") == "transcode"
    assert media_info.remux_decision("mp4", "h264", "aac") == "ok"
    assert media_info.remux_decision(None, None, None) == "unknown"


@pytest.mark.django_db
def test_playback_in_api(client_a, movie):
    assert client_a.get(f"/api/library/movies/{movie.id}/").json()["playback"] is None
    movie.container, movie.video_codec, movie.audio_codec = "mkv", "h264", "ac3"
    movie.save()
    playback = client_a.get(f"/api/library/movies/{movie.id}/").json()["playback"]
    assert playback == {"container": "mkv", "video_codec": "h264", "audio_codec": "ac3", "browser_compatible": False}


@pytest.mark.django_db
def test_remux_dry_run_reports_without_touching(settings, movie, capsys):
    settings.MEDIA_MOVIES_DIR.mkdir(parents=True)
    (settings.MEDIA_MOVIES_DIR / "elephant.mp4").write_bytes(b"x" * 10)
    Movie.objects.filter(pk=movie.pk).update(container="mkv", video_codec="h264", audio_codec="dts")
    call_command("remux_library", "--dry-run")
    out = capsys.readouterr().out
    assert "remux to elephant.remux.mp4" in out and "audio aac" in out
    movie.refresh_from_db()
    assert movie.file_path == "elephant.mp4" and movie.audio_codec == "dts"
    assert not (settings.MEDIA_MOVIES_DIR / "elephant.remux.mp4").exists()

    Movie.objects.filter(pk=movie.pk).update(video_codec="hevc")
    call_command("remux_library", "--dry-run")
    assert "would need a transcode" in capsys.readouterr().out
