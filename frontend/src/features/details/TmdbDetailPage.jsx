import { useState } from "react";
import { Link, useParams } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { getTmdbDetail } from "../../api/tmdb";
import { PlayIcon } from "../../components/Icons";
import QueryError from "../../components/QueryError";
import { SkeletonHero } from "../../components/Skeleton";
import { t } from "../../i18n";
import DetailLayout from "./DetailLayout";
import styles from "./LibraryDetailPage.module.css";

export default function TmdbDetailPage({ type }) {
  const { tmdbId } = useParams();
  const [showTrailer, setShowTrailer] = useState(false);
  const query = useQuery({
    queryKey: ["tmdb-detail", type, tmdbId],
    queryFn: () => getTmdbDetail(type, tmdbId),
    staleTime: 10 * 60_000,
  });

  if (query.isPending) return <SkeletonHero />;
  if (query.isError) return <QueryError query={query} notFoundText={t("details.notFound")} />;
  const media = query.data;
  const isSeries = type === "tv";
  const libraryPath =
    media.library_id != null ? `/${isSeries ? "series" : "movie"}/${media.library_id}` : null;
  const trailerKey = media.trailer_youtube_key;

  return (
    <DetailLayout
      media={media}
      meta={[
        media.year,
        media.runtime && t("common.minutes", { n: media.runtime }),
        media.number_of_seasons && t("details.seasonsCount", { n: media.number_of_seasons }),
        media.number_of_episodes && t("details.episodesCount", { n: media.number_of_episodes }),
      ]}
      actions={
        <>
          {libraryPath && (
            <Link to={libraryPath} className="btn btn-light btn-lg">
              <PlayIcon />
              {t("details.inLibrary")}
            </Link>
          )}
          {trailerKey && (
            <button
              type="button"
              className="btn btn-glass btn-lg"
              aria-expanded={showTrailer}
              onClick={() => setShowTrailer((v) => !v)}
            >
              {showTrailer ? t("details.hideTrailer") : t("details.trailer")}
            </button>
          )}
        </>
      }
    >
      {showTrailer && trailerKey && (
        <section>
          <h2 className={styles.sectionTitle}>{t("details.trailer")}</h2>
          <div className={styles.trailer}>
            <iframe
              src={`https://www.youtube-nocookie.com/embed/${encodeURIComponent(trailerKey)}?rel=0`}
              title={t("details.trailerTitle", { title: media.title })}
              allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen"
              allowFullScreen
              referrerPolicy="strict-origin-when-cross-origin"
            />
          </div>
        </section>
      )}
      {media.cast?.length > 0 && (
        <section>
          <h2 className={styles.sectionTitle}>{t("details.cast")}</h2>
          <ul className={styles.cast}>
            {media.cast.map((name) => (
              <li key={name}>{name}</li>
            ))}
          </ul>
        </section>
      )}
    </DetailLayout>
  );
}
