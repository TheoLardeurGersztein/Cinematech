from django.contrib import admin

from .models import Episode, Movie, MovieGenre, Series, SeriesGenre, Subtitle


class EpisodeInline(admin.TabularInline):
    model = Episode
    extra = 0
    fields = ("season_number", "episode_number", "title", "runtime", "duration", "file_path")
    ordering = ("season_number", "episode_number")
    show_change_link = True


class SubtitleInline(admin.TabularInline):
    model = Subtitle
    extra = 0
    fields = ("lang", "label", "source", "source_ref", "file_path")


class MovieSubtitleInline(SubtitleInline):
    fk_name = "movie"


class EpisodeSubtitleInline(SubtitleInline):
    fk_name = "episode"


@admin.register(Series)
class SeriesAdmin(admin.ModelAdmin):
    list_display = ("title", "first_air_date", "number_of_seasons", "tmdb_id", "added_at")
    search_fields = ("title",)
    list_filter = ("genres",)
    inlines = [EpisodeInline]


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ("title", "release_date", "runtime", "duration", "tmdb_id", "has_file", "added_at")
    search_fields = ("title",)
    list_filter = ("genres",)
    readonly_fields = ("container", "video_codec", "audio_codec")
    inlines = [MovieSubtitleInline]

    @admin.display(boolean=True, description="File")
    def has_file(self, obj):
        return bool(obj.file_path)


@admin.register(Episode)
class EpisodeAdmin(admin.ModelAdmin):
    list_display = ("series", "season_number", "episode_number", "title", "duration")
    search_fields = ("series__title", "title")
    list_filter = ("series",)
    readonly_fields = ("container", "video_codec", "audio_codec")
    inlines = [EpisodeSubtitleInline]


admin.site.register(MovieGenre)
admin.site.register(SeriesGenre)
