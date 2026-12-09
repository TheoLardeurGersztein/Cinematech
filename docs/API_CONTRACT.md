# Cinematech — contrat d'API v2

Référence commune backend / frontend pour la refonte (`main-AI`). Toute divergence doit être signalée, pas improvisée.

## Conventions

- Base : `/api/`. En dev, le frontend Vite proxifie `/api` vers `http://127.0.0.1:8000` ; le front n'utilise **que des URLs relatives**.
- Auth : JWT (SimpleJWT) dans `Authorization: Bearer <access>`. Durée d'accès 15 min, refresh 7 jours, rotation + blacklist.
- **Tous les endpoints exigent l'authentification**, sauf `POST /api/account/token/`, `POST /api/account/token/refresh/` et `GET /api/stream/...` (protégé par signature).
- Profil courant : en-tête `X-Profile-ID: <id>` sur les endpoints marqués **[P]**. Absent → `400`, profil n'appartenant pas à l'utilisateur → `403`.
- Erreurs : format DRF `{"detail": "..."}` ; validation : `{"champ": ["message"]}`. Jamais de `200` avec un corps vide pour masquer une erreur.
- Pagination (listes de la bibliothèque) : `{"count", "next", "previous", "results"}`, `page_size` 60 par défaut, `?page_size=` max 200.
- Dates ISO 8601. Durées en **secondes** (`position`, `duration`) sauf `runtime` en **minutes** (métadonnée TMDB, pour l'affichage).
- Images : URLs absolues TMDB (`poster` en w500, `backdrop` en w1280) ou `null` (le front affiche un placeholder).
- Écriture sur la bibliothèque : uniquement via l'admin Django (staff). L'API bibliothèque est en lecture seule.

## Objets partagés

```jsonc
// Progress
{ "position": 1260, "duration": 5400, "percent": 23, "completed": false, "updated_at": "2026-12-09T20:00:00Z" }

// MediaItem — élément de liste de la bibliothèque
{
  "id": 12, "media_type": "movie",            // "movie" | "series"
  "tmdb_id": 603, "title": "Matrix", "year": 1999,
  "poster": "https://image.tmdb.org/t/p/w500/...", "backdrop": "https://image.tmdb.org/t/p/w1280/...",
  "runtime": 136,                              // minutes, null pour une série
  "genres": ["Action", "Science-Fiction"],
  "vote_average": 8.2,
  "progress": Progress | null,                 // films, si [P] fourni
  "next_episode": NextEpisode | null           // séries, si [P] fourni
}

// NextEpisode
{ "id": 301, "season_number": 1, "episode_number": 3, "title": "...", "progress": Progress | null }

// Episode
{ "id": 301, "season_number": 1, "episode_number": 3, "title": "...", "overview": "...", "runtime": 25,
  "stream_url": "/api/stream/episode/301/?exp=...&sig=..." | null, "progress": Progress | null }

// TmdbItem — résultat TMDB (Discover / Search)
{ "tmdb_id": 603, "media_type": "movie", "title": "Matrix", "year": 1999, "poster": "...", "backdrop": "...",
  "overview": "...", "vote_average": 8.2, "library_id": 12 | null }   // library_id : présent localement ?
```

## Compte

| Méthode | URL | Corps / réponse |
|---|---|---|
| POST | `/api/account/token/` | `{username, password}` → `{access, refresh}` |
| POST | `/api/account/token/refresh/` | `{refresh}` → `{access, refresh}` |
| GET | `/api/account/me/` | `{id, username, is_staff}` |

## Profils (limités aux profils de `request.user`)

| Méthode | URL | Corps / réponse |
|---|---|---|
| GET | `/api/profiles/` | `[{id, name, avatar}]` |
| POST | `/api/profiles/` | `{name, avatar?}` → profil créé (`201`) |
| PATCH | `/api/profiles/{id}/` | `{name?, avatar?}` → profil |
| DELETE | `/api/profiles/{id}/` | `204` |

`avatar` : chaîne courte (clé d'avatar ou couleur, ex. `"violet"`), défaut `"violet"`. Le profil d'un autre utilisateur → `404`.

## Accueil [P]

`GET /api/home/` →
```jsonc
{
  "featured": MediaItem | null,   // un média avec backdrop, de préférence en cours ou récent
  "rows": [
    { "key": "continue_watching", "items": [MediaItem] },  // omis si vide
    { "key": "recent_movies",     "items": [MediaItem] },
    { "key": "recent_series",     "items": [MediaItem] },
    { "key": "genre", "genre": {"id": 28, "name": "Action"}, "items": [MediaItem] }  // 0..6 rangées
  ]
}
```
Les libellés des rangées sont traduits côté front à partir de `key`.

**Reprendre** : films avec progression non terminée (`position > 0`) + séries dont au moins un épisode a une progression et qui ne sont pas terminées ; tri par dernière activité décroissante.

## Bibliothèque [P optionnel : ajoute progress / next_episode]

| Méthode | URL | Réponse |
|---|---|---|
| GET | `/api/library/movies/` | page de `MediaItem` |
| GET | `/api/library/movies/{id}/` | `MovieDetail` |
| GET | `/api/library/series/` | page de `MediaItem` |
| GET | `/api/library/series/{id}/` | `SeriesDetail` |
| GET | `/api/library/episodes/{id}/` | `Episode` + `{series: {id, title, poster, backdrop}, previous_episode_id, next_episode_id}` |
| GET | `/api/library/genres/?type=movie\|series` | `[{id, name}]` |

Filtres des listes : `?search=` (titre, insensible à la casse/accents si possible), `?genre=<id>`, `?year=`, `?status=unwatched|in_progress|completed` (nécessite [P]), `?ordering=title|-year|-added|-rating` (défaut `title`).

```jsonc
// MovieDetail = MediaItem + 
{ "overview": "...", "release_date": "1999-03-31", "original_language": "en",
  "stream_url": "/api/stream/movie/12/?exp=...&sig=..." | null }   // null si aucun fichier

// SeriesDetail = MediaItem +
{ "overview": "...", "first_air_date": "...", "number_of_seasons": 2, "number_of_episodes": 20,
  "seasons": [ { "season_number": 1, "episodes": [Episode] } ] }  // uniquement les épisodes présents localement
```

**Épisode suivant** (`next_episode`) : dernier épisode touché (progression la plus récente) ; s'il est terminé → l'épisode suivant disponible (même saison, sinon premier de la saison suivante) ; s'il n'y en a pas → `null` ; si aucune progression → premier épisode disponible.

## Progression [P]

| Méthode | URL | Corps / réponse |
|---|---|---|
| PUT | `/api/progress/movie/{id}/` | `{position, completed?}` → `Progress` |
| DELETE | `/api/progress/movie/{id}/` | `204` (remise à zéro = « non vu ») |
| PUT | `/api/progress/episode/{id}/` | `{position, completed?}` → `Progress` |
| DELETE | `/api/progress/episode/{id}/` | `204` |

`completed` est calculé automatiquement si non fourni : `position >= 90 %` de la durée (films) ou `>= 85 %` (épisodes). `completed: true` sans position = « marquer comme vu ». Le front envoie la position toutes les ~10 s **pendant la lecture uniquement**, plus à `pause` et `ended`.

## TMDB (proxy serveur, avec cache)

| Méthode | URL | Réponse |
|---|---|---|
| GET | `/api/tmdb/search/?q=&type=movie\|tv&page=1` | `{page, total_pages, results: [TmdbItem]}` |
| GET | `/api/tmdb/discover/rows/?type=movie\|tv` | `[{genre: {id, name}, items: [TmdbItem]}]` — **une seule requête** pour toute la page Discover, cache serveur 6 h |
| GET | `/api/tmdb/movie/{tmdb_id}/` | `TmdbDetail` |
| GET | `/api/tmdb/tv/{tmdb_id}/` | `TmdbDetail` |

```jsonc
// TmdbDetail = TmdbItem +
{ "release_date": "...", "runtime": 136, "number_of_seasons": null, "number_of_episodes": null,
  "genres": ["Action"], "cast": ["Keanu Reeves", "..."], "trailer_youtube_key": "vKQi3bBA1y8" | null }
```
TMDB injoignable → `502` ; identifiant inconnu → `404`. Langue des métadonnées : `TMDB_LANGUAGE` (défaut `fr-FR`).

## Streaming

`GET /api/stream/{movie|episode}/{id}/?exp=<unix>&sig=<hex>` — sans JWT (un `<video>` ne peut pas envoyer d'en-tête) ; la signature HMAC (`SECRET_KEY`) couvre `kind:id:exp`, validité `STREAM_URL_TTL` (défaut 6 h). Signature invalide ou expirée → `403`.
- Dev : réponse fichier avec support des requêtes `Range` (`206`).
- Prod (`STREAM_USE_X_ACCEL=true`) : en-tête `X-Accel-Redirect: /_protected/{movies|series}/<chemin>` servi par nginx (`location /_protected/ { internal; }`).
Les `stream_url` sont générées par les serializers ; le front ne construit jamais d'URL de média.

## Variables d'environnement (backend)

`DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `DATABASE_PATH`, `TMDB_READ_TOKEN`, `TMDB_LANGUAGE`, `MEDIA_MOVIES_DIR`, `MEDIA_SERIES_DIR`, `STREAM_USE_X_ACCEL`, `STREAM_URL_TTL`. Documentées dans `backend/.env.example`.

## Vague 2 : sous-titres et format vidéo

`MovieDetail` et `Episode` (y compris dans `SeriesDetail.seasons[].episodes[]` et `/api/library/episodes/{id}/`) gagnent :

```jsonc
"subtitles": [ { "id": 7, "lang": "fr", "label": "Français", "url": "/api/stream/subtitle/7/?exp=...&sig=..." } ],
"playback": { "container": "mp4", "video_codec": "h264", "audio_codec": "aac", "browser_compatible": true } | null
```
- `url` : fichier **WebVTT** signé (même mécanisme que les vidéos, `kind = subtitle`), `Content-Type: text/vtt`.
- `browser_compatible` : `true` si conteneur mp4/webm/mkv + vidéo h264/vp9/av1 + audio aac/mp3/opus/vorbis ; `null` si inconnu (fichier non analysé).
- Le front propose les sous-titres dans le lecteur (désactivés par défaut, dernier choix mémorisé par profil côté navigateur) et affiche un avertissement discret si `browser_compatible === false`.

## Plus tard (vague 3)

Ma liste, j'aime / je n'aime pas, tier list, tirage aléatoire, statistiques, téléchargements.
