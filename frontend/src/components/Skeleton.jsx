import { t } from "../i18n";
import styles from "./Skeleton.module.css";

export function Skeleton({ width, height, className = "" }) {
  return (
    <div
      className={`${styles.skeleton} ${className}`}
      style={{ width, height }}
      aria-hidden="true"
    />
  );
}

export function SkeletonRow({ count = 8 }) {
  return (
    <div className={styles.row} role="status" aria-label={t("common.loading")}>
      {Array.from({ length: count }, (_, i) => (
        <Skeleton key={i} className={styles.card} />
      ))}
    </div>
  );
}

/** Full-bleed placeholder for pages that start with a hero (home, details), with rows below. */
export function SkeletonHero({ rows = 1 }) {
  return (
    <div role="status" aria-label={t("common.loading")}>
      <Skeleton className={styles.hero} />
      {Array.from({ length: rows }, (_, i) => (
        <div key={i} className={styles.row}>
          {Array.from({ length: 8 }, (_, j) => (
            <Skeleton key={j} className={styles.card} />
          ))}
        </div>
      ))}
    </div>
  );
}

export default Skeleton;
