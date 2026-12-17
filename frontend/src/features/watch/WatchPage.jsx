import { useEffect, useState } from "react";
import { Link, useNavigate, useParams } from "react-router";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getEpisode, getLibraryItem } from "../../api/library";
import { putProgress } from "../../api/progress";
import EmptyState from "../../components/EmptyState";
import NextEpisodeCountdown from "../../components/NextEpisodeCountdown";
import Player from "../../components/Player";
import QueryError from "../../components/QueryError";
import { Skeleton } from "../../components/Skeleton";
import { useProfile } from "../../context/ProfileContext";
import { t } from "../../i18n";
import styles from "./WatchPage.module.css";

/** Flattens the seasons of a series into playable order. */
export function flattenEpisodes(series) {
  return (series?.seasons ?? []).flatMap((s) =>
    (s.episodes ?? []).map((ep) => ({ ...ep, season_number: ep.season_number ?? s.season_number })),
  );
}

/**
 * kind="movie":   /watch/movie/:id    -> GET /library/movies/{id}/
 * kind="episode": /watch/episode/:id  -> GET /library/episodes/{id}/ (an old `?series=` param is ignored)
 */
export default function WatchPage({ kind }) {
  const { id } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { profileId } = useProfile();
  const [endedId, setEndedId] = useState(null);
  const [cancelledId, setCancelledId] = useState(null);

  // Never refetch while watching: a new signed stream_url would restart the player.
  const query = useQuery({
    queryKey: ["watch", kind, id, profileId],
    queryFn: () => (kind === "movie" ? getLibraryItem("movie", id) : getEpisode(id)),
    staleTime: Infinity,
    gcTime: 0,
    refetchOnMount: "always",
  });

  // Progress shown elsewhere must be fresh after leaving the player.
  useEffect(
    () => () => {
      queryClient.invalidateQueries({ queryKey: ["library-item"] });
      queryClient.invalidateQueries({ queryKey: ["library"] });
      queryClient.invalidateQueries({ queryKey: ["home"] });
    },
    [queryClient],
  );

  if (query.isPending) return <Skeleton height="100vh" />;
  if (query.isError) return <QueryError query={query} notFoundText={t("watch.notFound")} />;
  const current = query.data;
  if (!current) return <EmptyState role="alert" title={t("watch.notFound")} />;

  const isEpisode = kind === "episode";
  const nextId = isEpisode ? current.next_episode_id : null;
  const backTo = isEpisode ? `/series/${current.series?.id}` : `/movie/${id}`;
  const title = isEpisode
    ? `${current.series?.title ?? ""} — S${current.season_number}E${current.episode_number} ${current.title ?? ""}`
    : current.title;
  const save = (body) => putProgress(kind, id, body);
  const showCountdown = endedId === id && cancelledId !== id && nextId != null;

  return (
    <div className={styles.page}>
      <div className={styles.bar}>
        <Link to={backTo} className={styles.back}>
          ← {t("watch.back")}
        </Link>
        <span className={styles.title}>{title}</span>
      </div>
      {current.playback?.browser_compatible === false && (
        <p className={styles.warning} role="status">
          {t("watch.incompatible")}
        </p>
      )}
      <div className={styles.stage}>
        <Player
          key={`${kind}-${id}`}
          src={current.stream_url}
          poster={isEpisode ? current.series?.backdrop : current.backdrop}
          progress={current.progress}
          subtitles={current.subtitles}
          profileId={profileId}
          onSave={save}
          onEnded={() => setEndedId(id)}
          overlay={
            showCountdown ? (
              <NextEpisodeCountdown
                onComplete={() => navigate(`/watch/episode/${nextId}`, { replace: true })}
                onCancel={() => setCancelledId(id)}
              />
            ) : null
          }
        />
      </div>
    </div>
  );
}
