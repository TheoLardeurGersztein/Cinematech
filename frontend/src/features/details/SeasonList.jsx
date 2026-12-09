import { Link } from "react-router-dom";
import EmptyState from "../../components/EmptyState";
import { t } from "../../i18n";
import styles from "./SeasonList.module.css";

export default function SeasonList({ seriesId, seasons }) {
  if (!seasons || seasons.length === 0) {
    return <EmptyState>{t("details.noEpisodes")}</EmptyState>;
  }
  return (
    <div className={styles.seasons}>
      {seasons.map((season) => (
        <section key={season.season_number}>
          <h2>{t("details.season", { n: season.season_number })}</h2>
          <ul className={styles.list}>
            {(season.episodes ?? []).map((ep) => {
              const percent = ep.progress?.completed ? 100 : (ep.progress?.percent ?? 0);
              return (
                <li key={ep.id} className={styles.episode}>
                  <div className={styles.text}>
                    <strong>
                      {ep.episode_number}. {ep.title}
                    </strong>
                    {ep.runtime ? <small>{t("common.minutes", { n: ep.runtime })}</small> : null}
                    {ep.progress?.completed && <small>{t("details.completed")}</small>}
                    {ep.overview && <p>{ep.overview}</p>}
                    {percent > 0 && (
                      <div
                        className={styles.bar}
                        role="progressbar"
                        aria-valuenow={percent}
                        aria-valuemin={0}
                        aria-valuemax={100}
                      >
                        <div className={styles.fill} style={{ width: `${percent}%` }} />
                      </div>
                    )}
                  </div>
                  {ep.stream_url ? (
                    <Link to={`/watch/episode/${ep.id}?series=${seriesId}`} className={styles.play}>
                      {ep.progress?.position && !ep.progress.completed
                        ? t("details.resume")
                        : t("details.play")}
                    </Link>
                  ) : (
                    <span className={styles.unavailable}>{t("details.unavailable")}</span>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      ))}
    </div>
  );
}
