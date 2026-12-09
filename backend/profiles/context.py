"""Resolution of the current profile (X-Profile-ID header) - the one place that does it."""

from rest_framework.exceptions import ParseError, PermissionDenied

from .models import Profile

PROFILE_HEADER = "X-Profile-ID"
_UNSET = object()


def resolve_profile(request, required=True):
    """Return the Profile designated by X-Profile-ID, owned by request.user.

    Missing header -> 400 (or None when not required); malformed -> 400; not owned -> 403.
    """
    cached = getattr(request, "_cinematech_profile", _UNSET)
    if cached is not _UNSET:
        if cached is None and required:
            raise ParseError(f"{PROFILE_HEADER} header is required.")
        return cached
    raw = request.headers.get(PROFILE_HEADER)
    if raw is None or raw.strip() == "":
        profile = None
    else:
        try:
            profile_id = int(raw)
        except ValueError:
            raise ParseError(f"{PROFILE_HEADER} must be an integer.") from None
        profile = Profile.objects.filter(pk=profile_id, user=request.user).first()
        if profile is None:
            raise PermissionDenied("This profile does not belong to you.")
    request._cinematech_profile = profile
    if profile is None and required:
        raise ParseError(f"{PROFILE_HEADER} header is required.")
    return profile


class ProfileMixin:
    """For DRF views: `self.get_profile()` / `self.get_profile(required=False)`."""

    def get_profile(self, required=True):
        return resolve_profile(self.request, required=required)
