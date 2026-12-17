import { Link, useParams } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { getLibraryItem } from "../../api/library";
import { PlayIcon } from "../../components/Icons";
import QueryError from "../../components/QueryError";
import { SkeletonHero } from "../../components/Skeleton";
import { useProfile } from "../../context/ProfileContext";
import { t } from "../../i18n";
import DetailLayout from "./DetailLayout";
import SeasonList from "./SeasonList";
import WatchedButton from "./WatchedButton";
import styles from "./LibraryDetailPage.module.css";

/** Loads from URL params only (never location.state), so refresh / shared links work. */
export default function LibraryDetailPage({ type }) {
  const { id } = useParams();
  const { profileId } = useProfile();
  const query = useQuery({
    queryKey: ["library-item", type, id, profileId],
    queryFn: () => getLibraryItem(type, id),
  });

  if (query.isPending) return <SkeletonHero />;
  if (query.isError) return <QueryError query={query} notFoundText={t("details.notFound")} />;
  const media = query.data;

  if (type === "series") {
    const seasons = media.seasons ?? [];
    const next = media.next_episode;
    const started = Boolean(next?.progress?.position) && !next?.progress?.completed;
    return (
      <DetailLayout
        media={media}
        meta={[
          media.year,
          media.number_of_seasons && t("details.seasonsCount", { n: media.number_of_seasons }),
          media.number_of_episodes && t("details.episodesCount", { n: media.number_of_episodes }),
        ]}
        actions={
          next ? (
            <Link to={`/watch/episode/${next.id}`} className="btn btn-light btn-lg">
              <PlayIcon />
              {started ? t("details.resume") : t("details.play")} S{next.season_number}E
              {next.episode_number}
            </Link>
          ) : null
        }
      >
        <SeasonList seasons={seasons} currentSeason={next?.season_number} />
      </DetailLayout>
    );
  }

  const progress = media.progress;
  const started = Boolean(progress?.position) && !progress?.completed;
  return (
    <DetailLayout
      media={media}
      meta={[media.year, media.runtime && t("common.minutes", { n: media.runtime })]}
      actions={
        <>
          {media.stream_url ? (
            <Link to={`/watch/movie/${media.id}`} className="btn btn-light btn-lg">
              <PlayIcon />
              {started ? t("details.resume") : t("details.play")}
            </Link>
          ) : (
            <p className={styles.unavailable}>{t("details.unavailable")}</p>
          )}
          <WatchedButton kind="movie" id={media.id} watched={Boolean(progress?.completed)} />
        </>
      }
    />
  );
}
