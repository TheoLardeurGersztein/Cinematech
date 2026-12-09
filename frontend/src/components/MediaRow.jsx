import { useRef } from "react";
import MediaCard from "./MediaCard";
import styles from "./MediaRow.module.css";

export default function MediaRow({ title, items }) {
  const scroller = useRef(null);
  if (!items || items.length === 0) return null;

  const scroll = (direction) => {
    const el = scroller.current;
    if (el) el.scrollBy({ left: direction * el.clientWidth * 0.8, behavior: "smooth" });
  };

  return (
    <section className={styles.row}>
      <h2>{title}</h2>
      <div className={styles.wrapper}>
        <button
          type="button"
          className={`${styles.arrow} ${styles.left}`}
          onClick={() => scroll(-1)}
          aria-label="‹"
        />
        <div className={styles.scroller} ref={scroller}>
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
        />
      </div>
    </section>
  );
}
