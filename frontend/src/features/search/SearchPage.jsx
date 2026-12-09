import { useSearchParams } from "react-router";
import { useInfiniteQuery } from "@tanstack/react-query";
import { searchTmdb } from "../../api/tmdb";
import EmptyState from "../../components/EmptyState";
import MediaGrid from "../../components/MediaGrid";
import QueryError from "../../components/QueryError";
import { SkeletonRow } from "../../components/Skeleton";
import TypeToggle from "../../components/TypeToggle";
import { useUrlText } from "../../hooks/useUrlText";
import { t } from "../../i18n";
import styles from "./SearchPage.module.css";

export default function SearchPage() {
  const [params, setParams] = useSearchParams();
  const type = params.get("type") === "tv" ? "tv" : "movie";
  const urlQuery = params.get("q") ?? "";
  const [text, setText] = useUrlText(
    urlQuery,
    (value) => {
      const next = new URLSearchParams(params);
      if (value) next.set("q", value);
      else next.delete("q");
      setParams(next, { replace: true });
    },
    400,
  );

  const enabled = urlQuery.length >= 2;
  const query = useInfiniteQuery({
    queryKey: ["tmdb-search", type, urlQuery],
    queryFn: ({ pageParam }) => searchTmdb(urlQuery, type, pageParam),
    initialPageParam: 1,
    getNextPageParam: (last) => (last.page < last.total_pages ? last.page + 1 : undefined),
    enabled,
  });
  const items = (query.data?.pages ?? []).flatMap((p) => p.results ?? []);

  return (
    <div>
      <h1 className="page-title">{t("search.title")}</h1>
      <div className={styles.bar}>
        <input
          className={styles.input}
          type="search"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={t("search.placeholder")}
          aria-label={t("search.placeholder")}
        />
      </div>
      <TypeToggle
        align="start"
        value={type}
        onChange={(next) => {
          const p = new URLSearchParams(params);
          p.set("type", next);
          setParams(p, { replace: true });
        }}
        options={[
          { value: "movie", label: t("common.movies") },
          { value: "tv", label: t("common.series") },
        ]}
      />
      {!enabled && <EmptyState>{t("search.hint")}</EmptyState>}
      {enabled && query.isPending && <SkeletonRow />}
      {enabled && query.isError && <QueryError query={query} />}
      {enabled && query.isSuccess && items.length === 0 && (
        <EmptyState>{t("search.empty")}</EmptyState>
      )}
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
