import { Link } from "react-router";
import { episodeBadge, mediaPath, metaLine, playPath, progressPercent } from "../lib/media";
import { t } from "../i18n";
import { PlayIcon } from "./Icons";
import ProgressBar from "./ProgressBar";
import styles from "./MediaCard.module.css";

// Re-exported for existing imports.
export { mediaPath };

export default function MediaCard({ media }) {
  const percent = progressPercent(media);
  const badge = episodeBadge(media);
  const play = playPath(media);
  const info = metaLine([
    media.year,
    media.runtime && t("common.minutes", { n: media.runtime }),
    media.media_type === "series" || media.media_type === "tv" ? t("common.series") : null,
  ]);

  return (
    <div className={styles.card}>
      <Link
        to={mediaPath(media)}
        className={styles.cover}
        data-card-cover=""
        aria-label={media.title}
      >
        {media.poster ? (
          <img className={styles.poster} src={media.poster} alt="" loading="lazy" />
        ) : (
          <div className={styles.placeholder}>
            <span className={styles.placeholderTitle}>{media.title}</span>
            <small>{t("common.noPoster")}</small>
          </div>
        )}
        {badge && <span className={styles.badge}>{badge}</span>}
        <div className={styles.overlay} aria-hidden="true">
          <strong className={styles.title}>{media.title}</strong>
          {info && <span className={styles.info}>{info}</span>}
        </div>
        <ProgressBar percent={percent} overlay />
      </Link>
      {play && (
        <Link to={play} className={styles.play} aria-label={`${t("home.play")} : ${media.title}`}>
          <PlayIcon />
        </Link>
      )}
    </div>
  );
}
