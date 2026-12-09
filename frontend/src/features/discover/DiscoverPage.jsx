import { useSearchParams } from "react-router";
import { useQuery } from "@tanstack/react-query";
import { getDiscoverRows } from "../../api/tmdb";
import EmptyState from "../../components/EmptyState";
import MediaRow from "../../components/MediaRow";
import QueryError from "../../components/QueryError";
import { SkeletonRow } from "../../components/Skeleton";
import TypeToggle from "../../components/TypeToggle";
import { t } from "../../i18n";

export default function DiscoverPage() {
  const [params, setParams] = useSearchParams();
  const type = params.get("type") === "tv" ? "tv" : "movie";
  // ONE request for the whole page (cached server-side for 6 h).
  const query = useQuery({
    queryKey: ["discover", type],
    queryFn: () => getDiscoverRows(type),
    staleTime: 10 * 60_000,
  });
  const rows = (query.data ?? []).filter((r) => r?.items?.length > 0);

  return (
    <div>
      <h1 className="page-title">{t("discover.title")}</h1>
      <TypeToggle
        align="start"
        value={type}
        onChange={(next) => setParams({ type: next }, { replace: true })}
        options={[
          { value: "movie", label: t("common.movies") },
          { value: "tv", label: t("common.series") },
        ]}
      />
      {query.isPending && <SkeletonRow />}
      {query.isError && <QueryError query={query} />}
      {query.isSuccess && rows.length === 0 && <EmptyState>{t("discover.empty")}</EmptyState>}
      {rows.map((row) => (
        <MediaRow
          key={row.genre?.id ?? row.genre?.name}
          title={row.genre?.name}
          items={row.items}
        />
      ))}
    </div>
  );
}
