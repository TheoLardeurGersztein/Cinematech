"""Library import: video files on disk -> Movie / Series / Episode rows (idempotent)."""

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from guessit import guessit

from . import media_info, subtitles, tmdb
from .models import Episode, Movie, MovieGenre, Series, SeriesGenre

logger = logging.getLogger(__name__)

VIDEO_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".m4v", ".webm", ".wmv", ".mpg", ".mpeg"}
REMUX_SUFFIX = ".remux.mp4"  # written by `remux_library` next to the original, which is then ignored by the scan


@dataclass
class ScanReport:
    added: List[str] = field(default_factory=list)
    updated: List[str] = field(default_factory=list)
    already_exists: List[str] = field(default_factory=list)
    not_found: List[str] = field(default_factory=list)
    unparsed: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    def summary(self, label: str) -> str:
        lines = [
            f"{label}: {len(self.added)} added, {len(self.updated)} updated, {len(self.already_exists)} already known"
        ]
        for name, items in (
            ("not found on TMDB", self.not_found),
            ("unparsable file names", self.unparsed),
            ("errors", self.errors),
        ):
            if items:
                lines.append(f"  {name} ({len(items)}):")
                lines.extend(f"    - {item}" for item in items)
        return "\n".join(lines)


def _single(value):
    """First item when guessit found several candidates (it then returns a list, e.g. two years)."""
    if isinstance(value, list):
        return value[0] if value else None
    return value


def _is_hidden(path: Path, root: Path) -> bool:
    return any(part.startswith(".") for part in path.relative_to(root).parts)


def _has_remux(path: Path) -> bool:
    return not path.name.endswith(REMUX_SUFFIX) and path.with_name(path.stem + REMUX_SUFFIX).exists()


def video_files(root: Path) -> List[Path]:
    if not root.is_dir():
        return []
    return sorted(
        p
        for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS and not _is_hidden(p, root) and not _has_remux(p)
    )


def probe_duration(path: Path) -> Optional[int]:
    """Duration in whole seconds (ffprobe, else ffmpeg -i). None when unreadable."""
    info = media_info.probe(path)
    return info.duration if info else None


def info_fields(path: Path) -> Dict:
    """container / video_codec / audio_codec model values for a file (all None when unreadable)."""
    info = media_info.probe(path)
    return {
        "container": info.container if info else None,
        "video_codec": info.video_codec if info else None,
        "audio_codec": info.audio_codec if info else None,
    }


def refresh_file_info(obj, path: Path) -> bool:
    """Fill the missing duration / container / codecs of a Movie or Episode. True when something changed."""
    fields = []
    if obj.duration is None:
        obj.duration = probe_duration(path)
        fields.append("duration")
    if obj.container is None:
        for name, value in info_fields(path).items():
            setattr(obj, name, value)
        fields += ["container", "video_codec", "audio_codec"]
    changed = any(getattr(obj, name) is not None for name in fields)
    if changed:
        obj.save(update_fields=fields)
    return changed


