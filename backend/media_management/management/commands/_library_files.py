"""Shared helpers for the commands that walk over the files of the library."""

from typing import Iterator, Optional, Tuple

from media_management import streaming
from media_management.models import Episode, Movie


def library_items(movies: bool = True, series: bool = True) -> Iterator[Tuple[str, object, Optional[object]]]:
    """Yield (kind, instance, absolute path or None) for every Movie / Episode that has a file_path."""
    sources = []
    if movies:
        sources.append(("movie", Movie.objects.exclude(file_path=None).exclude(file_path="").order_by("id")))
    if series:
        qs = Episode.objects.exclude(file_path=None).exclude(file_path="").select_related("series").order_by("id")
        sources.append(("episode", qs))
    for kind, queryset in sources:
        for obj in queryset:
            resolved = streaming.resolve_file(kind, obj.file_path)
            yield kind, obj, (resolved[0] if resolved and resolved[0].is_file() else None)


def label(kind: str, obj) -> str:
    return f"{kind} {obj.pk}: {obj.file_path}"
