import styles from "./EmptyState.module.css";

export default function EmptyState({ title, children, role }) {
  return (
    <div className={styles.state} role={role}>
      {title && <h2>{title}</h2>}
      {children && <p>{children}</p>}
    </div>
  );
}
