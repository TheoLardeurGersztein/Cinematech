import { t } from "../i18n";
import styles from "./ProgressBar.module.css";

/** Thin watch-progress bar. `overlay` pins it to the bottom of a positioned parent (cards). */
export default function ProgressBar({ percent, overlay = false }) {
  if (!(percent > 0)) return null;
  return (
    <div
      className={overlay ? `${styles.bar} ${styles.overlay}` : styles.bar}
      role="progressbar"
      aria-label={t("common.progress")}
      aria-valuenow={percent}
      aria-valuemin={0}
      aria-valuemax={100}
    >
      <div className={styles.fill} style={{ width: `${percent}%` }} />
    </div>
  );
}
