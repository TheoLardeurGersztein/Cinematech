import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { useProfile } from "../context/ProfileContext";
import Avatar from "../features/profiles/Avatar";
import { t } from "../i18n";
import styles from "./Layout.module.css";

export default function Layout() {
  const { logout } = useAuth();
  const { profile } = useProfile();
  const navigate = useNavigate();
  const link = ({ isActive }) => (isActive ? `${styles.link} ${styles.active}` : styles.link);

  return (
    <>
      <header className={styles.header}>
        <nav className={styles.left} aria-label={t("nav.menu")}>
          <NavLink to="/" end className={link}>
            <img src="/list.png" alt="" className={styles.logo} />
            <span>{t("nav.home")}</span>
          </NavLink>
          <NavLink to="/library" className={link}>
            {t("nav.library")}
          </NavLink>
          <NavLink to="/discover" className={link}>
            {t("nav.discover")}
          </NavLink>
          <NavLink to="/search" className={link}>
            {t("nav.search")}
          </NavLink>
        </nav>
        <div className={styles.right}>
          <button
            type="button"
            className={styles.profileButton}
            onClick={() => navigate("/profiles")}
            title={t("nav.profiles")}
          >
            <Avatar profile={profile} size={32} />
            <span>{profile?.name}</span>
          </button>
          <button type="button" onClick={logout}>
            {t("nav.logout")}
          </button>
        </div>
      </header>
      <main className={styles.main}>
        <Outlet />
      </main>
    </>
  );
}
