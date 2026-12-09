import { t } from "../i18n";
import EmptyState from "./EmptyState";

export default function QueryError({ query, notFoundText }) {
  const status = query.error?.response?.status;
  return (
    <EmptyState
      role="alert"
      title={status === 404 && notFoundText ? notFoundText : t("common.error")}
    >
      {status !== 404 && (
        <button type="button" onClick={() => query.refetch()}>
          {t("common.retry")}
        </button>
      )}
    </EmptyState>
  );
}
