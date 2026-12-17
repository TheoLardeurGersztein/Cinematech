"""Media analysis: container / codecs / duration / embedded subtitle streams.

Uses `ffprobe` (JSON) when it is on PATH (production: apt `ffmpeg`), otherwise parses the output of
`ffmpeg -i` through the binary shipped by `imageio_ffmpeg` (dev machines, no ffprobe).
"""

import json
import logging
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

BROWSER_CONTAINERS = {"mp4", "webm", "mkv"}
BROWSER_VIDEO_CODECS = {"h264", "vp9", "av1"}
BROWSER_AUDIO_CODECS = {"aac", "mp3", "opus", "vorbis"}
TEXT_SUBTITLE_CODECS = {"subrip", "srt", "ass", "ssa", "webvtt", "mov_text", "text"}

_ISO3_TO_ISO2 = {
    "fre": "fr", "fra": "fr", "eng": "en", "spa": "es", "ger": "de", "deu": "de", "ita": "it", "por": "pt",
    "jpn": "ja", "kor": "ko", "chi": "zh", "zho": "zh", "rus": "ru", "dut": "nl", "nld": "nl", "ara": "ar",
    "pol": "pl", "tur": "tr", "swe": "sv", "dan": "da", "nor": "no", "fin": "fi", "hin": "hi",
}  # fmt: skip
_NAMES = {
    "french": "fr", "francais": "fr", "english": "en", "spanish": "es", "german": "de", "italian": "it",
    "portuguese": "pt", "japanese": "ja", "korean": "ko", "chinese": "zh", "russian": "ru",
}  # fmt: skip
LANGUAGE_LABELS = {
    "fr": "Français", "en": "English", "es": "Español", "de": "Deutsch", "it": "Italiano", "pt": "Português",
    "ja": "日本語", "ko": "한국어", "zh": "中文", "ru": "Русский", "nl": "Nederlands", "ar": "العربية",
    "pl": "Polski", "tr": "Türkçe", "sv": "Svenska", "da": "Dansk", "no": "Norsk", "fi": "Suomi", "hi": "हिन्दी",
}  # fmt: skip
UNKNOWN_LANG = "und"
UNKNOWN_LABEL = "Sous-titres"


def normalize_lang(token: Optional[str]) -> Optional[str]:
    """'fre', 'FR', 'french', 'fr-CA' -> 'fr'. None when the token is not a known language."""
    if not token:
        return None
    token = token.strip().lower().split("-")[0].split("_")[0]
    if token in LANGUAGE_LABELS:
        return token
    return _ISO3_TO_ISO2.get(token) or _NAMES.get(token)


def language_label(lang: str) -> str:
    return LANGUAGE_LABELS.get(lang, UNKNOWN_LABEL if lang == UNKNOWN_LANG else lang)


@dataclass(frozen=True)
class SubtitleStream:
    index: int  # global stream index, usable as `-map 0:<index>`
    codec: str
    lang: str = UNKNOWN_LANG
    title: str = ""

    @property
    def is_text(self) -> bool:
        return self.codec in TEXT_SUBTITLE_CODECS


@dataclass(frozen=True)
class MediaInfo:
    duration: Optional[int] = None
    container: Optional[str] = None
    video_codec: Optional[str] = None
    audio_codec: Optional[str] = None  # "" = analysed, no audio stream
    subtitle_streams: Tuple[SubtitleStream, ...] = field(default_factory=tuple)


# --- compatibility ----------------------------------------------------------------------------
def browser_compatible(
    container: Optional[str], video_codec: Optional[str], audio_codec: Optional[str]
) -> Optional[bool]:
    """True/False for a browser <video>; None when the file has not been analysed."""
    if container is None or video_codec is None or audio_codec is None:
        return None
    return (
        container in BROWSER_CONTAINERS
        and video_codec in BROWSER_VIDEO_CODECS
        and (audio_codec == "" or audio_codec in BROWSER_AUDIO_CODECS)
    )


def remux_decision(container: Optional[str], video_codec: Optional[str], audio_codec: Optional[str]) -> str:
    """'ok' | 'unknown' | 'remux' (video can be copied) | 'transcode' (video unsupported: not handled)."""
    compatible = browser_compatible(container, video_codec, audio_codec)
    if compatible is None:
        return "unknown"
    if compatible:
        return "ok"
    return "remux" if video_codec in BROWSER_VIDEO_CODECS else "transcode"


# --- parsing -----------------------------------------------------------------------------------
def normalize_container(format_name: Optional[str], extension: str = "") -> Optional[str]:
    if not format_name:
        return None
    names = [n.strip() for n in format_name.lower().split(",")]
    extension = extension.lower().lstrip(".")
    if "matroska" in names or "webm" in names:
        return "webm" if extension == "webm" or names == ["webm"] else "mkv"
    if "mp4" in names or "mov" in names:
        return "mov" if extension == "mov" else "mp4"
    return names[0]


