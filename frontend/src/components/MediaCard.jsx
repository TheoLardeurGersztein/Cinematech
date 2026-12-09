import { Link } from "react-router-dom";
import { t } from "../i18n";
import styles from "./MediaCard.module.css";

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

function progressPercent(media) {
  const progress = media.progress ?? media.next_episode?.progress ?? null;
  const percent = progress?.completed ? 100 : progress?.percent;
  return percent > 0 ? Math.min(100, percent) : 0;
}

export default function MediaCard({ media }) {
  const percent = progressPercent(media);
  return (
    <Link to={mediaPath(media)} className={styles.card} title={media.title}>
      {media.poster ? (
        <img className={styles.poster} src={media.poster} alt={media.title} loading="lazy" />
      ) : (
        <div className={styles.placeholder}>
          <span>{media.title}</span>
          <small>{t("common.noPoster")}</small>
        </div>
      )}
      {percent > 0 && (
        <div
          className={styles.progress}
          role="progressbar"
          aria-valuenow={percent}
          aria-valuemin={0}
          aria-valuemax={100}
        >
          <div className={styles.progressFill} style={{ width: `${percent}%` }} />
        </div>
      )}
    </Link>
  );
}
