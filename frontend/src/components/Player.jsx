import { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import videojs from "video.js";
import "video.js/dist/video-js.css";
import { attachProgressTracking, resumePosition } from "../hooks/progressTracking";
import {
  getSubtitlePreference,
  getVolumePreference,
  pickSubtitle,
  setSubtitlePreference,
  setVolumePreference,
  SUBTITLES_OFF,
} from "../lib/playerPrefs";
import { applyShortcut, shortcutAction } from "../lib/playerShortcuts";
import { t } from "../i18n";
import EmptyState from "./EmptyState";
import styles from "./Player.module.css";

/**
 * Props: src (stream_url from the API, never built here), poster, progress (Progress|null),
 * subtitles ([{id, lang, label, url}], off by default), profileId (per-profile subtitle choice),
 * onSave(body) -> Promise, onEnded(), overlay (node shown inside the player, also in fullscreen).
 */
export default function Player({
  src,
  poster,
  progress,
  subtitles,
  profileId,
  onSave,
  onEnded,
  overlay,
}) {
  const containerRef = useRef(null);
  const [host, setHost] = useState(null);
  // Latest callbacks/props without re-creating the player.
  const latest = useRef({ progress, onSave, onEnded, subtitles, profileId });
  useEffect(() => {
    latest.current = { progress, onSave, onEnded, subtitles, profileId };
  });

  useEffect(() => {
    if (!src || !containerRef.current) return undefined;
    const el = document.createElement("video-js");
    el.classList.add("vjs-big-play-centered");
    containerRef.current.appendChild(el);

    const player = videojs(el, {
      controls: true,
      autoplay: false,
      preload: "auto",
      fill: true,
      poster: poster || undefined,
      techOrder: ["html5"],
      sources: [{ src, type: "video/mp4" }],
    });

    // Volume is remembered across videos.
    const volume = getVolumePreference();
    if (volume) {
      player.volume(volume.volume);
      player.muted(volume.muted);
    }
    const onVolume = () => setVolumePreference(player.volume(), player.muted());
    player.on("volumechange", onVolume);

    // Subtitles: tracks off by default; re-enable the last language chosen for this profile.
    const { subtitles: tracks, profileId: profile } = latest.current;
    const wanted = pickSubtitle(tracks, getSubtitlePreference(profile));
    let ready = false;
    let textTracks = null;
    const onTrackChange = () => {
      if (!ready || !textTracks) return;
      let shown = null;
      for (let i = 0; i < textTracks.length; i += 1) {
        if (textTracks[i].kind === "subtitles" && textTracks[i].mode === "showing") {
          shown = textTracks[i].language;
        }
      }
      setSubtitlePreference(latest.current.profileId, shown ?? SUBTITLES_OFF);
    };
    let readyTimer = null;
    player.ready(() => {
      for (const sub of tracks ?? []) {
        player.addRemoteTextTrack(
          {
            kind: "subtitles",
            src: sub.url,
            srclang: sub.lang,
            label: sub.label || sub.lang,
            default: false,
          },
          false,
        );
      }
      textTracks = player.textTracks();
      for (let i = 0; i < textTracks.length; i += 1) {
        textTracks[i].mode =
          wanted && textTracks[i].language === wanted.lang ? "showing" : "disabled";
      }
      textTracks.addEventListener("change", onTrackChange);
      // Ignore the change events caused by the setup above.
      readyTimer = setTimeout(() => {
        ready = true;
      }, 0);
    });

    player.one("loadedmetadata", () => {
      const at = resumePosition(latest.current.progress, player.duration());
      if (at > 0) player.currentTime(at);
    });
    const detach = attachProgressTracking(player, (body) => latest.current.onSave?.(body));
    const handleEnded = () => latest.current.onEnded?.();
    player.on("ended", handleEnded);

    const onKey = (event) => {
      const action = shortcutAction(event);
      if (!action) return;
      event.preventDefault();
      applyShortcut(player, action);
    };
    document.addEventListener("keydown", onKey);

    // Overlays (countdown) live inside the player element so they survive fullscreen.
    setHost(player.el());

    return () => {
      clearTimeout(readyTimer);
      document.removeEventListener("keydown", onKey);
      textTracks?.removeEventListener("change", onTrackChange);
      detach();
      setHost(null);
      if (!player.isDisposed()) player.dispose();
    };
  }, [src, poster]);

  if (!src) {
    return <EmptyState role="alert" title={t("watch.unavailable")} />;
  }
  return (
    <div className={styles.wrapper}>
      <div data-vjs-player ref={containerRef} className={styles.player} />
      {host && overlay ? createPortal(overlay, host) : null}
    </div>
  );
}