def parse_ffprobe_json(data: dict, extension: str = "") -> MediaInfo:
    fmt = data.get("format") or {}
    streams = data.get("streams") or []
    video = next(
        (s for s in streams if s.get("codec_type") == "video" and not (s.get("disposition") or {}).get("attached_pic")),
        None,
    )
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    subtitles = tuple(
        SubtitleStream(
            index=int(s["index"]),
            codec=(s.get("codec_name") or "").lower(),
            lang=normalize_lang((s.get("tags") or {}).get("language")) or UNKNOWN_LANG,
            title=(s.get("tags") or {}).get("title", ""),
        )
        for s in streams
        if s.get("codec_type") == "subtitle"
    )
    duration = None
    try:
        duration = round(float(fmt["duration"]))
    except (KeyError, TypeError, ValueError):
        pass
    return MediaInfo(
        duration=duration,
        container=normalize_container(fmt.get("format_name"), extension),
        video_codec=(video.get("codec_name") or "").lower() or None if video else None,
        audio_codec=((audio.get("codec_name") or "").lower() or None) if audio else ("" if streams else None),
        subtitle_streams=subtitles,
    )


_INPUT_RE = re.compile(r"^Input #0, (.+?), from ", re.M)
_DURATION_RE = re.compile(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)")
_STREAM_RE = re.compile(r"^\s*Stream #0:(\d+)([^:\n]*): (Video|Audio|Subtitle): (\w+)(.*)$", re.M)
_LANG_RE = re.compile(r"\((\w{2,3})\)")


def parse_ffmpeg_stderr(text: str, extension: str = "") -> MediaInfo:
    """Parse the banner printed by `ffmpeg -i file` (no output file given)."""
    input_match = _INPUT_RE.search(text)
    duration = None
    duration_match = _DURATION_RE.search(text)
    if duration_match:
        hours, minutes, seconds = duration_match.groups()
        duration = round(int(hours) * 3600 + int(minutes) * 60 + float(seconds))
    video = audio = None
    has_streams = False
    subtitles: List[SubtitleStream] = []
    for match in _STREAM_RE.finditer(text):
        index, head, kind, codec, rest = match.groups()
        has_streams = True
        codec = codec.lower()
        if kind == "Video" and video is None and "attached pic" not in rest:
            video = codec
        elif kind == "Audio" and audio is None:
            audio = codec
        elif kind == "Subtitle":
            lang_match = _LANG_RE.search(head)
            lang = normalize_lang(lang_match.group(1)) if lang_match else None
            subtitles.append(SubtitleStream(index=int(index), codec=codec, lang=lang or UNKNOWN_LANG))
    return MediaInfo(
        duration=duration,
        container=normalize_container(input_match.group(1), extension) if input_match else None,
        video_codec=video,
        audio_codec=audio if audio else ("" if has_streams else None),
        subtitle_streams=tuple(subtitles),
    )


# --- running the tools -------------------------------------------------------------------------
def ffmpeg_exe() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


_cache: Dict[tuple, Optional[MediaInfo]] = {}


def probe(path) -> Optional[MediaInfo]:
    """Analyse a file. None when unreadable. Results are memoised per (path, size, mtime)."""
    path = Path(path)
    try:
        stat = path.stat()
    except OSError:
        return None
    key = (str(path), stat.st_size, stat.st_mtime_ns)
    if key in _cache:
        return _cache[key]
    info = _run_probe(path)
    if len(_cache) > 2000:
        _cache.clear()
    _cache[key] = info
    return info


def _run_probe(path: Path) -> Optional[MediaInfo]:
    ffprobe = shutil.which("ffprobe")
    try:
        if ffprobe:
            out = subprocess.run(
                [ffprobe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                capture_output=True, text=True, timeout=120, check=True, encoding="utf-8", errors="replace",
            )  # fmt: skip
            return parse_ffprobe_json(json.loads(out.stdout), path.suffix)
        # `ffmpeg -i` without output exits with status 1 but prints everything we need on stderr.
        out = subprocess.run(
            [ffmpeg_exe(), "-hide_banner", "-i", str(path)],
            capture_output=True, text=True, timeout=120, encoding="utf-8", errors="replace",
            env={**os.environ, "AV_LOG_FORCE_NOCOLOR": "1"},
        )  # fmt: skip
        info = parse_ffmpeg_stderr(out.stderr, path.suffix)
        return info if info.container else None
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError, ImportError) as exc:
        logger.warning("Cannot analyse %s: %s", path, exc)
        return None
