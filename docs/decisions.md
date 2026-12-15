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

**Open — each with a working default**

| ID | Question | Working default | Decided in |
|---|---|---|---|
| O-01 | Owner profile for teaching mode: strong in what, new to what? | Explain every new tool and concept plainly, assuming general programming knowledge. | next session |
| O-02 | Production media path: `/var/www/media` (seen on the disk) or `/srv/media` (deploy docs)? | Keep the docs as they are until the owner confirms what the server uses. | before the next deploy |
| O-03 | Is the GitHub repository public or private? (TMDB token history, `PLAN_AMELIORATION.md` §6 q5) | Treat it as public: never commit anything sensitive. | before the first push of `main-AI` |
