import MediaCard from "./MediaCard";
import styles from "./MediaGrid.module.css";

export default function MediaGrid({ items }) {
  return (
    <div className={styles.grid}>
      {(items || []).map((media) => (
        <MediaCard key={media.id ?? `tmdb-${media.media_type}-${media.tmdb_id}`} media={media} />
      ))}
    </div>
  );
}
