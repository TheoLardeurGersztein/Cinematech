from django.contrib import admin

from .models import Profile, ProfileEpisode, ProfileMovie, ProfileSeries


class ProfileInline(admin.TabularInline):
    model = Profile
    extra = 0


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("name", "avatar", "user")
    list_filter = ("user",)
    search_fields = ("name", "user__username")


@admin.register(ProfileMovie)
class ProfileMovieAdmin(admin.ModelAdmin):
    list_display = ("profile", "movie", "position", "completed", "updated_at")
    list_filter = ("completed", "profile")
    search_fields = ("movie__title", "profile__name")
    raw_id_fields = ("movie",)


@admin.register(ProfileEpisode)
class ProfileEpisodeAdmin(admin.ModelAdmin):
    list_display = ("profile", "episode", "position", "completed", "updated_at")
    list_filter = ("completed", "profile")
    search_fields = ("episode__series__title", "profile__name")
    raw_id_fields = ("episode",)


@admin.register(ProfileSeries)
class ProfileSeriesAdmin(admin.ModelAdmin):
    list_display = ("profile", "series", "liked")
    search_fields = ("series__title", "profile__name")
