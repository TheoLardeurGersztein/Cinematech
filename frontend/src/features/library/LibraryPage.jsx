import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useInfiniteQuery, useQuery } from "@tanstack/react-query";
import { listGenres, listLibrary } from "../../api/library";
import EmptyState from "../../components/EmptyState";
import MediaGrid from "../../components/MediaGrid";
import QueryError from "../../components/QueryError";
import { SkeletonRow } from "../../components/Skeleton";
import TypeToggle from "../../components/TypeToggle";
import { useProfile } from "../../context/ProfileContext";
import { useDebounced } from "../../hooks/useDebounced";
import { t } from "../../i18n";
import styles from "./LibraryPage.module.css";

const ORDERINGS = ["title", "-year", "-added", "-rating"];
const STATUSES = ["unwatched", "in_progress", "completed"];

export default function LibraryPage() {
  const { profileId } = useProfile();
  const [params, setParams] = useSearchParams();

  // Filters live in the URL.
  const type = params.get("type") === "series" ? "series" : "movie";
  const search = params.get("q") ?? "";
  const genre = params.get("genre") ?? "";
  const status = STATUSES.includes(params.get("status")) ? params.get("status") : "";
  const ordering = ORDERINGS.includes(params.get("ordering")) ? params.get("ordering") : "title";

  const update = (changes) => {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(changes)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    setParams(next, { replace: true });
  };

  const [text, setText] = useState(search);
  const debounced = useDebounced(text.trim(), 300);
  useEffect(() => {
    if (debounced !== search) {
      const next = new URLSearchParams(params);
      if (debounced) next.set("q", debounced);
      else next.delete("q");
      setParams(next, { replace: true });
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- only react to the debounced text
  }, [debounced]);

  const genres = useQuery({
    queryKey: ["genres", type],
    queryFn: () => listGenres(type),
    staleTime: 10 * 60_000,
  });

  const filters = { search, genre, status, ordering };
  const query = useInfiniteQuery({
    queryKey: ["library", type, filters, profileId],
    queryFn: ({ pageParam }) =>
      listLibrary(type, {
        page: pageParam,
        ...(search && { search }),
        ...(genre && { genre }),
        ...(status && { status }),
        ordering,
      }),
    initialPageParam: 1,
    getNextPageParam: (last, pages) => (last?.next ? pages.length + 1 : undefined),
  });
  const items = (query.data?.pages ?? []).flatMap((p) => p?.results ?? []);

  return (
    <div>
      <TypeToggle
        value={type}
        onChange={(next) => update({ type: next === "series" ? "series" : "", genre: "" })}
        options={[
          { value: "movie", label: t("common.movies") },
          { value: "series", label: t("common.series") },
        ]}
      />
      <div className={styles.filters}>
        <input
          className={styles.control}
          type="search"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={t("library.searchPlaceholder")}
          aria-label={t("library.searchPlaceholder")}
        />
        <select
          className={styles.control}
          value={genre}
          onChange={(e) => update({ genre: e.target.value })}
          aria-label={t("library.genre")}
        >
          <option value="">{t("library.allGenres")}</option>
          {(genres.data ?? []).map((g) => (
            <option key={g.id} value={g.id}>
              {g.name}
            </option>
          ))}
        </select>
        <select
          className={styles.control}
          value={status}
          onChange={(e) => update({ status: e.target.value })}
          aria-label={t("library.status")}
        >
          <option value="">{t("library.allStatuses")}</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>
              {t(`library.statuses.${s}`)}
            </option>
          ))}
        </select>
        <select
          className={styles.control}
          value={ordering}
          onChange={(e) => update({ ordering: e.target.value === "title" ? "" : e.target.value })}
          aria-label={t("library.sort")}
        >
          {ORDERINGS.map((o) => (
            <option key={o} value={o}>
              {t(`library.orderings.${o}`)}
            </option>
          ))}
        </select>
      </div>
      {query.isPending && <SkeletonRow />}
      {query.isError && <QueryError query={query} />}
      {query.isSuccess && items.length === 0 && <EmptyState>{t("library.empty")}</EmptyState>}
      <MediaGrid items={items} />
      {query.hasNextPage && (
        <div className={styles.more}>
          <button
            type="button"
            onClick={() => query.fetchNextPage()}
            disabled={query.isFetchingNextPage}
          >
            {t("common.loadMore")}
          </button>
        </div>
      )}
    </div>
  );
}
