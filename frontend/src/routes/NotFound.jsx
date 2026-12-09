import { Link } from "react-router-dom";
import EmptyState from "../components/EmptyState";
import { t } from "../i18n";

export default function NotFound() {
  return (
    <EmptyState title={t("notFound.title")}>
      {t("notFound.text")} <Link to="/">{t("notFound.home")}</Link>
    </EmptyState>
  );
}
