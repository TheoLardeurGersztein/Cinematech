import django_filters
from django.db.models import F, Q
from django.db.models.functions import Lower
from rest_framework.exceptions import ValidationError

from profiles.context import resolve_profile
from profiles.services import movie_status_filter, series_status_filter

from .models import Movie, Series, normalize_text

STATUSES = [("unwatched", "unwatched"), ("in_progress", "in_progress"), ("completed", "completed")]


def _ordering(date_field):
    return {
        "title": [Lower("title").asc(), "id"],
        "-title": [Lower("title").desc(), "id"],
        "year": [F(date_field).asc(nulls_last=True), Lower("title").asc()],
        "-year": [F(date_field).desc(nulls_last=True), Lower("title").asc()],
        "added": [F("added_at").asc(), "id"],
        "-added": [F("added_at").desc(), "-id"],
        "rating": [F("vote_average").asc(nulls_last=True), Lower("title").asc()],
        "-rating": [F("vote_average").desc(nulls_last=True), Lower("title").asc()],
    }


class _LibraryFilter(django_filters.FilterSet):
    date_field = "release_date"
    search = django_filters.CharFilter(method="filter_search")
    genre = django_filters.NumberFilter(field_name="genres__id")
    year = django_filters.NumberFilter(method="filter_year")
    status = django_filters.ChoiceFilter(choices=STATUSES, method="filter_status")
    ordering = django_filters.CharFilter(method="filter_ordering")

    def filter_search(self, queryset, name, value):
        return queryset.filter(Q(search_title__contains=normalize_text(value.strip())))

    def filter_year(self, queryset, name, value):
        return queryset.filter(**{f"{self.date_field}__year": value})

    def filter_ordering(self, queryset, name, value):
        return queryset  # applied in `qs`, so that an invalid value can fall back to the default

    def _profile(self):
        profile = resolve_profile(self.request, required=False)
        if profile is None:
            raise ValidationError({"status": ["The X-Profile-ID header is required to filter by status."]})
        return profile

    @property
    def qs(self):
        queryset = super().qs
        key = self.request.query_params.get("ordering", "title")
        mapping = _ordering(self.date_field)
        if key not in mapping:
            raise ValidationError({"ordering": [f"Unknown ordering. Use one of: {', '.join(mapping)}."]})
        return queryset.order_by(*mapping[key])


class MovieFilter(_LibraryFilter):
    class Meta:
        model = Movie
        fields = []

    def filter_status(self, queryset, name, value):
        return movie_status_filter(queryset, self._profile(), value)


class SeriesFilter(_LibraryFilter):
    date_field = "first_air_date"

    class Meta:
        model = Series
        fields = []

    def filter_status(self, queryset, name, value):
        return series_status_filter(queryset, value)  # queryset is already annotated by the view
