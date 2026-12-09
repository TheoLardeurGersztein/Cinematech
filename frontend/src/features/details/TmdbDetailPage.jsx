import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getTmdbDetail } from "../../api/tmdb";
import QueryError from "../../components/QueryError";
import { SkeletonRow } from "../../components/Skeleton";
import { t } from "../../i18n";
import DetailLayout from "./DetailLayout";
import styles from "./LibraryDetailPage.module.css";

export default function TmdbDetailPage({ type }) {
  const { tmdbId } = useParams();
  const query = useQuery({
    queryKey: ["tmdb-detail", type, tmdbId],
    queryFn: () => getTmdbDetail(type, tmdbId),
    staleTime: 10 * 60_000,
  });

  if (query.isPending) return <SkeletonRow />;
  if (query.isError) return <QueryError query={query} notFoundText={t("details.notFound")} />;
  const media = query.data;
  const isSeries = type === "tv";
  const libraryPath =
    media.library_id != null ? `/${isSeries ? "series" : "movie"}/${media.library_id}` : null;

  return (
    <DetailLayout
      media={media}
      meta={[
        media.year,
        media.runtime && t("common.minutes", { n: media.runtime }),
        media.number_of_seasons && t("details.seasonsCount", { n: media.number_of_seasons }),
        media.number_of_episodes && t("details.episodesCount", { n: media.number_of_episodes }),
        ...(media.genres ?? []),
      ]}
      actions={
        <>
          {libraryPath && (
            <Link to={libraryPath} className={styles.play}>
              {t("details.inLibrary")}
            </Link>
          )}
          {media.trailer_youtube_key && (
            <a
              href={`https://www.youtube.com/watch?v=${encodeURIComponent(media.trailer_youtube_key)}`}
              target="_blank"
              rel="noopener noreferrer"
              className={styles.play}
            >
              {t("details.trailer")}
            </a>
          )}
        </>
      }
    >
      {media.cast?.length > 0 && (
        <p className={styles.cast}>
          <strong>{t("details.cast")} :</strong> {media.cast.join(", ")}
        </p>
      )}
    </DetailLayout>
  );
}
