"""Single entry point to the TMDB API (v3, Bearer read token).

- one shared `requests.Session` with retries on 429/5xx and a (connect, read) timeout;
- query parameters always go through `params=` (proper URL encoding);
- every failure is raised as `TmdbError` (unreachable / bad answer) or `TmdbNotFound` (404);
- responses are cached with the Django cache.
"""

import hashlib
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any, Dict, List, Optional

import requests
from django.conf import settings
from django.core.cache import cache
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

API_BASE = "https://api.themoviedb.org/3"
IMAGE_BASE = "https://image.tmdb.org/t/p"
TIMEOUT = (3.05, 10)
MAX_WORKERS = 8

GENRES_TTL = 24 * 3600
DETAILS_TTL = 24 * 3600
DISCOVER_TTL = 6 * 3600
SEARCH_TTL = 10 * 60

KINDS = ("movie", "tv")

_session: Optional[requests.Session] = None
_session_lock = threading.Lock()


class TmdbError(Exception):
    """TMDB is unreachable or returned an unusable answer (mapped to HTTP 502)."""


class TmdbNotFound(TmdbError):
    """TMDB does not know the requested resource (mapped to HTTP 404)."""


def _get_session() -> requests.Session:
    global _session
    with _session_lock:
        if _session is None:
            retry = Retry(
                total=3,
                backoff_factor=0.5,
                status_forcelist=(429, 500, 502, 503, 504),
                allowed_methods=frozenset({"GET"}),
                respect_retry_after_header=True,
            )
            session = requests.Session()
            session.mount("https://", HTTPAdapter(max_retries=retry))
            session.headers.update({"accept": "application/json"})
            _session = session
        return _session


def language() -> str:
    return settings.TMDB_LANGUAGE


def image_url(path: Optional[str], size: str) -> Optional[str]:
    return f"{IMAGE_BASE}/{size}{path}" if path else None


