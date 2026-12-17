from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from media_management.models import Episode, Movie

from .context import ProfileMixin
from .models import Profile, ProfileEpisode, ProfileMovie
from .serializers import ProfileSerializer, ProgressInputSerializer
from .services import progress_payload, save_progress


class ProfileViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    mixins.UpdateModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Profiles of the authenticated user only (anybody else's profile is a 404)."""

    serializer_class = ProfileSerializer
    pagination_class = None
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        return Profile.objects.filter(user=self.request.user).order_by("id")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class _ProgressView(ProfileMixin, APIView):
    target_model = Movie
    progress_model = ProfileMovie
    target_field = "movie"

    def put(self, request, pk):
        profile = self.get_profile()
        target = get_object_or_404(self.target_model, pk=pk)
        data = ProgressInputSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        position = data.validated_data.get("position")
        progress, duration = save_progress(
            profile,
            target,
            None if position is None else int(round(position)),
            data.validated_data.get("completed"),
        )
        return Response(progress_payload(progress, duration))

    def delete(self, request, pk):
        profile = self.get_profile()
        target = get_object_or_404(self.target_model, pk=pk)
        self.progress_model.objects.filter(profile=profile, **{self.target_field: target}).delete()
        return Response(status=204)


class MovieProgressView(_ProgressView):
    pass


class EpisodeProgressView(_ProgressView):
    target_model = Episode
    progress_model = ProfileEpisode
    target_field = "episode"
