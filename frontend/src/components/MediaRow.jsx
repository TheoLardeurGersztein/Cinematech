import { useRef } from "react";
import MediaCard from "./MediaCard";
import styles from "./MediaRow.module.css";

/** Moves focus between the cards of a row with the arrow keys (Home / End jump to the ends). */
export function handleRowKeys(event, container) {
  const keys = { ArrowRight: 1, ArrowLeft: -1, Home: "first", End: "last" };
  if (!(event.key in keys) || !container) return false;
  const covers = Array.from(container.querySelectorAll("a[data-card-cover]"));
  if (covers.length === 0) return false;
  const current = covers.indexOf(event.target.closest("a[data-card-cover]"));
  if (current < 0 && event.target.closest("a") == null) return false;
  const step = keys[event.key];
  let index;
  if (step === "first") index = 0;
  else if (step === "last") index = covers.length - 1;
  else index = Math.min(covers.length - 1, Math.max(0, (current < 0 ? 0 : current) + step));
  event.preventDefault();
  covers[index].focus();
  covers[index].scrollIntoView?.({ block: "nearest", inline: "nearest" });
  return true;
}

export default function MediaRow({ title, items }) {
  const scroller = useRef(null);
  if (!items || items.length === 0) return null;

  const scroll = (direction) => {
    const el = scroller.current;
    if (el) el.scrollBy({ left: direction * el.clientWidth * 0.8, behavior: "smooth" });
  };

  return (
    <section className={styles.row} aria-label={title}>
      <h2 className={styles.title}>{title}</h2>
      <div className={styles.wrapper}>
        <button
          type="button"
          className={`${styles.arrow} ${styles.left}`}
          onClick={() => scroll(-1)}
          aria-label="‹"
          tabIndex={-1}
        />
        {/* eslint-disable-next-line jsx-a11y/no-static-element-interactions -- arrow keys bubble up from the card links */}
        <div
          className={styles.scroller}
          ref={scroller}
          onKeyDown={(e) => handleRowKeys(e, scroller.current)}
        >
          {items.map((media) => (
            <MediaCard
              key={media.id ?? `tmdb-${media.media_type}-${media.tmdb_id}`}
              media={media}
            />
          ))}
        </div>
        <button
          type="button"
          className={`${styles.arrow} ${styles.right}`}
          onClick={() => scroll(1)}
          aria-label="›"
          tabIndex={-1}
        />
      </div>
    </section>
  );
}
