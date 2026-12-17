const VOLUME_KEY = "player_volume";
const subtitleKey = (profileId) => `subtitle_pref:${profileId ?? "none"}`;

export const SUBTITLES_OFF = "off";

function read(key) {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
}

function write(key, value) {
  try {
    localStorage.setItem(key, value);
  } catch {
    // storage unavailable (private mode, quota): preferences are best-effort.
  }
}

/** Last subtitle choice of a profile: a language code, "off", or null if never chosen. */
export function getSubtitlePreference(profileId) {
  return read(subtitleKey(profileId));
}

export function setSubtitlePreference(profileId, lang) {
  write(subtitleKey(profileId), lang || SUBTITLES_OFF);
}

/** Which subtitle to switch on at start: only the remembered language, never by default. */
export function pickSubtitle(subtitles, preference) {
  if (!preference || preference === SUBTITLES_OFF) return null;
  return (subtitles ?? []).find((s) => s.lang === preference) ?? null;
}

export function getVolumePreference() {
  try {
    const stored = JSON.parse(read(VOLUME_KEY));
    const volume = Number(stored?.volume);
    if (!Number.isFinite(volume)) return null;
    return { volume: Math.min(1, Math.max(0, volume)), muted: Boolean(stored.muted) };
  } catch {
    return null;
  }
}

export function setVolumePreference(volume, muted) {
  write(VOLUME_KEY, JSON.stringify({ volume, muted: Boolean(muted) }));
}
