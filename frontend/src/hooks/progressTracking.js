export const SAVE_INTERVAL_MS = 10000;

/**
 * Wires a video.js-like player (on/off/currentTime/duration/paused/ended) to a `save(body)` callback.
 * - saves every `intervalMs` WHILE PLAYING only,
 * - saves on `pause` and on `ended` (`ended` sends completed: true),
 * - flushes once on detach if playback was still running (unmount while playing).
 * Returns a detach function.
 */
export function attachProgressTracking(player, save, { intervalMs = SAVE_INTERVAL_MS } = {}) {
  let timer = null;
  let lastSaved = null;
  let finished = false;

  const position = () => Math.floor(player.currentTime() || 0);

  const flush = (extra = {}) => {
    const pos = extra.position ?? position();
    if (pos <= 0 && !extra.completed) return;
    if (!extra.completed && pos === lastSaved) return;
    lastSaved = pos;
    Promise.resolve(save({ position: pos, ...(extra.completed ? { completed: true } : {}) })).catch(
      () => {},
    );
  };

  const stopTimer = () => {
    if (timer != null) clearInterval(timer);
    timer = null;
  };

  const onPlay = () => {
    finished = false;
    if (timer == null) {
      timer = setInterval(() => {
        if (!player.paused() && !player.ended()) flush();
      }, intervalMs);
    }
  };
  const onPause = () => {
    stopTimer();
    if (!player.ended() && !finished) flush();
  };
  const onEnded = () => {
    stopTimer();
    finished = true;
    flush({ position: Math.floor(player.duration() || position()), completed: true });
  };

  player.on("play", onPlay);
  player.on("pause", onPause);
  player.on("ended", onEnded);
  if (!player.paused()) onPlay();

  return function detach() {
    const wasPlaying = timer != null && !finished && !player.paused();
    stopTimer();
    player.off("play", onPlay);
    player.off("pause", onPause);
    player.off("ended", onEnded);
    if (wasPlaying) flush();
  };
}

/** Where to resume: none when never started, finished, or within the last seconds. */
export function resumePosition(progress, duration) {
  if (!progress || progress.completed) return 0;
  const pos = Number(progress.position) || 0;
  if (pos <= 0) return 0;
  if (duration && pos >= duration - 5) return 0;
  return pos;
}
