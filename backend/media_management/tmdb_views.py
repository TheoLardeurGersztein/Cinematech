from rest_framework.exceptions import APIException, NotFound, ParseError
from rest_framework.response import Response
from rest_framework.views import APIView

from . import tmdb
from .models import Movie, Series

DETAIL_KEYS = (
    "tmdb_id", "media_type", "title", "year", "poster", "backdrop", "overview", "vote_average", "library_id",
    "release_date", "runtime", "number_of_seasons", "number_of_episodes", "genres", "cast", "trailer_youtube_key",
)  # fmt: skip


class BadGateway(APIException):
    status_code = 502
    default_detail = "TMDB is unreachable."
    default_code = "bad_gateway"


class TmdbView(APIView):
    """Maps TmdbNotFound -> 404 and TmdbError -> 502."""

    def handle_exception(self, exc):
        if isinstance(exc, tmdb.TmdbNotFound):
            exc = NotFound("Unknown TMDB identifier.")
        elif isinstance(exc, tmdb.TmdbError):
            exc = BadGateway(str(exc))
        return super().handle_exception(exc)

    @staticmethod
    def kind(request, default="movie"):
        kind = request.query_params.get("type", default)
        if kind not in tmdb.KINDS:
            raise ParseError("type must be 'movie' or 'tv'.")
        return kind


def add_library_ids(kind, items):
    """Fill `library_id` (one query) for TmdbItem dicts."""
    model = Movie if kind == "movie" else Series
    ids = {item["tmdb_id"] for item in items}
    local = dict(model.objects.filter(tmdb_id__in=ids).values_list("tmdb_id", "pk"))
    return [dict(item, library_id=local.get(item["tmdb_id"])) for item in items]


class TmdbSearch(TmdbView):
    def get(self, request):
        query = request.query_params.get("q", "").strip()
        if not query:
            raise ParseError("q is required.")
        kind = self.kind(request)
        try:
            page = max(int(request.query_params.get("page", 1)), 1)
        except ValueError:
            raise ParseError("page must be an integer.") from None
        data = tmdb.search_items(kind, query, page)
        data["results"] = add_library_ids(kind, data["results"])
        return Response(data)


class TmdbDiscoverRows(TmdbView):
    def get(self, request):
        kind = self.kind(request)
        rows = tmdb.discover_rows(kind)
        everything = add_library_ids(kind, [item for row in rows for item in row["items"]])
        by_id = {item["tmdb_id"]: item["library_id"] for item in everything}
        return Response(
            [
                {"genre": row["genre"], "items": [dict(i, library_id=by_id.get(i["tmdb_id"])) for i in row["items"]]}
                for row in rows
            ]
        )


class TmdbDetail(TmdbView):
    kind_name = "movie"

    def get(self, request, tmdb_id):
        data = tmdb.detail(self.kind_name, tmdb_id)
        data = add_library_ids(self.kind_name, [data])[0]
        return Response({key: data[key] for key in DETAIL_KEYS})


class TmdbMovieDetail(TmdbDetail):
    kind_name = "movie"


class TmdbTvDetail(TmdbDetail):
    kind_name = "tv"