def _request(path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    token = settings.TMDB_READ_TOKEN
    if not token:
        raise TmdbError("TMDB_READ_TOKEN is not configured.")
    try:
        response = _get_session().get(
            f"{API_BASE}/{path.lstrip('/')}",
            params=params,
            headers={"Authorization": f"Bearer {token}"},
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        logger.warning("TMDB request failed (%s): %s", path, exc)
        raise TmdbError(f"TMDB unreachable: {exc.__class__.__name__}") from exc
    if response.status_code == 404:
        raise TmdbNotFound(f"TMDB resource not found: {path}")
    if response.status_code != 200:
        logger.warning("TMDB answered %s for %s", response.status_code, path)
        raise TmdbError(f"TMDB answered HTTP {response.status_code}")
    try:
        return response.json()
    except ValueError as exc:
        raise TmdbError("TMDB returned invalid JSON") from exc


def _cached(key: str, ttl: int, fetch):
    value = cache.get(key)
    if value is None:
        value = fetch()
        cache.set(key, value, ttl)
    return value


def _check_kind(kind: str) -> None:
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")


def _year(value: Optional[str]) -> Optional[int]:
    if value and len(value) >= 4 and value[:4].isdigit():
        return int(value[:4])
    return None


def parse_date(value: Optional[str]) -> Optional[date]:
    try:
        return date.fromisoformat(value) if value else None
    except ValueError:
        return None


def normalize_item(kind: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    """TMDB list/detail entry -> contract `TmdbItem`."""
    is_movie = kind == "movie"
    release = raw.get("release_date") if is_movie else raw.get("first_air_date")
    return {
        "tmdb_id": raw["id"],
        "media_type": "movie" if is_movie else "series",
        "title": (raw.get("title") if is_movie else raw.get("name")) or "",
        "year": _year(release),
        "poster": image_url(raw.get("poster_path"), "w500"),
        "backdrop": image_url(raw.get("backdrop_path"), "w1280"),
        "overview": raw.get("overview") or "",
        "vote_average": round(raw["vote_average"], 1) if raw.get("vote_average") is not None else None,
        "library_id": None,
    }


def genres(kind: str) -> List[Dict[str, Any]]:
    _check_kind(kind)

    def fetch():
        data = _request(f"genre/{kind}/list", {"language": language()})
        return [{"id": g["id"], "name": g["name"]} for g in data.get("genres", [])]

    return _cached(f"tmdb:genres:{kind}:{language()}", GENRES_TTL, fetch)


def search(kind: str, query: str, page: int = 1, year: Optional[int] = None) -> Dict[str, Any]:
    """Raw TMDB search page. `year` is only sent when given."""
    _check_kind(kind)
    params: Dict[str, Any] = {"query": query, "page": page, "language": language(), "include_adult": "false"}
    if year:
        params["primary_release_year" if kind == "movie" else "first_air_date_year"] = year
    digest = hashlib.sha1(query.casefold().encode("utf-8")).hexdigest()
    key = f"tmdb:search:{kind}:{language()}:{page}:{year}:{digest}"
    return _cached(key, SEARCH_TTL, lambda: _request(f"search/{kind}", params))


def search_items(kind: str, query: str, page: int = 1) -> Dict[str, Any]:
    data = search(kind, query, page)
    return {
        "page": data.get("page", page),
        "total_pages": data.get("total_pages", 1),
        "results": [normalize_item(kind, r) for r in data.get("results", [])],
    }


def find_best_match(kind: str, title: str, year: Optional[int] = None) -> Optional[Dict[str, Any]]:
    """First search result for title (+ year), or None."""
    results = search(kind, title, 1, year).get("results", [])
    return results[0] if results else None


def _discover_genre(kind: str, genre_id: int) -> List[Dict[str, Any]]:
    data = _request(
        f"discover/{kind}",
        {
            "with_genres": genre_id,
            "sort_by": "popularity.desc",
            "vote_count.gte": 200,
            "language": language(),
            "include_adult": "false",
            "page": 1,
        },
    )
    return [normalize_item(kind, r) for r in data.get("results", [])]


def discover_rows(kind: str) -> List[Dict[str, Any]]:
    """One row per TMDB genre (real genre ids), fetched in parallel, cached 6 h."""
    _check_kind(kind)

    def fetch():
        genre_list = genres(kind)
        if not genre_list:
            return []
        with ThreadPoolExecutor(max_workers=min(MAX_WORKERS, len(genre_list))) as pool:
            results = list(pool.map(lambda g: _discover_genre(kind, g["id"]), genre_list))
        return [{"genre": g, "items": items} for g, items in zip(genre_list, results, strict=True) if items]

    return _cached(f"tmdb:discover:{kind}:{language()}", DISCOVER_TTL, fetch)


def detail_raw(kind: str, tmdb_id: int) -> Dict[str, Any]:
    _check_kind(kind)
    params = {
        "language": language(),
        "append_to_response": "credits,videos",
        "include_video_language": f"{language()[:2]},en,null",
    }
    return _cached(
        f"tmdb:detail:{kind}:{language()}:{tmdb_id}", DETAILS_TTL, lambda: _request(f"{kind}/{tmdb_id}", params)
    )


def detail(kind: str, tmdb_id: int) -> Dict[str, Any]:
    """Contract `TmdbDetail` (plus `genre_ids`/`original_language`, used by the importer)."""
    raw = detail_raw(kind, tmdb_id)
    item = normalize_item(kind, raw)
    videos = [v for v in raw.get("videos", {}).get("results", []) if v.get("site") == "YouTube"]
    videos.sort(key=lambda v: (v.get("type") != "Trailer", not v.get("official", False)))
    if kind == "movie":
        runtime = raw.get("runtime") or None
        release = raw.get("release_date") or None
    else:
        episode_runtimes = raw.get("episode_run_time") or []
        runtime = episode_runtimes[0] if episode_runtimes else None
        release = raw.get("first_air_date") or None
    item.update(
        {
            "release_date": release,
            "runtime": runtime,
            "number_of_seasons": raw.get("number_of_seasons"),
            "number_of_episodes": raw.get("number_of_episodes"),
            "genres": [g["name"] for g in raw.get("genres", [])],
            "cast": [c["name"] for c in raw.get("credits", {}).get("cast", [])[:10]],
            "trailer_youtube_key": videos[0]["key"] if videos else None,
            "genre_ids": [g["id"] for g in raw.get("genres", [])],
            "original_language": raw.get("original_language"),
        }
    )
    return item


def season(tmdb_id: int, season_number: int) -> Dict[str, Any]:
    key = f"tmdb:season:{language()}:{tmdb_id}:{season_number}"
    return _cached(key, DETAILS_TTL, lambda: _request(f"tv/{tmdb_id}/season/{season_number}", {"language": language()}))
