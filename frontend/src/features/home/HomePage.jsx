import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getHome } from "../../api/home";
import EmptyState from "../../components/EmptyState";
import { mediaPath } from "../../components/MediaCard";
import MediaRow from "../../components/MediaRow";
import QueryError from "../../components/QueryError";
import { SkeletonRow } from "../../components/Skeleton";
import { useProfile } from "../../context/ProfileContext";
import { t } from "../../i18n";
import styles from "./HomePage.module.css";

export function rowLabel(row) {
  return t(`home.rows.${row.key}`, { name: row.genre?.name });
}

/** Where the "Lecture" button of a library item leads (null if nothing playable is known). */
export function playPath(media) {
  if (media.media_type === "series") {
    const ep = media.next_episode;
    return ep ? `/watch/episode/${ep.id}?series=${media.id}` : null;
  }
  return `/watch/movie/${media.id}`;
}

function Featured({ media }) {
  const play = playPath(media);
  const started = Boolean(media.progress?.position || media.next_episode?.progress?.position);
  return (
    <section
      className={styles.featured}
      style={media.backdrop ? { backgroundImage: `url(${media.backdrop})` } : undefined}
    >
      <div className={styles.featuredInfo}>
        <h1 className={styles.featuredTitle}>{media.title}</h1>
        <p className={styles.meta}>
          {[media.year, ...(media.genres || []).slice(0, 3)].filter(Boolean).join(" · ")}
        </p>
        <div>
          {play && (
            <Link to={play} className={styles.cta}>
              {started ? t("home.resume") : t("home.play")}
            </Link>
          )}
          <Link to={mediaPath(media)} className={`${styles.cta} ${styles.secondary}`}>
            {t("home.details")}
          </Link>
        </div>
      </div>
    </section>
  );
}

export default function HomePage() {
  const { profileId } = useProfile();
  const query = useQuery({ queryKey: ["home", profileId], queryFn: getHome });

  if (query.isPending) return <SkeletonRow />;
  if (query.isError) return <QueryError query={query} />;

  const featured = query.data?.featured ?? null;
  const rows = (query.data?.rows ?? []).filter((r) => r?.items?.length > 0);
  if (!featured && rows.length === 0) return <EmptyState>{t("home.empty")}</EmptyState>;

  return (
    <div>
      {featured && <Featured media={featured} />}
      {rows.map((row) => (
        <MediaRow
          key={`${row.key}-${row.genre?.id ?? ""}`}
          title={rowLabel(row)}
          items={row.items}
        />
      ))}
    </div>
  );
}
