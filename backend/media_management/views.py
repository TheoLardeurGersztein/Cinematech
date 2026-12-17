from django.db.models import Count, Prefetch, Q, prefetch_related_objects
from rest_framework import mixins, viewsets
from rest_framework.exceptions import ParseError
from rest_framework.response import Response
from rest_framework.views import APIView

from profiles.context import ProfileMixin
from profiles.models import ProfileEpisode, ProfileMovie
from profiles.services import annotate_series, attach_next_episodes, continue_watching

from .filters import MovieFilter, SeriesFilter
from .models import Episode, Movie, MovieGenre, Series, SeriesGenre
from .serializers import (
    EpisodeDetailSerializer,
    MovieDetailSerializer,
    MovieItemSerializer,
    SeriesDetailSerializer,
    SeriesItemSerializer,
    serialize_media,
)

HOME_ROW_SIZE = 20
HOME_GENRE_ROWS = 6


def movie_progress_prefetch(profile):
    return Prefetch(
        "profilemovie_set", queryset=ProfileMovie.objects.filter(profile=profile), to_attr="profile_progress"
    )


class LibraryMovies(ProfileMixin, viewsets.ReadOnlyModelViewSet):
    filterset_class = MovieFilter

    def get_serializer_class(self):
        return MovieDetailSerializer if self.action == "retrieve" else MovieItemSerializer

    def get_queryset(self):
        queryset = Movie.objects.prefetch_related("genres")
        if self.action == "retrieve":
            queryset = queryset.prefetch_related("subtitles")
        profile = self.get_profile(required=False)
        if profile is not None:
            queryset = queryset.prefetch_related(movie_progress_prefetch(profile))
        return queryset


class LibrarySeries(ProfileMixin, viewsets.ReadOnlyModelViewSet):
    filterset_class = SeriesFilter

    def get_serializer_class(self):
        return SeriesDetailSerializer if self.action == "retrieve" else SeriesItemSerializer

    def get_queryset(self):
        queryset = Series.objects.prefetch_related("genres")
        profile = self.get_profile(required=False)
        if self.action == "retrieve":
            episodes = Episode.objects.order_by("season_number", "episode_number").prefetch_related("subtitles")
            if profile is not None:
                episodes = episodes.prefetch_related(
                    Prefetch(
                        "profileepisode_set",
                        queryset=ProfileEpisode.objects.filter(profile=profile),
                        to_attr="profile_progress",
                    )
                )
            queryset = queryset.prefetch_related(Prefetch("episodes", queryset=episodes))
        if profile is not None:
            queryset = annotate_series(queryset, profile)
        return queryset

    def paginate_queryset(self, queryset):
        page = super().paginate_queryset(queryset)
        profile = self.get_profile(required=False)
        if page is not None and profile is not None:
            attach_next_episodes(page, profile)
        return page

    def get_object(self):
        obj = super().get_object()
        profile = self.get_profile(required=False)
        if profile is not None:
            attach_next_episodes([obj], profile)
        return obj


class LibraryEpisodes(ProfileMixin, viewsets.GenericViewSet, mixins.RetrieveModelMixin):
    """Single episode for the watch page, with the neighbouring available episodes."""

    serializer_class = EpisodeDetailSerializer
    pagination_class = None
    filter_backends: list = []

    def get_queryset(self):
        queryset = Episode.objects.select_related("series").prefetch_related("subtitles")
        profile = self.get_profile(required=False)
        if profile is not None:
            queryset = queryset.prefetch_related(
                Prefetch(
                    "profileepisode_set",
                    queryset=ProfileEpisode.objects.filter(profile=profile),
                    to_attr="profile_progress",
                )
            )
        return queryset

    def get_object(self):
        episode = super().get_object()
        siblings = Episode.objects.filter(series_id=episode.series_id)
        season, number = episode.season_number, episode.episode_number
        previous = siblings.filter(Q(season_number__lt=season) | Q(season_number=season, episode_number__lt=number))
        following = siblings.filter(Q(season_number__gt=season) | Q(season_number=season, episode_number__gt=number))
        episode.previous_id = (
            previous.order_by("-season_number", "-episode_number").values_list("pk", flat=True).first()
        )
        episode.next_id = following.order_by("season_number", "episode_number").values_list("pk", flat=True).first()
        return episode


class GenreList(APIView):
    def get(self, request):
        kind = request.query_params.get("type", "movie")
        if kind not in ("movie", "series"):
            raise ParseError("type must be 'movie' or 'series'.")
        model = MovieGenre if kind == "movie" else SeriesGenre
        relation = "movie" if kind == "movie" else "series"
        genres = model.objects.annotate(n=Count(relation)).filter(n__gt=0).order_by("name")
        return Response([{"id": g.id, "name": g.name} for g in genres])


class HomeView(ProfileMixin, APIView):
    def get(self, request):
        profile = self.get_profile()
        rows = []

        watching = continue_watching(profile, HOME_ROW_SIZE)
        watching_movies = [o for o in watching if isinstance(o, Movie)]
        watching_series = [o for o in watching if isinstance(o, Series)]
        prefetch_related_objects(watching_movies, "genres", movie_progress_prefetch(profile))
        prefetch_related_objects(watching_series, "genres")
        attach_next_episodes(watching_series, profile)
        if watching:
            rows.append({"key": "continue_watching", "items": [serialize_media(o) for o in watching]})

        recent_movies = list(
            Movie.objects.prefetch_related("genres", movie_progress_prefetch(profile)).order_by("-added_at", "-id")[
                :HOME_ROW_SIZE
            ]
        )
        rows.append({"key": "recent_movies", "items": [serialize_media(m) for m in recent_movies]})
        recent_series = list(
            annotate_series(Series.objects.prefetch_related("genres"), profile).order_by("-added_at", "-id")[
                :HOME_ROW_SIZE
            ]
        )
        attach_next_episodes(recent_series, profile)
        rows.append({"key": "recent_series", "items": [serialize_media(s) for s in recent_series]})

        top_genres = (
            MovieGenre.objects.annotate(n=Count("movie")).filter(n__gt=0).order_by("-n", "name")[:HOME_GENRE_ROWS]
        )
        for genre in top_genres:
            movies = (
                Movie.objects.filter(genres=genre)
                .prefetch_related("genres", movie_progress_prefetch(profile))
                .order_by("-vote_average", "title")[:HOME_ROW_SIZE]
            )
            rows.append(
                {
                    "key": "genre",
                    "genre": {"id": genre.id, "name": genre.name},
                    "items": [serialize_media(m) for m in movies],
                }
            )

        return Response({"featured": self._featured(watching, recent_movies, recent_series), "rows": rows})

    @staticmethod
    def _featured(watching, recent_movies, recent_series):
        for obj in watching:
            if obj.backdrop:
                return serialize_media(obj)
        candidates = [o for o in recent_movies + recent_series if o.backdrop]
        if not candidates:
            return None
        return serialize_media(max(candidates, key=lambda o: o.added_at))
