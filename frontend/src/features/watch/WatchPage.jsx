import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getLibraryItem } from "../../api/library";
import { putProgress } from "../../api/progress";
import EmptyState from "../../components/EmptyState";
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
 * kind="movie":   /watch/movie/:id
 * kind="episode": /watch/episode/:id?series=<seriesId>
 * (the contract has no single-episode endpoint, so the episode is looked up in its series.)
 */
export default function WatchPage({ kind }) {
  const { id } = useParams();
  const [params] = useSearchParams();
  const seriesId = params.get("series");
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { profileId } = useProfile();
  const [endedId, setEndedId] = useState(null);
  const ended = endedId === id;

  const type = kind === "movie" ? "movie" : "series";
  const itemId = kind === "movie" ? id : seriesId;

  // Never refetch while watching: a new signed stream_url would restart the player.
  const query = useQuery({
    queryKey: ["watch", type, itemId, profileId],
    queryFn: () => getLibraryItem(type, itemId),
    enabled: itemId != null,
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

  const { current, next } = useMemo(() => {
    if (kind === "movie") return { current: query.data ?? null, next: null };
    const episodes = flattenEpisodes(query.data);
    const index = episodes.findIndex((ep) => String(ep.id) === String(id));
    return {
      current: index >= 0 ? episodes[index] : null,
      next: index >= 0 ? (episodes[index + 1] ?? null) : null,
    };
  }, [kind, query.data, id]);

  if (itemId == null) return <EmptyState role="alert" title={t("watch.notFound")} />;
  if (query.isPending) return <Skeleton height="60vh" />;
  if (query.isError) return <QueryError query={query} notFoundText={t("watch.notFound")} />;
  if (!current) return <EmptyState role="alert" title={t("watch.notFound")} />;

  const backTo = kind === "movie" ? `/movie/${id}` : `/series/${seriesId}`;
  const title =
    kind === "movie"
      ? current.title
      : `${query.data.title} — S${current.season_number}E${current.episode_number} ${current.title ?? ""}`;
  const save = (body) => putProgress(kind, id, body);

  return (
    <div className={styles.page}>
      <div className={styles.bar}>
        <Link to={backTo}>← {t("watch.back")}</Link>
        <span>{title}</span>
      </div>
      <Player
        key={`${kind}-${id}`}
        src={current.stream_url}
        poster={kind === "movie" ? current.backdrop : query.data.backdrop}
        progress={current.progress}
        onSave={save}
        onEnded={() => setEndedId(id)}
      />
      {ended && next && (
        <div className={styles.next}>
          <button
            type="button"
            onClick={() =>
              navigate(`/watch/episode/${next.id}?series=${seriesId}`, { replace: true })
            }
          >
            {t("watch.nextEpisode")}
          </button>
        </div>
      )}
    </div>
  );
}
