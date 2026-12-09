import { useEffect } from "react";
import { t } from "../i18n";
import styles from "./Modal.module.css";

export default function Modal({ title, onClose, children }) {
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div
      role="presentation"
      className={styles.backdrop}
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div className={styles.dialog} role="dialog" aria-modal="true" aria-label={title}>
        <h2 className={styles.title}>{title}</h2>
        {children}
        <button
          type="button"
          className={styles.close}
          onClick={onClose}
          aria-label={t("common.close")}
        >
          ×
        </button>
      </div>
    </div>
  );
}
