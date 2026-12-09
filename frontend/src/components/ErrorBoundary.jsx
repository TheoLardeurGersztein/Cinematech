import { Component } from "react";
import { t } from "../i18n";
import styles from "./EmptyState.module.css";

export default class ErrorBoundary extends Component {
  state = { error: null };

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    console.error("UI error:", error, info?.componentStack);
  }

  componentDidUpdate(prevProps) {
    // A new route (resetKey) gives the page another chance.
    if (this.state.error && prevProps.resetKey !== this.props.resetKey) {
      this.setState({ error: null });
    }
  }

  render() {
    if (!this.state.error) return this.props.children;
    return (
      <div className={styles.state} role="alert">
        <h2>{t("errorBoundary.title")}</h2>
        <p>{t("errorBoundary.text")}</p>
        <button type="button" onClick={() => this.setState({ error: null })}>
          {t("common.retry")}
        </button>
      </div>
    );
  }
}
