import styles from "./TypeToggle.module.css";

export default function TypeToggle({ value, onChange, options }) {
  return (
    <div className={styles.toggle} role="tablist">
      {options.map((opt) => (
        <button
          key={opt.value}
          type="button"
          role="tab"
          aria-selected={value === opt.value}
          className={value === opt.value ? `${styles.tab} ${styles.active}` : styles.tab}
          onClick={() => onChange(opt.value)}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}
