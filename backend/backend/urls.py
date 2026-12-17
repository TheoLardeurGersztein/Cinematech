from django.contrib import admin
from django.urls import include, path
from rest_framework import routers
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from accounts.views import MeView
from media_management import tmdb_views
from media_management.streaming import StreamView
from media_management.views import GenreList, HomeView, LibraryEpisodes, LibraryMovies, LibrarySeries
from profiles.views import EpisodeProgressView, MovieProgressView, ProfileViewSet

router = routers.SimpleRouter()
router.register(r"profiles", ProfileViewSet, basename="profile")
router.register(r"library/movies", LibraryMovies, basename="library-movie")
router.register(r"library/episodes", LibraryEpisodes, basename="library-episode")
router.register(r"library/series", LibrarySeries, basename="library-series")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/account/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/account/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/account/me/", MeView.as_view(), name="account-me"),
    path("api/home/", HomeView.as_view(), name="home"),
    path("api/library/genres/", GenreList.as_view(), name="library-genres"),
    path("api/progress/movie/<int:pk>/", MovieProgressView.as_view(), name="progress-movie"),
    path("api/progress/episode/<int:pk>/", EpisodeProgressView.as_view(), name="progress-episode"),
    path("api/tmdb/search/", tmdb_views.TmdbSearch.as_view(), name="tmdb-search"),
    path("api/tmdb/discover/rows/", tmdb_views.TmdbDiscoverRows.as_view(), name="tmdb-discover-rows"),
    path("api/tmdb/movie/<int:tmdb_id>/", tmdb_views.TmdbMovieDetail.as_view(), name="tmdb-movie"),
    path("api/tmdb/tv/<int:tmdb_id>/", tmdb_views.TmdbTvDetail.as_view(), name="tmdb-tv"),
    path("api/stream/<str:kind>/<int:pk>/", StreamView.as_view(), name="stream"),
]
urlpatterns += [path("api/", include(router.urls))]
