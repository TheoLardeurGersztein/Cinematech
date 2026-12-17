# 0001 — Read the NAS media from Windows through WSL2, read-only, owner only

- **Status:** accepted
- **Date:** 2026-12-15 — **Decision:** D-06

## Context

The owner's machine dual-boots Windows (development) and Ubuntu (production server). The 4 TB media disk is ext4 on the whole device, unreadable by Windows. The owner wants to test the app on the real library from Windows, without any risk for the server's data, and does not want Claude to reach that disk at all.

## Decision

- Attach the disk to the WSL2 virtual machine with `wsl --mount --type ext4 --options ro,noload` (`noload`: no journal replay, so no write even after an unclean Ubuntu shutdown), then lock the block device with `blockdev --setro`. Scripts: `deploy/windows/nas-mount.ps1`, `nas-unmount.ps1`.
- Windows reads `\\wsl.localhost\Ubuntu\mnt\wsl\cinematech-nas`. The default `backend/.env` stays on demo media; `deploy/windows/dev-nas.ps1` sets the NAS paths and a separate SQLite file (`db.nas.sqlite3`) for its own process only.
- A user-level Claude Code `PreToolUse` hook (`~/.claude/hooks/nas-guard.js`) blocks every Claude tool call that names the disk, its mount, `wsl`, these scripts or the NAS database.

## Alternatives set aside

- ext4 drivers for Windows — Ext2Fsd is abandoned and can corrupt the disk; Paragon is paid.
- Linux Reader-type tools — no drive letter, so Django cannot read the files.
- Samba share from Ubuntu — impossible: Ubuntu is not running while Windows is.
- Permission deny rules only — they match tool arguments by pattern and miss indirect access; the hook checks every tool.

## Consequences

- Throughput through WSL ≈ 150 MB/s: enough for streaming and `ffprobe`.
- The mount disappears with `wsl --shutdown` or a Windows restart; the owner re-runs `nas-mount.ps1` (UAC prompt).
- The guard is a guardrail on Claude's tools, not an OS boundary; it may block harmless commands that contain `wsl` (false positives are accepted).
