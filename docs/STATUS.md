# Project status

> Read at the start of every session; updated at the end. Under ~8 KB: current state and next steps only.
> **History:** `status-archive/` (none yet). **Deferred work:** [`backlog.md`](backlog.md). **Plan:** [`PLAN_AMELIORATION.md`](PLAN_AMELIORATION.md) §5.

- **Last updated:** 2026-12-15 — session 1 (bootstrap of the `my-agent` rules; NAS guard; production media path)
- **Milestone:** phases 0–4 of the improvement plan delivered on `main-AI`; next: phase 5 (legal downloads via NordVPN) or phase 6 (UX)
- **Rulebook:** CLAUDE.md v1.0, decisions up to D-09
- **Git:** `main-AI` pushed; PR `main-AI` → `master` open. Active branches: `main-AI`
- **Latest testable build:** `main-AI` — preview `backend` + `frontend` (`.claude/launch.json`), demo accounts in `README.md`

## Where we are
- Phase 0–1: secure API (auth by default, per-user profiles), TMDB client with cache, models v2, `scan_library` (guessit + ffprobe), ruff + pytest.
- Phase 2–3: frontend migrated to Vite, API client + contexts, React Query; "cinema dark" redesign, unified player (resume, next episode, subtitles).
- Phase 4: signed stream URLs + `X-Accel-Redirect`, media info, WebVTT subtitles, `deploy/` kit (systemd, nginx, backups), media root `/var/www/media` (D-08).
- Windows dev on real media: `deploy/windows/` (read-only WSL2 mount, `dev-nas.ps1`), ADR 0001; Claude locked out of the disk by a user-level hook.

## Choices made without asking
> Newest first.
- 2026-12-15 — `nas-mount.ps1` decodes WSL output as UTF-8 through .NET (the console code page garbled it) and waits up to 10 s for the mount to show in the distribution. Untested on the disk (Claude has no access): the owner runs it.
- 2026-12-15 — Languages: code/commits in English, owner-facing docs stay in French (D-05) — matches the existing project.
- 2026-12-15 — "PR to main" read as PR to `master` (the repository has no `main`).
- 2026-12-15 — The checkboxes of `PLAN_AMELIORATION.md` §5 are stale (phases 0–4 are done in the commits); left untouched, STATUS is the source of truth.

## Still open
- `nas-mount.ps1` failed for the owner on 2026-12-15: `wsl --mount` succeeds, but the mount is not visible from the Ubuntu distribution afterwards (it was on 2026-12-09). Needs the owner's diagnostic output (`wsl --version`, `wsl -l -v`, `findmnt`, `lsblk -f` inside Ubuntu).
- The production server still has to be checked against the new paths (`.env`, nginx `alias`) at the next deploy.

## Next steps
1. **Owner:** re-run `deploy\windows\dev-nas.ps1 scan_library --dry-run`; if it fails, paste the diagnostic output it prints.
2. **Owner:** review and merge the PR `main-AI` → `master` (merge commit).
3. Phase 5 dossier (downloads via NordVPN) for validation, or phase 6 UX items.

## Blockers
- None.
