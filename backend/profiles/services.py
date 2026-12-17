"""Progress, next-episode and continue-watching logic (ORM only, constant number of queries)."""

from typing import Any, Dict, Iterable, Optional

from django.db.models import Case, Exists, F, IntegerField, OuterRef, Q, QuerySet, Subquery, When

from media_management.models import Episode, Movie, Series

from .models import ProfileEpisode, ProfileMovie

MOVIE_COMPLETE_RATIO = 0.9
EPISODE_COMPLETE_RATIO = 0.85


# --- Progress -----------------------------------------------------------------------------------
def effective_duration(duration: Optional[int], runtime: Optional[int]) -> Optional[int]:
    """Seconds: measured file duration, else TMDB runtime (minutes)."""
    if duration:
        return duration
    if runtime:
        return runtime * 60
    return None


def progress_payload(progress, duration: Optional[int]) -> Optional[Dict[str, Any]]:
    """Contract `Progress` for a ProfileMovie / ProfileEpisode (or None)."""
    if progress is None:
        return None
    if progress.completed:
        percent = 100
    elif duration:
        percent = min(100, round(progress.position * 100 / duration))
    else:
        percent = 0
    return {
        "position": progress.position,
        "duration": duration,
        "percent": percent,
        "completed": progress.completed,
        "updated_at": progress.updated_at,
    }


def save_progress(profile, target, position: Optional[int], completed: Optional[bool]):
    """Create/update the progress of `profile` on a Movie or an Episode and return it.

    `completed` defaults to position >= 90 % (movie) / 85 % (episode) of the duration.
    `completed=True` without position stores the full duration ("mark as seen").
    """
    is_movie = isinstance(target, Movie)
    model = ProfileMovie if is_movie else ProfileEpisode
    ratio = MOVIE_COMPLETE_RATIO if is_movie else EPISODE_COMPLETE_RATIO
    duration = effective_duration(target.duration, target.runtime)
    lookup = {"profile": profile, "movie" if is_movie else "episode": target}
    existing = model.objects.filter(**lookup).first()
    if position is None:
        position = existing.position if existing else 0
        if completed and duration:
            position = duration
    if completed is None:
        completed = bool(duration) and position >= ratio * duration
    obj, _ = model.objects.update_or_create(**lookup, defaults={"position": position, "completed": completed})
    return obj, duration


# --- Series state, next episode ----------------------------------------------------------------
def annotate_series(queryset: QuerySet, profile) -> QuerySet:
    """Annotate Series with last_* (latest touched episode), last_activity and next_episode_id.

    next_episode_id: last touched episode if unfinished; the following local episode if finished
    (NULL when there is none); the first local episode when nothing was watched.
    """
    last = ProfileEpisode.objects.filter(profile=profile, episode__series=OuterRef("pk")).order_by("-updated_at", "-id")
    local = Episode.objects.filter(series=OuterRef("pk"))
    following = local.filter(
        Q(season_number=OuterRef("last_season"), episode_number__gt=OuterRef("last_number"))
        | Q(season_number__gt=OuterRef("last_season"))
    ).order_by("season_number", "episode_number")
    first = local.order_by("season_number", "episode_number")
    return (
        queryset.annotate(
            last_episode_id=Subquery(last.values("episode_id")[:1]),
            last_completed=Subquery(last.values("completed")[:1]),
            last_activity=Subquery(last.values("updated_at")[:1]),
            last_season=Subquery(last.values("episode__season_number")[:1]),
            last_number=Subquery(last.values("episode__episode_number")[:1]),
        )
        .annotate(after_id=Subquery(following.values("id")[:1]), first_id=Subquery(first.values("id")[:1]))
        .annotate(
            next_episode_id=Case(
                When(last_episode_id__isnull=True, then=F("first_id")),
                When(last_completed=True, then=F("after_id")),
                default=F("last_episode_id"),
                output_field=IntegerField(),
            )
        )
    )


SERIES_UNWATCHED = Q(last_episode_id__isnull=True)
SERIES_COMPLETED = Q(last_completed=True, after_id__isnull=True)
SERIES_IN_PROGRESS = Q(last_episode_id__isnull=False) & ~SERIES_COMPLETED


def series_status_filter(queryset: QuerySet, status: str) -> QuerySet:
    """Filter an `annotate_series` queryset by unwatched / in_progress / completed."""
    condition = {"unwatched": SERIES_UNWATCHED, "completed": SERIES_COMPLETED, "in_progress": SERIES_IN_PROGRESS}[
        status
    ]
    return queryset.filter(condition)


def attach_next_episodes(series_list: Iterable[Series], profile) -> None:
    """Set `next_episode_obj` (Episode with `profile_progress` list) on annotated series: 2 queries."""
    series_list = list(series_list)
    ids = [s.next_episode_id for s in series_list if s.next_episode_id]
    episodes = Episode.objects.in_bulk(ids)
    progress = {p.episode_id: p for p in ProfileEpisode.objects.filter(profile=profile, episode_id__in=ids)}
    for series in series_list:
        episode = episodes.get(series.next_episode_id)
        if episode is not None:
            episode.profile_progress = progress.get(episode.pk)
        series.next_episode_obj = episode


# --- Movie state ---------------------------------------------------------------------------------
def movie_status_filter(queryset: QuerySet, profile, status: str) -> QuerySet:
    rows = ProfileMovie.objects.filter(profile=profile, movie=OuterRef("pk"))
    touched = Exists(rows.filter(Q(position__gt=0) | Q(completed=True)))
    if status == "unwatched":
        return queryset.filter(~touched)
    if status == "completed":
        return queryset.filter(Exists(rows.filter(completed=True)))
    return queryset.filter(Exists(rows.filter(completed=False, position__gt=0)))  # in_progress


def continue_watching(profile, limit: int = 20):
    """Movies in progress + unfinished series, most recent activity first. Returns (kind, obj) pairs."""
    movies = list(
        Movie.objects.filter(
            Exists(ProfileMovie.objects.filter(profile=profile, movie=OuterRef("pk"), completed=False, position__gt=0))
        )
        .annotate(
            last_activity=Subquery(
                ProfileMovie.objects.filter(profile=profile, movie=OuterRef("pk")).values("updated_at")[:1]
            )
        )
        .order_by("-last_activity")[:limit]
    )
    series = list(
        series_status_filter(annotate_series(Series.objects.all(), profile), "in_progress").order_by("-last_activity")[
            :limit
        ]
    )
    merged = sorted(movies + series, key=lambda obj: obj.last_activity, reverse=True)
    return merged[:limit]
