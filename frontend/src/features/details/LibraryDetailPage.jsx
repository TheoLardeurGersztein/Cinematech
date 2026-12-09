import { Link, useParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getLibraryItem } from "../../api/library";
import QueryError from "../../components/QueryError";
import { SkeletonRow } from "../../components/Skeleton";
import { useProfile } from "../../context/ProfileContext";
import { t } from "../../i18n";
import DetailLayout from "./DetailLayout";
import SeasonList from "./SeasonList";
import styles from "./LibraryDetailPage.module.css";

/** Loads from URL params only (never location.state), so refresh / shared links work. */
export default function LibraryDetailPage({ type }) {
  const { id } = useParams();
  const { profileId } = useProfile();
  const query = useQuery({
    queryKey: ["library-item", type, id, profileId],
    queryFn: () => getLibraryItem(type, id),
  });

  if (query.isPending) return <SkeletonRow />;
  if (query.isError) return <QueryError query={query} notFoundText={t("details.notFound")} />;
  const media = query.data;

  if (type === "series") {
    const seasons = media.seasons ?? [];
    return (
      <DetailLayout
        media={media}
        meta={[
          media.year,
          media.number_of_seasons && t("details.seasonsCount", { n: media.number_of_seasons }),
          media.number_of_episodes && t("details.episodesCount", { n: media.number_of_episodes }),
          ...(media.genres ?? []),
        ]}
      >
        <SeasonList seriesId={media.id} seasons={seasons} />
      </DetailLayout>
    );
  }

  const started = Boolean(media.progress?.position) && !media.progress?.completed;
  return (
    <DetailLayout
      media={media}
      meta={[
        media.year,
        media.runtime && t("common.minutes", { n: media.runtime }),
        ...(media.genres ?? []),
      ]}
      actions={
        media.stream_url ? (
          <Link to={`/watch/movie/${media.id}`} className={styles.play}>
            {started ? t("details.resume") : t("details.play")}
          </Link>
        ) : (
          <p className={styles.unavailable}>{t("details.unavailable")}</p>
        )
      }
    />
  );
}