def _relative(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def _ensure_genres(model, ids: List[int], names: List[str]) -> List[int]:
    for genre_id, name in zip(ids, names, strict=False):
        model.objects.update_or_create(id=genre_id, defaults={"name": name})
    return ids


def _metadata_fields(detail: Dict) -> Dict:
    return {
        "tmdb_id": detail["tmdb_id"],
        "title": detail["title"],
        "poster": detail["poster"],
        "backdrop": detail["backdrop"],
        "synopsis": detail["overview"],
        "vote_average": detail["vote_average"],
        "original_language": detail["original_language"],
    }


def scan_movies(root: Optional[Path] = None, dry_run: bool = False) -> ScanReport:
    root = Path(root or settings.MEDIA_MOVIES_DIR)
    report = ScanReport()
    for path in video_files(root):
        rel = _relative(path, root)
        try:
            _scan_movie_file(path, rel, dry_run, report)
        except tmdb.TmdbError as exc:
            report.errors.append(f"{rel}: {exc}")
    return report


def _scan_movie_file(path: Path, rel: str, dry_run: bool, report: ScanReport) -> None:
    known = Movie.objects.filter(file_path=rel).first()
    if known is not None:
        changed = False
        if not dry_run:
            changed = refresh_file_info(known, path)
            subtitles.sync_sidecars(known, path)
        (report.updated if changed else report.already_exists).append(rel)
        return
    info = guessit(path.name, {"type": "movie"})
    title, year = _single(info.get("title")), _single(info.get("year"))
    if not title:
        report.unparsed.append(rel)
        return
    match = tmdb.find_best_match("movie", str(title), year)
    if match is None:
        report.not_found.append(f"{rel} (searched: {title} {year or ''})".strip())
        return
    existing = Movie.objects.filter(tmdb_id=match["id"]).first()
    if existing is not None and existing.file_path and existing.file_path != rel:
        report.errors.append(f"{rel}: TMDB {match['id']} is already linked to {existing.file_path}")
        return
    if dry_run:
        report.added.append(f"{rel} -> {match.get('title')}")
        return
    detail = tmdb.detail("movie", match["id"])
    duration = probe_duration(path)
    with transaction.atomic():
        values = _metadata_fields(detail)
        values.update(
            release_date=tmdb.parse_date(detail["release_date"]),
            runtime=detail["runtime"],
            file_path=rel,
            duration=duration,
            **info_fields(path),
        )
        if existing is not None:
            for key, value in values.items():
                setattr(existing, key, value)
            existing.save()
            movie = existing
            report.updated.append(rel)
        else:
            movie = Movie.objects.create(added_at=timezone.now(), **values)
            report.added.append(f"{rel} -> {movie.title}")
        movie.genres.set(_ensure_genres(MovieGenre, detail["genre_ids"], detail["genres"]))
    subtitles.sync_sidecars(movie, path)


def scan_series(root: Optional[Path] = None, dry_run: bool = False) -> ScanReport:
    root = Path(root or settings.MEDIA_SERIES_DIR)
    report = ScanReport()
    groups: Dict[tuple, List[tuple]] = {}
    for path in video_files(root):
        rel = _relative(path, root)
        info = guessit(rel, {"type": "episode"})
        title, episode = _single(info.get("title")), _single(info.get("episode"))
        if not title or episode is None:
            report.unparsed.append(rel)
            continue
        season = _single(info.get("season"))
        if season is None:  # not `or 1`: season 0 holds the specials
            season = 1
        groups.setdefault((str(title).casefold(), _single(info.get("year"))), []).append(
            (path, rel, str(title), season, episode)
        )
    for (_, year), files in groups.items():
        title = files[0][2]
        try:
            _scan_series_group(title, year, files, dry_run, report)
        except tmdb.TmdbError as exc:
            report.errors.append(f"{title}: {exc}")
    return report


def _scan_series_group(title: str, year: Optional[int], files: List[tuple], dry_run: bool, report: ScanReport) -> None:
    match = tmdb.find_best_match("tv", title, year)
    if match is None:
        report.not_found.extend(f"{rel} (searched: {title})" for _, rel, *_ in files)
        return
    if dry_run:
        report.added.extend(f"{rel} -> {match.get('name')}" for _, rel, *_ in files)
        return
    detail = tmdb.detail("tv", match["id"])
    series = Series.objects.filter(tmdb_id=match["id"]).first()
    values = _metadata_fields(detail)
    values.update(
        first_air_date=tmdb.parse_date(detail["release_date"]),
        number_of_seasons=detail["number_of_seasons"],
        number_of_episodes=detail["number_of_episodes"],
    )
    with transaction.atomic():
        if series is None:
            series = Series.objects.create(added_at=timezone.now(), **values)
        else:
            for key, value in values.items():
                setattr(series, key, value)
            series.save()
        series.genres.set(_ensure_genres(SeriesGenre, detail["genre_ids"], detail["genres"]))
    seasons: Dict[int, Dict[int, dict]] = {}
    for path, rel, _, season_number, episode_number in files:
        existing = Episode.objects.filter(file_path=rel).first()
        if existing is not None and existing.duration is not None:
            if refresh_file_info(existing, path):
                report.updated.append(rel)
            else:
                report.already_exists.append(rel)
            subtitles.sync_sidecars(existing, path)
            continue
        if season_number not in seasons:
            try:
                data = tmdb.season(match["id"], season_number)
            except tmdb.TmdbNotFound:
                data = {}
            seasons[season_number] = {e["episode_number"]: e for e in data.get("episodes", [])}
        meta = seasons[season_number].get(episode_number, {})
        episode = (
            existing
            or Episode.objects.filter(series=series, season_number=season_number, episode_number=episode_number).first()
            or Episode(series=series, season_number=season_number, episode_number=episode_number)
        )
        was_new = episode.pk is None
        episode.title = meta.get("name") or episode.title or f"Episode {episode_number}"
        episode.overview = meta.get("overview") or episode.overview
        episode.runtime = meta.get("runtime") or episode.runtime
        episode.release_date = tmdb.parse_date(meta.get("air_date")) or episode.release_date
        episode.file_path = rel
        episode.duration = probe_duration(path)
        for name, value in info_fields(path).items():
            setattr(episode, name, value)
        episode.save()
        subtitles.sync_sidecars(episode, path)
        (report.added if was_new else report.updated).append(
            f"{rel} -> {series.title} S{season_number}E{episode_number}"
        )
