import { useState } from "react";
import { Link } from "react-router";
import EmptyState from "../../components/EmptyState";
import { PlayIcon } from "../../components/Icons";
import ProgressBar from "../../components/ProgressBar";
import TypeToggle from "../../components/TypeToggle";
import { t } from "../../i18n";
import WatchedButton from "./WatchedButton";
import styles from "./SeasonList.module.css";

export default function SeasonList({ seasons, currentSeason }) {
  const [chosen, setChosen] = useState(null);
  if (!seasons || seasons.length === 0) {
    return <EmptyState>{t("details.noEpisodes")}</EmptyState>;
  }
  const numbers = seasons.map((s) => s.season_number);
  const active = numbers.includes(chosen)
    ? chosen
    : numbers.includes(currentSeason)
      ? currentSeason
      : numbers[0];
  const season = seasons.find((s) => s.season_number === active);

  return (
    <section className={styles.seasons} aria-label={t("details.seasons")}>
      <div className={styles.head}>
        <h2 className={styles.title}>{t("details.episodes")}</h2>
        {seasons.length > 1 && (
          <TypeToggle
            value={active}
            onChange={setChosen}
            align="inline"
            options={seasons.map((s) => ({
              value: s.season_number,
              label: t("details.season", { n: s.season_number }),
            }))}
          />
        )}
      </div>
      <ul className={styles.list}>
        {(season?.episodes ?? []).map((ep) => {
          const completed = Boolean(ep.progress?.completed);
          const percent = completed ? 100 : (ep.progress?.percent ?? 0);
          const started = Boolean(ep.progress?.position) && !completed;
          return (
            <li key={ep.id} className={styles.episode}>
              <span className={styles.number} aria-hidden="true">
                {ep.episode_number}
              </span>
              <div className={styles.text}>
                <strong className={styles.epTitle}>
                  <span className="visually-hidden">{ep.episode_number}. </span>
                  {ep.title}
                </strong>
                <small className={styles.sub}>
                  {ep.runtime ? t("common.minutes", { n: ep.runtime }) : null}
                  {completed && <span className={styles.seen}> · {t("details.completed")}</span>}
                </small>
                {ep.overview && <p className={styles.overview}>{ep.overview}</p>}
                {!completed && <ProgressBar percent={percent} />}
              </div>
              <div className={styles.buttons}>
                {ep.stream_url ? (
                  <Link to={`/watch/episode/${ep.id}`} className={`btn btn-primary ${styles.play}`}>
                    <PlayIcon />
                    <span>{started ? t("details.resume") : t("details.play")}</span>
                  </Link>
                ) : (
                  <span className={styles.unavailable}>{t("details.unavailable")}</span>
                )}
                <WatchedButton kind="episode" id={ep.id} watched={completed} compact />
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
