import { CheckIcon } from "../../components/Icons";
import { t } from "../../i18n";
import { useSetWatched } from "./useSetWatched";

/** Toggle "Marquer comme vu" / "Marquer comme non vu" for a movie or an episode. */
export default function WatchedButton({ kind, id, watched, compact = false, label }) {
  const mutation = useSetWatched();
  const text = watched ? t("details.markUnwatched") : t("details.markWatched");
  return (
    <button
      type="button"
      className={compact ? "btn" : "btn btn-glass btn-lg"}
      disabled={mutation.isPending}
      aria-pressed={watched}
      aria-label={label ?? (compact ? text : undefined)}
      title={text}
      onClick={() => mutation.mutate({ kind, id, watched: !watched })}
    >
      <CheckIcon />
      {compact ? null : text}
    </button>
  );
}
