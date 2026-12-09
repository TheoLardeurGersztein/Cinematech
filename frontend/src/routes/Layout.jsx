import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router";
import { useAuth } from "../context/AuthContext";
import { useProfile } from "../context/ProfileContext";
import { CompassIcon, HomeIcon, LibraryIcon, LogoutIcon, SearchIcon } from "../components/Icons";
import Avatar from "../features/profiles/Avatar";
import { t } from "../i18n";
import styles from "./Layout.module.css";

/** Pages that open with a full-bleed hero: the top bar floats over it. */
export function hasHero(pathname) {
  return (
    pathname === "/" ||
    /^\/(movie|series)\/[^/]+$/.test(pathname) ||
    /^\/tmdb\/(movie|tv)\/[^/]+$/.test(pathname)
  );
}

const NAV = [
  { to: "/", end: true, label: "nav.home", Icon: HomeIcon },
  { to: "/library", label: "nav.library", Icon: LibraryIcon },
  { to: "/discover", label: "nav.discover", Icon: CompassIcon },
  { to: "/search", label: "nav.search", Icon: SearchIcon },
];

export default function Layout() {
  const { logout } = useAuth();
  const { profile } = useProfile();
  const navigate = useNavigate();
  const { pathname } = useLocation();
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const hero = hasHero(pathname);
  const solid = scrolled || !hero;
  const link = ({ isActive }) => (isActive ? `${styles.link} ${styles.active}` : styles.link);
  const tab = ({ isActive }) => (isActive ? `${styles.tab} ${styles.active}` : styles.tab);

  return (
    <>
      <header className={solid ? `${styles.header} ${styles.solid}` : styles.header}>
        <Link to="/" className={styles.brand} aria-label={`Cinematech — ${t("nav.home")}`}>
          <img src="/list.png" alt="" className={styles.logo} />
          <span>Cinematech</span>
        </Link>
        <nav className={styles.desktopNav} aria-label={t("nav.menu")}>
          {NAV.map(({ to, end, label }) => (
            <NavLink key={to} to={to} end={end} className={link}>
              {t(label)}
            </NavLink>
          ))}
        </nav>
        <div className={styles.right}>
          <button
            type="button"
            className={styles.profileButton}
            onClick={() => navigate("/profiles")}
            title={t("nav.profiles")}
            aria-label={`${t("nav.profiles")} (${profile?.name ?? ""})`}
          >
            <Avatar profile={profile} size={32} />
            <span className={styles.profileName}>{profile?.name}</span>
          </button>
          <button
            type="button"
            className={styles.logout}
            onClick={logout}
            aria-label={t("nav.logout")}
            title={t("nav.logout")}
          >
            <LogoutIcon />
            <span className={styles.logoutText}>{t("nav.logout")}</span>
          </button>
        </div>
      </header>
      <main className={hero ? styles.main : `${styles.main} ${styles.padded}`}>
        <Outlet />
      </main>
      <nav className={styles.tabbar} aria-label={t("nav.menu")}>
        {NAV.map(({ to, end, label, Icon }) => (
          <NavLink key={to} to={to} end={end} className={tab}>
            <Icon />
            <span>{t(label)}</span>
          </NavLink>
        ))}
      </nav>
    </>
  );
}
