export const SEEK_STEP = 10;
export const VOLUME_STEP = 0.1;

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));

/**
 * Pure mapping of a keyboard event to a player action (or null when the key is not ours).
 * Actions: togglePlay, fullscreen, mute, seek (delta seconds), volume (delta 0..1).
 * Ignores modified keys (Ctrl/Alt/Meta) and typing in form fields; Space/Enter on a focused
 * button or link are left to that control.
 */
export function shortcutAction(event) {
  if (event.ctrlKey || event.altKey || event.metaKey) return null;
  const target = event.target;
  const tag = target?.tagName;
  if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || target?.isContentEditable) {
    return null;
  }
  const onControl = tag === "BUTTON" || tag === "A";
  // video.js sliders (seek, volume) already handle the arrow keys themselves.
  if (target?.getAttribute?.("role") === "slider" && event.key.startsWith("Arrow")) return null;
  switch (event.key) {
    case " ":
    case "Spacebar":
      return onControl ? null : { type: "togglePlay" };
    case "k":
    case "K":
      return { type: "togglePlay" };
    case "f":
    case "F":
      return { type: "fullscreen" };
    case "m":
    case "M":
      return { type: "mute" };
    case "ArrowLeft":
      return { type: "seek", delta: -SEEK_STEP };
    case "ArrowRight":
      return { type: "seek", delta: SEEK_STEP };
    case "ArrowUp":
      return { type: "volume", delta: VOLUME_STEP };
    case "ArrowDown":
      return { type: "volume", delta: -VOLUME_STEP };
    default:
      return null;
  }
}

/** Applies an action to a video.js-like player. */
export function applyShortcut(player, action) {
  if (!player || !action) return;
  switch (action.type) {
    case "togglePlay":
      if (player.paused()) player.play();
      else player.pause();
      break;
    case "fullscreen":
      if (player.isFullscreen()) player.exitFullscreen();
      else player.requestFullscreen();
      break;
    case "mute":
      player.muted(!player.muted());
      break;
    case "seek": {
      const duration = player.duration() || Infinity;
      player.currentTime(clamp((player.currentTime() || 0) + action.delta, 0, duration));
      break;
    }
    case "volume": {
      const next = clamp(Math.round((player.volume() + action.delta) * 100) / 100, 0, 1);
      player.volume(next);
      if (next > 0 && player.muted()) player.muted(false);
      break;
    }
    default:
  }
}
