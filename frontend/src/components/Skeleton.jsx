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

export default Skeleton;
