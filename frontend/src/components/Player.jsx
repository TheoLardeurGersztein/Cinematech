import { useEffect, useRef } from "react";
import videojs from "video.js";
import "video.js/dist/video-js.css";
import { attachProgressTracking, resumePosition } from "../hooks/progressTracking";
import { t } from "../i18n";
import EmptyState from "./EmptyState";
import styles from "./Player.module.css";

/**
 * Props: src (stream_url from the API, never built here), poster, progress (Progress|null),
 * onSave(body) -> Promise, onEnded().
 */
export default function Player({ src, poster, progress, onSave, onEnded }) {
  const containerRef = useRef(null);
  // Latest callbacks/progress without re-creating the player.
  const latest = useRef({ progress, onSave, onEnded });
  useEffect(() => {
    latest.current = { progress, onSave, onEnded };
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
      fluid: true,
      poster: poster || undefined,
      techOrder: ["html5"],
      sources: [{ src, type: "video/mp4" }],
    });

    player.one("loadedmetadata", () => {
      const at = resumePosition(latest.current.progress, player.duration());
      if (at > 0) player.currentTime(at);
    });
    const detach = attachProgressTracking(player, (body) => latest.current.onSave?.(body));
    const handleEnded = () => latest.current.onEnded?.();
    player.on("ended", handleEnded);

    return () => {
      detach();
      if (!player.isDisposed()) player.dispose();
    };
  }, [src, poster]);

  if (!src) {
    return <EmptyState role="alert" title={t("watch.unavailable")} />;
  }
  return (
    <div className={styles.wrapper}>
      <div data-vjs-player ref={containerRef} />
    </div>
  );
}
