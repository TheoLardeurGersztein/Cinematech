import { t } from "../../i18n";
import { metaLine } from "../../lib/media";
import styles from "./DetailLayout.module.css";

/** Backdrop hero (gradient) + poster + meta + genres + synopsis; `children` render below. */
export default function DetailLayout({ media, meta, actions, children }) {
  const genres = media.genres ?? [];
  return (
    <article className={styles.page}>
      <div
        className={styles.hero}
        style={media.backdrop ? { backgroundImage: `url(${media.backdrop})` } : undefined}
      >
        <div className={styles.scrim}>
          <div className={styles.heroInner}>
            {media.poster ? (
              <img className={styles.poster} src={media.poster} alt={media.title} />
            ) : (
              <div className={`${styles.poster} ${styles.noPoster}`}>{t("common.noPoster")}</div>
            )}
            <div className={styles.info}>
              <h1 className={styles.title}>{media.title}</h1>
              <p className={styles.meta}>{metaLine(meta)}</p>
              {genres.length > 0 && (
                <ul className={styles.genres} aria-label={t("details.genres")}>
                  {genres.map((g) => (
                    <li key={g}>{g}</li>
                  ))}
                </ul>
              )}
              {actions && <div className={styles.actions}>{actions}</div>}
              <p className={styles.overview}>{media.overview || t("details.noOverview")}</p>
            </div>
          </div>
        </div>
      </div>
      <div className={styles.body}>{children}</div>
    </article>
  );
}
