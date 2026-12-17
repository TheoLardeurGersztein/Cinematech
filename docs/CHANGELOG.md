# Changelog

> Newest first. User-visible changes only.

## 2026-12-17 — Library scan fixes
### Fixed
- `scan_library` no longer crashes when guessit finds several candidates in a file name (two years, two titles): the first guess is used.
- `dev-nas.ps1` passes every argument to `manage.py` (the first one was taken as the WSL distribution name).

## 2026-12-15 — Windows dev on real media
### Changed
- Production media root is now `/var/www/media` (`env.production.example`, nginx `alias`, deploy guide).
### Added
- `deploy/windows/dev-nas.ps1`: run the backend or `scan_library` on the real library from Windows, read-only, with its own database.
- `deploy/windows/nas-mount.ps1` / `nas-unmount.ps1`: read-only mount of the media disk in WSL2.

## 2026-12-09 — v2
### Added
- Signed stream URLs, media info, WebVTT subtitles, production deployment kit (systemd, nginx, backups).
- "Cinema dark" interface, unified player (resume, next episode, subtitles).
### Changed
- Frontend rebuilt on Vite and React Query; backend API v2 with authentication by default and a TMDB client with cache.
