import styles from "./TypeToggle.module.css";

/** Pill tabs. `align="start"` left-aligns them, `"inline"` also drops the page padding (default: centered). */
export default function TypeToggle({ value, onChange, options, align = "center" }) {
  const move = (event, index) => {
    const delta = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!delta) return;
    event.preventDefault();
    const nextIndex = (index + delta + options.length) % options.length;
    onChange(options[nextIndex].value);
    event.currentTarget.parentElement.querySelectorAll("[role=tab]")[nextIndex]?.focus();
  };
  return (
    <div className={`${styles.toggle} ${styles[align] ?? ""}`} role="tablist">
      {options.map((opt, index) => (
        <button
          key={opt.value}
          type="button"
          role="tab"
          aria-selected={value === opt.value}
          tabIndex={value === opt.value ? 0 : -1}
          className={value === opt.value ? `${styles.tab} ${styles.active}` : styles.tab}
          onClick={() => onChange(opt.value)}
          onKeyDown={(e) => move(e, index)}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
}
