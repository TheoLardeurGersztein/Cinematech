# Project status

> Read at the start of every session; updated at the end. Under ~8 KB: current state and next steps only.
> **History:** `status-archive/` (none yet). **Deferred work:** [`backlog.md`](backlog.md). **Plan:** [`PLAN_AMELIORATION.md`](PLAN_AMELIORATION.md) §5.

- **Last updated:** 2026-12-15 — session 1 (bootstrap of the `my-agent` rules; NAS guard)
- **Milestone:** phases 0–4 of the improvement plan delivered on `main-AI`; next: phase 5 (legal downloads via NordVPN) or phase 6 (UX)
- **Rulebook:** CLAUDE.md v1.0, decisions up to D-06
- **Git:** `main-AI` is 7 commits ahead of `master` (with this session's commit), **not pushed yet**; no PR open. Active branches: `main-AI`
- **Latest testable build:** `main-AI` — preview `backend` + `frontend` (`.claude/launch.json`), demo accounts in `README.md`

## Where we are
- Phase 0–1: secure API (auth by default, per-user profiles), TMDB client with cache, models v2, `scan_library` (guessit + ffprobe), ruff + pytest.
- Phase 2–3: frontend migrated to Vite, API client + contexts, React Query; "cinema dark" redesign, unified player (resume, next episode, subtitles).
- Phase 4: signed stream URLs + `X-Accel-Redirect`, media info, WebVTT subtitles, `deploy/` kit (systemd, nginx, backups).
- Windows dev on real media: `deploy/windows/` (read-only WSL2 mount, `dev-nas.ps1`), ADR 0001; Claude locked out of the disk by a user-level hook.

## Choices made without asking
> Newest first.
- 2026-12-15 — Languages: code/commits in English, owner-facing docs stay in French (D-05) — matches the existing project.
- 2026-12-15 — "PR to main" read as PR to `master` (the repository has no `main`).
- 2026-12-15 — The checkboxes of `PLAN_AMELIORATION.md` §5 are stale (phases 0–4 are done in the commits); left untouched, STATUS is the source of truth.

## Still open
- O-01 owner profile for teaching mode; O-02 production media path (`/var/www/media` vs `/srv/media`); O-03 repository public or private.
- `TMDB_READ_TOKEN` is empty in `backend/.env`: the owner adds it (needed for `scan_library`).

## Next steps
1. **Owner:** answer O-01…O-03; add the TMDB token; try `deploy\windows\dev-nas.ps1 scan_library --dry-run`.
2. Push `main-AI` and open the PR `main-AI` → `master` (after O-03).
3. Fix the production media path in `deploy/` once O-02 is answered.
4. Phase 5 dossier (downloads via NordVPN) for validation, or phase 6 UX items.

## Blockers
- None blocking every step; the push waits on O-03.
