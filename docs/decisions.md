# Decision log

> Ascending by ID (sequential IDs are the exception to newest-first).

**Validated**

| ID | Decision | Date |
|---|---|---|
| D-01 | Collaboration mode: **Autonomous** (Claude writes everything; the owner validates dossiers, tests, reviews the final PR). | 2026-12-15 |
| D-02 | Teaching mode: **on**; learning documents in `docs/learning/` (git-ignored). Owner profile: see O-01. | 2026-12-15 |
| D-03 | Git model: **`main-AI` is the integration branch** (Claude commits there, feature branches for large work); one PR `main-AI` → `master`, merged by the owner with a merge commit. | 2026-12-15 |
| D-04 | Owner testing guide: **no** dedicated `docs/TESTING-GUIDE.md`; the session-end message gives the test commands. | 2026-12-15 |
| D-05 | Languages: code, comments and commits in English; owner-facing docs (README, deploy guides, `docs/` plans) stay in French. *(Choice made without asking; confirm or change.)* | 2026-12-15 |
| D-06 | The NAS media disk is read-only from Windows (WSL2, `ro,noload` + `blockdev --setro`) and **off limits to Claude**, enforced by the user-level hook `~/.claude/hooks/nas-guard.js`. Default `backend/.env` stays on demo media; the owner runs `deploy/windows/dev-nas.ps1`. See ADR 0001. | 2026-12-15 |
| D-07 | Owner profile (answers O-01): junior backend engineer with very solid fundamentals everywhere. Teaching notes go into detail only where it matters, and explain what is interesting (why, trade-offs, how it works inside) rather than describing a tool. | 2026-12-15 |
| D-08 | Production media root is `/var/www/media` (`movies/`, `series/`), answers O-02; `deploy/` and `env.production.example` follow it. | 2026-12-15 |
| D-09 | The GitHub repository is public (answers O-03); the TMDB token is already handled by the owner. Never commit anything sensitive; `main-AI` may be pushed. | 2026-12-15 |

**Open — each with a working default**

| ID | Question | Working default | Decided in |
|---|---|---|---|
| O-01 | *(Answered by D-07.)* Owner profile for teaching mode | — | 2026-12-15 |
| O-02 | *(Answered by D-08.)* Production media path | — | 2026-12-15 |
| O-03 | *(Answered by D-09.)* Repository visibility | — | 2026-12-15 |
