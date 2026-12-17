import { Link } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { getHome } from "../../api/home";
import { getLibraryItem } from "../../api/library";
import EmptyState from "../../components/EmptyState";
import { InfoIcon, PlayIcon } from "../../components/Icons";
import MediaRow from "../../components/MediaRow";
import ProgressBar from "../../components/ProgressBar";
import QueryError from "../../components/QueryError";
import { SkeletonHero } from "../../components/Skeleton";
import { useProfile } from "../../context/ProfileContext";
import { isStarted, mediaPath, metaLine, playPath, progressPercent } from "../../lib/media";
import { t } from "../../i18n";
import styles from "./HomePage.module.css";

export { playPath };

export function rowLabel(row) {
  return t(`home.rows.${row.key}`, { name: row.genre?.name });
}

function Featured({ media }) {
  const play = playPath(media);
  const started = isStarted(media);
  const percent = progressPercent(media);
  // The list item has no synopsis: fetch it from the detail endpoint (cached with the detail page).
  const detail = useQuery({
    queryKey: ["library-item", media.media_type, String(media.id), "featured"],
    queryFn: () => getLibraryItem(media.media_type, media.id),
    enabled: !media.overview && media.id != null,
    staleTime: 5 * 60_000,
  });
  const overview = media.overview || detail.data?.overview || "";
  const ep = media.next_episode;

  return (
    <section
      className={styles.featured}
      style={media.backdrop ? { backgroundImage: `url(${media.backdrop})` } : undefined}
      aria-label={media.title}
    >
      <div className={styles.scrim}>
        <div className={styles.info}>
          <h1 className={styles.title}>{media.title}</h1>
          <p className={styles.meta}>
            {metaLine([
              media.year,
              media.runtime && t("common.minutes", { n: media.runtime }),
              ...(media.genres || []).slice(0, 3),
              ep && `S${ep.season_number}E${ep.episode_number}`,
            ])}
          </p>
          {overview && <p className={styles.overview}>{overview}</p>}
          {percent > 0 && (
            <div className={styles.progress}>
              <ProgressBar percent={percent} />
            </div>
          )}
          <div className={styles.actions}>
            {play && (
              <Link to={play} className="btn btn-light btn-lg">
                <PlayIcon />
                {started ? t("home.resume") : t("home.play")}
              </Link>
            )}
            <Link to={mediaPath(media)} className="btn btn-glass btn-lg">
              <InfoIcon />
              {t("home.details")}
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}

export default function HomePage() {
  const { profileId } = useProfile();
  const query = useQuery({ queryKey: ["home", profileId], queryFn: getHome });

  if (query.isPending) return <SkeletonHero />;
  if (query.isError) return <QueryError query={query} />;

  const featured = query.data?.featured ?? null;
  const rows = (query.data?.rows ?? []).filter((r) => r?.items?.length > 0);
  if (!featured && rows.length === 0) return <EmptyState>{t("home.empty")}</EmptyState>;

  return (
    <div className={featured ? styles.page : `${styles.page} ${styles.noHero}`}>
      {featured && <Featured media={featured} />}
      <div className={featured ? styles.rows : undefined}>
        {rows.map((row) => (
          <MediaRow
            key={`${row.key}-${row.genre?.id ?? ""}`}
            title={rowLabel(row)}
            items={row.items}
          />
        ))}
      </div>
    </div>
  );
}
