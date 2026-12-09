import { useState } from "react";
import { Navigate, useLocation, useNavigate } from "react-router";
import { useAuth } from "../../context/AuthContext";
import { t } from "../../i18n";
import styles from "./LoginPage.module.css";

export default function LoginPage() {
  const { login, isAuthenticated } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  if (isAuthenticated) return <Navigate to={location.state?.from?.pathname || "/"} replace />;

  const handleSubmit = async (event) => {
    event.preventDefault();
    if (submitting) return;
    setSubmitting(true);
    setError(null);
    try {
      await login(username.trim(), password);
      navigate(location.state?.from?.pathname || "/", { replace: true });
    } catch (err) {
      setError(err?.response ? t("auth.invalid") : t("auth.networkError"));
      setSubmitting(false);
    }
  };

  return (
    <div className={styles.container}>
      <form className={styles.card} onSubmit={handleSubmit}>
        <p className={styles.brand}>Cinematech</p>
        <h2>{t("auth.title")}</h2>
        <input
          className={styles.input}
          type="text"
          name="username"
          autoComplete="username"
          placeholder={t("auth.username")}
          aria-label={t("auth.username")}
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          required
        />
        <input
          className={styles.input}
          type="password"
          name="password"
          autoComplete="current-password"
          placeholder={t("auth.password")}
          aria-label={t("auth.password")}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
        />
        <button type="submit" className={styles.button} disabled={submitting}>
          {submitting ? t("auth.submitting") : t("auth.submit")}
        </button>
        {error && (
          <div className={styles.error} role="alert">
            {error}
          </div>
        )}
      </form>
    </div>
  );
}
