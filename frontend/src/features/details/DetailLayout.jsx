import { t } from "../../i18n";
import styles from "./DetailLayout.module.css";

export default function DetailLayout({ media, meta, actions, children }) {
  return (
    <article className={styles.page}>
      <div
        className={styles.hero}
        style={media.backdrop ? { backgroundImage: `url(${media.backdrop})` } : undefined}
      >
        <div className={styles.heroInner}>
          {media.poster ? (
            <img className={styles.poster} src={media.poster} alt={media.title} />
          ) : (
            <div className={`${styles.poster} ${styles.noPoster}`}>{t("common.noPoster")}</div>
          )}
          <div className={styles.info}>
            <h1 className={styles.title}>{media.title}</h1>
            <p className={styles.meta}>{meta.filter(Boolean).join(" · ")}</p>
            <div>{actions}</div>
            <h2 className={styles.heading}>{t("details.overview")}</h2>
            <p className={styles.overview}>{media.overview || t("details.noOverview")}</p>
          </div>
        </div>
      </div>
      {children}
    </article>
  );
}
