from rest_framework import serializers

from profiles.services import effective_duration, progress_payload

from .media_info import browser_compatible
from .models import Episode, Movie, Series
from .streaming import stream_url


def _first(items):
    return items[0] if items else None


class FileInfoMixin(serializers.Serializer):
    """`subtitles` and `playback` (Vague 2) for a Movie or an Episode."""

    subtitles = serializers.SerializerMethodField()
    playback = serializers.SerializerMethodField()

    def get_subtitles(self, obj):
        return [
            {"id": sub.pk, "lang": sub.lang, "label": sub.label, "url": stream_url("subtitle", sub.pk)}
            for sub in obj.subtitles.all()
        ]

    def get_playback(self, obj):
        if not obj.file_path or (obj.container is None and obj.video_codec is None):
            return None
        return {
            "container": obj.container,
            "video_codec": obj.video_codec,
            "audio_codec": obj.audio_codec,
            "browser_compatible": browser_compatible(obj.container, obj.video_codec, obj.audio_codec),
        }


class EpisodeSerializer(FileInfoMixin, serializers.ModelSerializer):
    """Contract `Episode`. Expects an optional `profile_progress` (list or object) on the instance."""

    stream_url = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()

    class Meta:
        model = Episode
        fields = ["id", "season_number", "episode_number", "title", "overview", "runtime", "stream_url", "progress",
                  "subtitles", "playback"]  # fmt: skip

    def get_stream_url(self, obj):
        return stream_url("episode", obj.pk) if obj.file_path else None

    def get_progress(self, obj):
        progress = getattr(obj, "profile_progress", None)
        if isinstance(progress, list):
            progress = _first(progress)
        return progress_payload(progress, effective_duration(obj.duration, obj.runtime))


class NextEpisodeSerializer(EpisodeSerializer):
    class Meta(EpisodeSerializer.Meta):
        fields = ["id", "season_number", "episode_number", "title", "progress"]


class EpisodeDetailSerializer(EpisodeSerializer):
    series = serializers.SerializerMethodField()
    previous_episode_id = serializers.SerializerMethodField()
    next_episode_id = serializers.SerializerMethodField()

    class Meta(EpisodeSerializer.Meta):
        fields = EpisodeSerializer.Meta.fields + ["series", "previous_episode_id", "next_episode_id"]

    def get_series(self, obj):
        series = obj.series
        return {"id": series.pk, "title": series.title, "poster": series.poster, "backdrop": series.backdrop}

    def get_previous_episode_id(self, obj):
        return getattr(obj, "previous_id", None)

    def get_next_episode_id(self, obj):
        return getattr(obj, "next_id", None)


class _MediaBase(serializers.ModelSerializer):
    media_type = serializers.SerializerMethodField()
    year = serializers.SerializerMethodField()
    genres = serializers.SerializerMethodField()
    progress = serializers.SerializerMethodField()
    next_episode = serializers.SerializerMethodField()

    def get_genres(self, obj):
        return [genre.name for genre in obj.genres.all()]

    def get_progress(self, obj):
        return None

    def get_next_episode(self, obj):
        return None


class MovieItemSerializer(_MediaBase):
    runtime = serializers.IntegerField(read_only=True)

    class Meta:
        model = Movie
        fields = [
            "id", "media_type", "tmdb_id", "title", "year", "poster", "backdrop",
            "runtime", "genres", "vote_average", "progress", "next_episode",
        ]  # fmt: skip

    def get_media_type(self, obj):
        return "movie"

    def get_year(self, obj):
        return obj.release_date.year if obj.release_date else None

    def get_progress(self, obj):
        progress = _first(getattr(obj, "profile_progress", None) or [])
        return progress_payload(progress, effective_duration(obj.duration, obj.runtime))


class MovieDetailSerializer(FileInfoMixin, MovieItemSerializer):
    overview = serializers.CharField(source="synopsis", read_only=True, default="")
    stream_url = serializers.SerializerMethodField()

    class Meta(MovieItemSerializer.Meta):
        fields = MovieItemSerializer.Meta.fields + [
            "overview", "release_date", "original_language", "stream_url", "subtitles", "playback",
        ]  # fmt: skip

    def get_stream_url(self, obj):
        return stream_url("movie", obj.pk) if obj.file_path else None


class SeriesItemSerializer(_MediaBase):
    runtime = serializers.SerializerMethodField()

    class Meta:
        model = Series
        fields = [
            "id", "media_type", "tmdb_id", "title", "year", "poster", "backdrop",
            "runtime", "genres", "vote_average", "progress", "next_episode",
        ]  # fmt: skip

    def get_runtime(self, obj):
        return None

    def get_media_type(self, obj):
        return "series"

    def get_year(self, obj):
        return obj.first_air_date.year if obj.first_air_date else None

    def get_next_episode(self, obj):
        episode = getattr(obj, "next_episode_obj", None)
        return NextEpisodeSerializer(episode).data if episode is not None else None


class SeriesDetailSerializer(SeriesItemSerializer):
    overview = serializers.CharField(source="synopsis", read_only=True, default="")
    seasons = serializers.SerializerMethodField()

    class Meta(SeriesItemSerializer.Meta):
        fields = SeriesItemSerializer.Meta.fields + [
            "overview", "first_air_date", "number_of_seasons", "number_of_episodes", "seasons",
        ]  # fmt: skip

    def get_seasons(self, obj):
        seasons = {}
        for episode in obj.episodes.all():  # prefetched, ordered by season/episode
            seasons.setdefault(episode.season_number, []).append(EpisodeSerializer(episode).data)
        return [{"season_number": number, "episodes": episodes} for number, episodes in sorted(seasons.items())]


def serialize_media(obj):
    """MediaItem for a Movie or a Series (used by the home page)."""
    serializer = MovieItemSerializer if isinstance(obj, Movie) else SeriesItemSerializer
    return serializer(obj).data
