/**
 * Route of a media object, decided by its `media_type` (never by guessing from other fields).
 * Library items (have an `id`) open the library page; TMDB items open the TMDB page.
 */
export function mediaPath(media) {
  if (!media) return "/";
  const isSeries = media.media_type === "series" || media.media_type === "tv";
  const isTmdbOnly = media.id == null || "library_id" in media;
  if (isTmdbOnly) return `/tmdb/${isSeries ? "tv" : "movie"}/${media.tmdb_id}`;
  return `/${isSeries ? "series" : "movie"}/${media.id}`;
}

/** Where the "Lecture" button of a library item leads (null if nothing playable is known). */
export function playPath(media) {
  if (!media || media.id == null || "library_id" in media) return null;
  if (media.media_type === "series") {
    const ep = media.next_episode;
    return ep ? `/watch/episode/${ep.id}` : null;
  }
  return `/watch/movie/${media.id}`;
}

/** 0-100 progress of a media item (movie progress, or the next episode of a series). */
export function progressPercent(media) {
  const progress = media?.progress ?? media?.next_episode?.progress ?? null;
  const percent = progress?.completed ? 100 : progress?.percent;
  return percent > 0 ? Math.min(100, percent) : 0;
}

/** True when playback was started and not finished (label "Reprendre" instead of "Lecture"). */
export function isStarted(media) {
  const progress = media?.progress ?? media?.next_episode?.progress ?? null;
  return Boolean(progress?.position) && !progress?.completed;
}

/** "S2E1" badge of a series' next episode, or null. */
export function episodeBadge(media) {
  const ep = media?.next_episode;
  if (!ep || ep.season_number == null || ep.episode_number == null) return null;
  return `S${ep.season_number}E${ep.episode_number}`;
}

/** "1999 · 136 min" style line. */
export function metaLine(parts) {
  return parts.filter(Boolean).join(" · ");
}
