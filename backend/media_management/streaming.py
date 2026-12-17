"""Signed stream URLs and the stream endpoint.

URL: /api/stream/{movie|episode|subtitle}/{id}/?exp=<unix>&sig=<hex>
The signature is HMAC-SHA256(SECRET_KEY, "kind:id:exp"). No JWT is needed (a <video> tag cannot send
headers). In dev the file is served here with Range support; with STREAM_USE_X_ACCEL=true Django only
answers an `X-Accel-Redirect: /_protected/{movies|series}/<path>` header for nginx.
"""

import hashlib
import hmac
import logging
import mimetypes
import re
import time
from pathlib import Path
from typing import Optional, Tuple
from urllib.parse import quote

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponse
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from . import subtitles
from .models import Episode, Movie, Subtitle

logger = logging.getLogger(__name__)

KINDS = ("movie", "episode", "subtitle")
RANGE_RE = re.compile(r"^bytes=(\d*)-(\d*)$")
CHUNK = 1024 * 1024


def _signature(kind: str, object_id: int, exp: int) -> str:
    message = f"{kind}:{object_id}:{exp}".encode()
    return hmac.new(settings.SECRET_KEY.encode("utf-8"), message, hashlib.sha256).hexdigest()


def stream_url(kind: str, object_id: int) -> str:
    exp = int(time.time()) + int(settings.STREAM_URL_TTL)
    return f"/api/stream/{kind}/{object_id}/?exp={exp}&sig={_signature(kind, object_id, exp)}"


def verify_signature(kind: str, object_id: int, exp: str, sig: str) -> bool:
    if not exp or not sig or not exp.isdigit():
        return False
    if not hmac.compare_digest(_signature(kind, object_id, int(exp)), sig):
        return False
    return int(exp) >= int(time.time())


def base_dir(kind: str) -> Path:
    return Path(settings.MEDIA_MOVIES_DIR if kind == "movie" else settings.MEDIA_SERIES_DIR)


def resolve_file(kind: str, file_path: str) -> Optional[Tuple[Path, str]]:
    """Absolute path and posix path relative to the media dir, or None if unusable/outside the dir."""
    root = base_dir(kind).resolve()
    candidate = Path(file_path)
    if not candidate.is_absolute():
        candidate = root / candidate
    candidate = candidate.resolve()
    try:
        relative = candidate.relative_to(root)
    except ValueError:
        logger.warning("Refusing to serve %s: outside of %s", candidate, root)
        return None
    return candidate, relative.as_posix()


def _range_response(path: Path, header: str, content_type: str) -> HttpResponse:
    size = path.stat().st_size
    match = RANGE_RE.match(header.strip())
    if not match or (not match.group(1) and not match.group(2)):
        return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})
    if match.group(1):
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else size - 1
    else:  # suffix range: last N bytes
        start = max(size - int(match.group(2)), 0)
        end = size - 1
    end = min(end, size - 1)
    if start > end or start >= size:
        return HttpResponse(status=416, headers={"Content-Range": f"bytes */{size}"})
    length = end - start + 1

    def chunks():
        with open(path, "rb") as handle:
            handle.seek(start)
            remaining = length
            while remaining > 0:
                data = handle.read(min(CHUNK, remaining))
                if not data:
                    break
                remaining -= len(data)
                yield data

    response = FileResponse(chunks(), status=206, content_type=content_type)
    response["Content-Length"] = str(length)
    response["Content-Range"] = f"bytes {start}-{end}/{size}"
    response["Accept-Ranges"] = "bytes"
    return response


class StreamView(APIView):
    authentication_classes: list = []
    permission_classes = [AllowAny]

    def get(self, request, kind, pk):
        if kind not in KINDS:
            raise Http404
        if not verify_signature(kind, pk, request.query_params.get("exp", ""), request.query_params.get("sig", "")):
            return HttpResponse(
                '{"detail": "Invalid or expired signature."}', status=403, content_type="application/json"
            )
        if kind == "subtitle":
            return self._subtitle(pk)
        model = Movie if kind == "movie" else Episode
        file_path = model.objects.filter(pk=pk).values_list("file_path", flat=True).first()
        if not file_path:
            raise Http404
        resolved = resolve_file(kind, file_path)
        if resolved is None:
            raise Http404
        path, relative = resolved
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"

        if settings.STREAM_USE_X_ACCEL:
            folder = "movies" if kind == "movie" else "series"
            response = HttpResponse(content_type=content_type)
            response["X-Accel-Redirect"] = f"/_protected/{folder}/{quote(relative)}"
            return response

        if not path.is_file():
            raise Http404
        range_header = request.headers.get("Range")
        if range_header:
            return _range_response(path, range_header, content_type)
        response = FileResponse(open(path, "rb"), content_type=content_type)
        response["Accept-Ranges"] = "bytes"
        return response

    @staticmethod
    def _subtitle(pk):
        file_path = Subtitle.objects.filter(pk=pk).values_list("file_path", flat=True).first()
        path = subtitles.resolve_cached(file_path) if file_path else None
        if path is None or not path.is_file():
            raise Http404
        response = FileResponse(open(path, "rb"), content_type="text/vtt; charset=utf-8")
        response["Cache-Control"] = "private, max-age=3600"
        return response
