import { useEffect, useRef, useState } from "react";
import { t } from "../i18n";
import styles from "./NextEpisodeCountdown.module.css";

export const COUNTDOWN_SECONDS = 10;

/** End-of-episode overlay: counts down, then calls onComplete; "Annuler" (or Esc) calls onCancel. */
export default function NextEpisodeCountdown({
  seconds = COUNTDOWN_SECONDS,
  onComplete,
  onCancel,
}) {
  const [remaining, setRemaining] = useState(seconds);
  const handlers = useRef({ onComplete, onCancel });
  useEffect(() => {
    handlers.current = { onComplete, onCancel };
  });

  useEffect(() => {
    const id = setInterval(() => setRemaining((r) => r - 1), 1000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    if (remaining <= 0) handlers.current.onComplete?.();
  }, [remaining]);

  useEffect(() => {
    const onKey = (e) => {
      if (e.key === "Escape") handlers.current.onCancel?.();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div className={styles.overlay} role="alertdialog" aria-label={t("watch.nextEpisode")}>
      <div className={styles.panel}>
        <p className={styles.text} aria-live="polite">
          {t("watch.countdown", { n: Math.max(0, remaining) })}
        </p>
        <div className={styles.buttons}>
          <button
            type="button"
            className={`${styles.button} ${styles.primary}`}
            onClick={() => onComplete?.()}
          >
            {t("watch.nextEpisode")}
          </button>
          <button
            type="button"
            className={`${styles.button} ${styles.secondary}`}
            onClick={() => onCancel?.()}
          >
            {t("watch.cancel")}
          </button>
        </div>
      </div>
    </div>
  );
}
