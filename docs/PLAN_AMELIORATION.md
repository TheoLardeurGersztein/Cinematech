# Cinematech : analyse et plan d'amélioration

> Branche de travail : `main-AI` (créée depuis `master` @ `aa9102f`)
> Date de l'analyse : 9 décembre 2026
> Cible de production : serveur Ubuntu, services systemd (gunicorn + Node), nginx en reverse proxy (API + vidéos), accès local + accès distant privé (Tailscale ou équivalent).
> Choix frontend retenu : **migration vers Vite, en JavaScript, en gardant le CSS actuel** (amélioré progressivement).

---

## Sommaire

0. [Résumé](#0-résumé)
1. [État des lieux et vérification des lancements](#1-état-des-lieux-et-vérification-des-lancements)
2. [Améliorations immédiates](#2-améliorations-immédiates)
3. [Améliorations structurantes (ensuite)](#3-améliorations-structurantes-ensuite)
4. [Petites améliorations UX](#4-petites-améliorations-ux)
5. [Plan de mise en œuvre par phases](#5-plan-de-mise-en-œuvre-par-phases)
6. [Questions ouvertes](#6-questions-ouvertes)
7. [Annexe : légalité des contenus téléchargés](#7-annexe--légalité-des-contenus-téléchargés)

---

## 0. Résumé

Cinematech fonctionne dans les grandes lignes : bibliothèque locale enrichie par TMDB, profils façon Netflix, reprise de lecture, Discover et Search. Mais le projet souffre de quatre problèmes de fond à traiter **avant** d'ajouter des fonctionnalités :

1. **Sécurité** : la majorité des endpoints sont ouverts sans authentification. N'importe qui sur le réseau peut créer ou supprimer des films et lire ou écrire la progression de n'importe quel profil. Un compte peut aussi modifier les profils d'un autre compte (IDOR). La clé TMDB et la `SECRET_KEY` Django sont commitées dans Git.
2. **Installation impossible depuis zéro** :
   - la migration `media_management/0006` plantait sur une base neuve (corrigée sur `main-AI`) ;
   - `npm ci` échoue, car `package-lock.json` est désynchronisé ;
   - les dépendances Python ne sont pas épinglées : une installation neuve tire Django 6.1 alors que le code a été écrit pour la 5.0 ;
   - `REACT_APP_MEDIA_URL` est absente du `.env` versionné, donc la lecture vidéo est cassée sur une installation neuve.
3. **Fiabilité** : plusieurs erreurs 500 reproductibles, des crashs « écran blanc » du frontend (dès qu'un appel échoue, ou quand une fiche est ouverte depuis un lien), et des bugs de données (les genres des séries sont faux).
4. **Dette d'outillage** : Create React App est abandonné, il n'y a ni tests, ni linter, ni CI, et l'architecture de données côté React est dupliquée.

Ensuite viennent les gros chantiers : refonte du frontend avec boucle de revue visuelle par IA, streaming vidéo propre (accès protégé, codecs, sous-titres), serveur torrent isolé derrière NordVPN avec import automatique dans la bibliothèque, puis une dizaine de petites fonctionnalités UX (tier list, ma liste, épisode suivant automatique, etc.).

---

## 1. État des lieux et vérification des lancements

### 1.1 Architecture actuelle

```
Navigateur ──► React (CRA, :3000) ──► Django REST (:8000) ──► SQLite
                     │                       │
                     │                       └──► API TMDB (métadonnées, affiches)
                     └──► <video src="REACT_APP_MEDIA_URL/movies/..."> ──► nginx (:80, fichiers bruts, sans auth)

Script hors ligne : backend/update_db.py ──► parcourt D:\Movies et D:\Series ──► TMDB ──► SQLite
```

- **Backend** : Django + DRF + SimpleJWT. Trois apps : `accounts` (quasi vide), `profiles` (profils et progression), `media_management` (films, séries, épisodes, appels TMDB).
- **Frontend** : React 18 + React Router 6 + axios + video.js, avec CSS global par page.
- **Production** (selon toi) : Ubuntu + systemd (gunicorn, Node) + nginx.

### 1.2 Vérification des lancements (machine de dev Windows, clone neuf)

| Étape | Résultat | Détail |
|---|---|---|
| Python / Node présents | ❌ | Aucun des deux n'était installé : `python` n'était que le raccourci du Microsoft Store. Installés via winget : Python 3.12.10 et Node.js 26 LTS. |
| `pip install -r requirements.txt` | ⚠️ | Fonctionne, mais **rien n'est épinglé** : Django 6.1.4, DRF 3.18, simplejwt 5.5, moviepy 2.2 et numpy 2.5 ont été installés. |
| `manage.py check` | ✅ | Aucune erreur. `check --deploy` remonte 6 avertissements : `DEBUG`, `SECRET_KEY` non sûre, middleware CSRF absent, cookies non sécurisés, pas de HSTS ni de redirection SSL. |
| `manage.py migrate` (base neuve) | ❌ → ✅ | **Plantait** dans `media_management/0006` (`cannot drop column "title": no other columns exist`). Corrigé sur `main-AI` en réordonnant les opérations. Le schéma final est identique, donc la base existante sur le serveur n'est pas affectée. |
| `makemigrations --check` | ✅ | Modèles et migrations cohérents. |
| `runserver` + appels API | ⚠️ | Le serveur tourne, mais les tests manuels confirment les failles et les erreurs 500 de la section 2.1. |
| Appels TMDB | ✅ | La clé fonctionne (genres, recherche et détails OK). |
| Frontend `npm ci` | ❌ → ✅ | `package-lock.json` désynchronisé de `package.json` (`Missing: fsevents@2.3.3`…) : **aucune installation reproductible possible**. Resynchronisé sur `main-AI` par `npm install`. |
| Frontend `npm install` | ⚠️ | 1 622 paquets ; `npm audit` signale **110 vulnérabilités (5 critiques, 39 hautes)**, presque toutes dans l'outillage de CRA. En dépendances directes, `axios` et `react-router-dom` sont simplement à mettre à jour. |
| Frontend `npm start` | ⚠️ | Compile avec **22 avertissements ESLint** : imports inutilisés, dépendances de hooks manquantes, `alt` manquant. |
| `npm run build` | ⚠️ | Passe, avec un bundle principal de **477 Ko gzippé**. Avec `CI=true`, **échoue** (avertissements traités comme des erreurs), donc toute CI serait rouge. |

### 1.3 Frontend : parcours testé dans le navigateur

Parcours effectué avec le navigateur intégré, sur une base de démo (6 films et 1 série du domaine public, métadonnées seulement).

| Écran / action | Constat |
|---|---|
| Page de login, non connecté | **8 requêtes en échec** au chargement : `Header` et `Toolbar` appellent `/profiles/` (×2 avec le StrictMode), ce qui donne 4×401, puis 4 tentatives de refresh avec un jeton `null` (4×400). |
| Login | ✅ Fonctionne au clic. ❌ **La touche Entrée ne valide pas** : pas de `<form>`, seulement un `onClick`. |
| Choix du profil | ✅ Fonctionne. Le profil s'appelait « Pirate » : c'est le nom que le **second compte** lui avait donné pendant le test d'IDOR (S4), une preuve visible de la faille. |
| `/home` sans être connecté | ❌ **Crash** `Cannot read properties of null (reading 'length')` (B9). En build de production, ce serait une page blanche. |
| `/home` avec un film sans durée dans l'historique | ❌ **Même crash** : `continuewatching` renvoie 500 (B7), puis le front plante (B9). Cas réaliste, car `update_db.py` crée des films avec `duration=None` quand un dossier ne contient ni `.mp4` ni `.mkv`. |
| `/home` normal | ✅ S'affiche. Rangées d'affiches sans titre, sans progression ni survol informatif. « Continue watching » se trouve **en bas**, après tout le catalogue. |
| `/lib/series/1` | ❌ Logo et avatar du header **cassés** : `list.png` est résolu en `/lib/series/list.png` (B15). ❌ Source vidéo = `undefinedseries/TZ%2FS01E01.mp4` (B11). Pas de titre ni de synopsis ; épisodes affichés sous la forme « S1E1 », sans nom. |
| Discover, premier chargement | ⚠️ **12,5 s** avant le moindre contenu, **69 requêtes** (35 genres, doublées par le StrictMode). |
| Discover → clic sur une série | ❌ « The Simpsons » ouvre `/discover/movies/details/`, la page **film** (B10). |
| Fiche détail ouverte dans un nouvel onglet ou depuis un lien partagé | ❌ **Crash** `Cannot destructure property 'movie' of 'location.state' as it is null` : les fiches dépendent de `location.state` et l'URL ne contient aucun identifiant (B21). |
| Mobile (375 px) | ⚠️ Utilisable sur l'accueil. Sur la page série, mêmes images cassées ; lecteur et sélecteurs simplement empilés. |

---

## 2. Améliorations immédiates

Légende : **P0** = faille ou bug bloquant, à corriger tout de suite. **P1** = mauvaise pratique ou défaut de conception à corriger rapidement. Taille : S (< 1 h), M (une demi-journée), L (plus d'un jour).

### 2.1 Sécurité (P0), toutes confirmées par des appels réels sur l'API locale

| # | Problème | Où | Impact | Correctif | Taille |
|---|---|---|---|---|---|
| S1 | **Aucune permission par défaut** : `REST_FRAMEWORK` ne définit pas `DEFAULT_PERMISSION_CLASSES`, donc tout est en `AllowAny` sauf exception. | `backend/backend/settings.py:87` | Toute l'API est publique. | `DEFAULT_PERMISSION_CLASSES = [IsAuthenticated]` et exceptions explicites. | S |
| S2 | **Bibliothèque modifiable sans authentification** : `LibraryMovies` et `LibrarySeries` sont des `ModelViewSet`. Test : `POST` puis `DELETE /api/lib/movies/` sans token renvoient `201` puis `204`. | `media_management/views.py:16-23` | N'importe qui sur le réseau peut vider la bibliothèque. | `ReadOnlyModelViewSet` ; écriture réservée aux comptes staff. | S |
| S3 | **Progression lisible et modifiable sans authentification** : `profilemovie`, `profileepisode`, `profileseries` et `continuewatching` n'ont aucune permission. Test : `POST` sans token → `201`. | `profiles/views.py:53-163` | Fuite et altération de l'historique de tous les profils. | Permission `IsAuthenticated` et vérification que le profil appartient à `request.user`. | M |
| S4 | **IDOR sur les profils** : `ProfilesView.queryset = Profile.objects.all()`. Test : le compte B renomme le profil du compte A avec `PUT /api/profiles/1/` → `200`. | `profiles/views.py:21` | Un compte peut renommer ou supprimer les profils d'un autre compte. | `get_queryset()` filtré sur `user=request.user`. | S |
| S5 | **Secrets commités** : la clé et le jeton TMDB sont copiés dans 3 fichiers, et la `SECRET_KEY` Django est en dur. Ils sont présents dans l'historique Git depuis `85d80d2`. | `tmdb_*_API.py`, `settings.py:24` | Si le dépôt GitHub est public, ces secrets sont déjà exposés. | Régénérer le jeton TMDB, passer par des variables d'environnement (`.env` + `.env.example`), nouvelle `SECRET_KEY` en prod. | S |
| S6 | **Vidéos servies en accès libre** : nginx sert les dossiers `movies/` et `series/` sans aucun contrôle. | config nginx + `VideoPlayer.js:18` | Tout le monde sur le réseau ou le tailnet peut lister et télécharger les fichiers. | URL signées et `X-Accel-Redirect` (voir 3.2). | M |
| S7 | Middleware `CsrfViewMiddleware` absent ; `CorsMiddleware` placé après `CommonMiddleware` alors qu'il doit être tout en haut. | `settings.py:58-68` | Admin Django moins protégé ; CORS parfois ignoré sur les redirections. | Remettre le CSRF, déplacer CORS en tête de liste. | S |
| S8 | `DEBUG = True` et `ALLOWED_HOSTS` en dur, sans distinction dev/prod. | `settings.py:27-34` | Pages de debug avec traces et configuration exposées en prod. | Valeurs lues dans l'environnement. | S |

### 2.2 Bugs fonctionnels (P0/P1)

| # | Bug | Où | Effet observé | Taille |
|---|---|---|---|---|
| B1 | Migration `0006` impossible sur une base neuve. | `media_management/migrations/0006_...py` | ✅ **Corrigé sur `main-AI`.** | — |
| B2 | Les **genres des séries sont faux** : `genres_ids` est construit à partir des `id` des séries, pas de leurs genres. | `tmdb_series_API.py:18` | Test : chaque série « The Twilight Zone » reçoit `[6357, 1918, 16399, …]`, c'est-à-dire les identifiants des séries elles-mêmes. Toutes les séries importées via la recherche ont donc des genres incohérents. | S |
| B3 | `GET /api/movies/discover/` et `/api/series/discover/` sans genre renvoient **500**. | `tmdb_movies_API.py:43`, `tmdb_series_API.py:55` | `MovieGenre.objects.get(name=None)` lève `DoesNotExist`. | S |
| B4 | Les paramètres TMDB ne sont pas encodés dans l'URL. | `tmdb_movies_API.py:32`, `tmdb_series_API.py:70` | Test : chercher « Fast & Furious » envoie seulement « Fast » à TMDB. Les accents et autres caractères spéciaux sont aussi mal transmis. | S |
| B5 | `search_movies` : les deux branches du `if year` sont identiques, donc `primary_release_year=None` est envoyé quand il n'y a pas d'année. La réponse est aussi traitée **avant** de vérifier le code HTTP. | `tmdb_movies_API.py:31-36` | Crash `KeyError` dès que TMDB répond par une erreur. | S |
| B6 | `GET /api/tmdb/series/<id>/` sur un id inconnu renvoie **500** ; la vue retourne `None`. | `views.py:72-76`, `tmdb_series_API.py:79-85` | 500 au lieu de 404. Reproduit aussi dans le script d'import. | S |
| B7 | `ProfileMovie.watched()` et `ProfileEpisode.watched()` plantent si `duration` ou `watched_time` vaut `None`. | `profiles/models.py:21-22, 59-60` | Test : un seul film sans durée fait passer `continuewatching` en **500** pour tout le profil. | S |
| B8 | `ProfileSeries.current_episode()` et `current_season()` : `max()` sur une liste vide. | `profiles/models.py:40, 44` | Exception masquée par un `except Exception` qui renvoie de fausses données `{"current_episode":"1"}`. | S |
| B9 | Le frontend part en **écran blanc** si `continuewatching` échoue : `getContinueWatchingList()` renvoie `null`, puis `null.length` est évalué. | `Home.js:19-20, 32` | Tout le site disparaît, faute d'Error Boundary. | S |
| B10 | Distinction film / série basée sur `media.number_of_episodes`. | `MediaCard.js:12` | Les séries issues de Discover ou Search n'ont pas ce champ : un clic ouvre la page **film**. Dans « Continue watching », une série sans `number_of_episodes` ouvre le lecteur film. | S |
| B11 | `REACT_APP_MEDIA_URL` est absent de `frontend/.env`. | `VideoPlayer.js:18`, `SeriesViewer.js:113` | URL `undefinedmovies/...` : aucune vidéo ne se lit sur une installation neuve. | S |
| B12 | Intercepteur axios : `error.response.status` est lu alors que `error.response` vaut `undefined` sur une erreur réseau, et le nettoyage supprime `accessToken` au lieu de `access_token`. | `axiosInstance.js:30, 37-38` | Crash sur une coupure réseau ; un jeton invalide reste en place après un échec de refresh, sans redirection vers le login. | S |
| B13 | Plusieurs requêtes 401 simultanées déclenchent chacune un refresh. Avec `ROTATE_REFRESH_TOKENS` et `BLACKLIST_AFTER_ROTATION`, le deuxième refresh utilise un jeton déjà blacklisté. | `axiosInstance.js:26-44`, `settings.py:79-84` | Déconnexions aléatoires, aggravées par la durée de vie de 2 minutes du jeton d'accès. | M |
| B14 | `MovieDetails` importe `torrentListAPI`, qui n'existe plus. `downloadMovie` et `downloadingMoviesAPI` appellent des endpoints supprimés. | `MovieDetails.js:2`, `api.js:43-49` | Avertissement de compilation, code mort. | S |
| B15 | Images en chemin relatif (`src="list.png"`, `user.png`, `client.png`…). | `App.js:179, 192`, `Profile.js:60,72,79` | Sur `/lib/series/3`, le navigateur demande `/lib/series/list.png` et l'image est cassée. | S |
| B16 | Reprise de lecture des films : `currentTime` est appliqué **avant** l'initialisation de video.js, et le player n'est jamais détruit (`dispose`) au démontage. Le temps est enregistré toutes les 5 s même en pause. | `VideoPlayer.js:21-26, 33-85` | Reprise très probablement inopérante, fuite mémoire en changeant de film, écritures inutiles. | M |
| B17 | `Discover` met en cache dans `localStorage` **sans expiration** et lance 35 requêtes séquentielles au premier chargement. Le tableau des séries est dimensionné avec `genres.length`. Les fragments n'ont pas de `key`. | `Discover.js:23-75, 100-115` | Contenu figé pour toujours, chargement initial très long. | M |
| B18 | `Search` : `formData` initialisé à `[]` au lieu de `{}`, et l'input passe de non contrôlé à contrôlé. | `Search.js:11, 59` | Avertissement React, état incohérent. | S |
| B19 | `key={media.title}` dans les listes. | `MediaList.js:53`, `MediaLib.js:9` | Deux films de même titre (remakes) s'écrasent à l'affichage. | S |
| B20 | `update_db.py` et `utilsUpdateDB.py` : regex et chemins sans préfixe `r` (`"D:\Movies"`, `'(\d{4})'`). | `update_db.py:225-226`, `utilsUpdateDB.py:10, 71` | `SyntaxWarning` en Python 3.12, qui deviendra une erreur dans une version future. | S |
| B21 | Les fiches détail (`MovieDetails`, `SeriesDetails`) lisent leurs données dans `location.state` ; l'URL ne contient aucun identifiant. | `MovieDetails.js:19`, `SeriesDetails.js:12` | Ouvrir une fiche dans un nouvel onglet, la mettre en favori ou partager le lien fait planter la page. Il faut des routes `/movie/:tmdbId` et `/series/:tmdbId` qui chargent leurs données. | S |
| B22 | Le login n'est pas un `<form>`. | `Login.js:31-53` | La touche Entrée ne connecte pas ; pas de gestion du remplissage automatique par le navigateur. | S |
| B23 | `update_db.py` crée un `Movie` même quand aucun fichier vidéo n'a été trouvé (`file_path=None`, `duration=None`). | `update_db.py:54-63`, `utilsUpdateDB.py:28-35` | Films illisibles dans la bibliothèque, et ils déclenchent B7, puis B9. | S |

### 2.3 Défauts de conception et mauvaises pratiques (P1)

**Backend**
- **Client TMDB copié trois fois** (`tmdb_genres_API.py`, `tmdb_movies_API.py`, `tmdb_series_API.py`) avec la même clé et les mêmes constantes. Il faut un seul module `tmdb.py` : `requests.Session`, `params=`, `timeout=`, `raise_for_status()`, retries, cache Django et langue `fr-FR` configurable.
- **Aucun `timeout`** sur les appels `requests` : un TMDB lent bloque un worker gunicorn indéfiniment.
- **`Movie` n'a pas de `tmdb_id`** : impossible de relier un film à TMDB ou de dédoublonner. Les séries sont rapprochées par **titre** (`update_db.py:100`), ce qui casse sur les homonymes.
- **`ContinueWatchingList` est un modèle inutile** : il ne contient qu'une FK vers le profil, et sa liste est recalculée à chaque appel. Un endpoint calculé suffit, trié par `last_watched_at`.
- **Requêtes N+1 et calculs Python** dans `ProfileSeries.watched()` et `current_*()`. Il faut des agrégats ORM (`Max`, `Exists`) et `select_related` / `prefetch_related`.
- **Profil passé dans l'URL et dans le corps** (`/profilemovie/<profile_id>/...`) au lieu d'être déduit de l'utilisateur et de l'en-tête `X-Profile-ID` validé côté serveur.
- **`except:` nus et `except Exception` qui renvoient des données inventées ou `Response()` vide** (`profiles/views.py:34, 70, 106-112, 133-135`, `update_db.py:34, 119`). Les erreurs sont avalées, ce qui rend le débogage impossible.
- **Code mort** : méthodes définies dans `class Meta` des serializers (`profiles/serializers.py:21-24, 33-34`, jamais appelées) ; `fields` défini deux fois (`:30-31`) ; listes `words_to_remove` et `patterns_to_remove` jamais utilisées (`update_db.py:152-199`) ; `treat_episode_response` et `get_episode_from_tmdb` vides ; `AccountSerializer` inutilisé ; admin `CustomProfileEpisode` qui référence des champs inexistants (`movie`, `liked`).
- **`update_db.py` est un script libre** avec des chemins Windows en dur. Il faudrait une commande `manage.py scan_library` avec des chemins lus dans les settings, un mode `--dry-run` et un rapport.
- **Parsing des noms de fichiers fait maison** (`utilsUpdateDB.py`), fragile pour des titres comme « 1917 » ou « 2001 ». La bibliothèque `guessit` fait ce travail de façon fiable.
- **moviepy + numpy (plus de 100 Mo) pour lire une durée**, sans jamais refermer les fichiers (`VideoFileClip` jamais fermé). `ffprobe` fait ça en une ligne, et ffmpeg sera de toute façon nécessaire pour le streaming.
- **Durée de vie du jeton d'accès de 2 minutes** : refresh permanent, ce qui aggrave B13. 15 minutes est un meilleur compromis.
- `print()` au lieu de `logging`, champ `Profile.user` `null=True`, `Episode.title` toujours vide, `Movie.director` jamais rempli.

**Frontend**
- **Import circulaire** `api.js` ↔ `axiosInstance.js`.
- **Mélange `axios` / `axiosInstance`** : les appels de progression (`api.js:154-225`) passent par `axios` nu, donc **sans jeton**. Ça ne marche qu'à cause de la faille S3 : une fois S3 corrigée, ces appels casseront.
- **`localStorage` lu partout** (`selectedProfile`) au lieu d'un contexte React (Auth et Profil). `Header` et `Toolbar` refont **chacun** un appel `/profiles/` à chaque navigation.
- **Pas de garde de route** : on accède à `/home` sans être connecté, puis les appels échouent en silence. Pas de route 404.
- **Aucun état de chargement ni d'erreur** cohérent ; erreurs avalées par `console.log`.
- Fautes de frappe dans l'API (`dicoverMoviesAPI`), `getProfilesAPI(accountId)` ignore son argument, `useEffect` qui dépend de `accountId` et provoque un double chargement (`Profile.js:32, 36`), `removeProfileAPI` envoie un corps sur un `DELETE`.
- `webpack.config.js` n'est pas utilisé par CRA ; les dépendances `buffer` et `stream` sont inutiles ; `MovieViewer.css` n'est importé nulle part ; `package-lock.json` vide à la racine.
- CSS : `body` défini deux fois dans `global.css`, classes génériques partagées entre pages (`.button-container`, `.movie-poster`) qui se marchent dessus, couleurs en dur un peu partout.
- Accessibilité : des `<img onClick>` servent de boutons (pas de focus clavier), `alt` manquant sur `user.png`.

**Projet**
- `requirements.txt` sans versions, avec des dépendances transitives listées à la main (`colorama`, `decorator`, `proglog`…).
- `package-lock.json` désynchronisé : `npm ci` échoue. 110 vulnérabilités npm (outillage CRA). `videojs-contrib-dash` est importé alors que la lecture DASH n'est pas utilisée, ce qui alourdit fortement le bundle de 477 Ko.
- `.venv/` n'est pas ignoré par Git (seul `venv/` l'est).
- Aucun test, linter, formateur ni CI.
- README incomplet (il manque migrations, superuser, import, serveur média, variables d'environnement). Le fichier `TODO` devrait devenir des issues GitHub.
- Pas de configuration de déploiement versionnée (units systemd, conf nginx).

---

## 3. Améliorations structurantes (ensuite)

### 3.1 Frontend : migration Vite et refonte visuelle avec revue par IA

**Migration Vite, en JavaScript (choix retenu)**
- Remplacer `react-scripts` par `vite` + `@vitejs/plugin-react`. Déplacer `index.html` à la racine, renommer `REACT_APP_*` en `VITE_*` (lues via `import.meta.env`), supprimer `webpack.config.js`, `buffer` et `stream`.
- Dans `vite.config.js`, ajouter un **proxy `/api` → `127.0.0.1:8000`** : plus de CORS en dev, et le front appelle des URLs relatives comme en prod derrière nginx.
- ESLint (flat config) + Prettier ; Vitest + Testing Library pour les composants critiques (login, choix de profil, lecteur).
- **En prod, plus besoin de Node** : `npm run build` produit `dist/`, servi directement par nginx. Le service systemd Node disparaît (voir question 6.2).

**Architecture du code**
```
src/
  api/            client.js (une seule instance axios + intercepteurs + file d'attente de refresh)
                  library.js, discover.js, profiles.js, progress.js, downloads.js
  context/        AuthContext.jsx, ProfileContext.jsx
  routes/         ProtectedRoute.jsx, router.jsx (routes imbriquées + 404)
  features/       auth/, profiles/, home/, library/, discover/, search/, player/, downloads/, tierlist/
  components/     MediaCard, MediaRow, Modal, Button, Skeleton, ErrorBoundary, EmptyState
  styles/         tokens.css (variables CSS), base.css, utilities.css
```
- **TanStack Query** pour les appels réseau : cache, déduplication, états de chargement et d'erreur, invalidation. Remplace le cache `localStorage` maison de Discover et les doubles appels.
- **CSS actuel conservé**, mais centralisé dans `tokens.css` (couleurs, espacements, rayons, typographie) et migré **progressivement** vers des CSS Modules (`*.module.css`, supportés nativement par Vite) pour supprimer les collisions de classes.

**Direction visuelle proposée (« cinéma sombre »)**
- Bandeau principal sur l'accueil avec l'image de fond TMDB (`backdrop_path`, à stocker), le titre et des boutons « Reprendre » / « Lire ».
- Rangées horizontales avec cartes qui s'agrandissent au survol (titre, année, durée, barre de progression, bouton lecture) et squelettes de chargement.
- Page détail unique pour films et séries : fond, synopsis, genres, casting, bande-annonce, saisons et épisodes avec progression.
- Navigation : barre supérieure fixe sur ordinateur, barre inférieure sur mobile. Le menu hamburger actuel est peu pratique sur grand écran.
- Navigation complète au clavier (flèches dans les rangées, Entrée pour lire), utile aussi sur une TV avec navigateur.
- Interface en français (i18n simple FR/EN) et métadonnées TMDB en `fr-FR`.

**Boucle de revue visuelle par IA (« une IA qui voit le rendu »)**
- Ajouter `.claude/launch.json` avec deux configurations (`backend` : `manage.py runserver` ; `frontend` : `npm run dev`). Une session Claude Code peut alors démarrer l'app dans le navigateur intégré, **prendre des captures** de chaque page en formats bureau, tablette et mobile, les critiquer et itérer avant / après chaque changement de style.
- Ajouter des **tests visuels Playwright** (`toHaveScreenshot`) sur 5 ou 6 pages clés, avec des données de démo (fixture JSON) : toute régression visuelle est détectée en CI.
- Ajouter un **jeu de données de démo** (`manage.py loaddata demo`) avec des films du domaine public et des séries, pour que le rendu soit reproductible sans la vraie bibliothèque.

### 3.2 Streaming vidéo propre

État actuel : nginx sert les fichiers bruts sans contrôle d'accès, le navigateur lit le MKV directement (les codecs HEVC, AC3 et DTS ne passent pas dans Chrome ni Firefox), et il n'y a pas de sous-titres.

1. **Accès protégé** : l'endpoint `GET /api/stream/<movie|episode>/<id>/?exp=…&sig=…` vérifie une **URL signée** (expiration de quelques heures, `django.core.signing`). Un `<video>` ne peut pas envoyer d'en-tête `Authorization`, d'où la signature. L'endpoint répond `X-Accel-Redirect: /_protected/movies/…`, et nginx sert le fichier depuis une `location internal` avec support des Range et `sendfile`. Les URLs publiques `/movies/` et `/series/` disparaissent.
2. **Compatibilité des codecs** : `ffprobe` à l'import enregistre le conteneur et les codecs vidéo et audio. Si le fichier est compatible, lecture directe. Sinon, **remux** (`-c:v copy -c:a aac`, rapide) au moment de l'import. Plus tard, éventuellement, du **HLS à la volée** avec ffmpeg pour les fichiers HEVC.
3. **Sous-titres** : détection des `.srt` voisins et des pistes intégrées, conversion en WebVTT, sélection dans video.js, préférence de langue par profil.
4. **Lecteur** : un seul composant `Player` (video.js) pour films et épisodes. `SeriesViewer` utilise aujourd'hui une balise `<video>` brute alors que les films passent par video.js. Le nouveau lecteur gère la reprise fiable, l'épisode suivant automatique, les raccourcis clavier, la mémoire du volume, et n'enregistre la progression que pendant la lecture (événements `timeupdate`, `pause`, `ended`).

### 3.3 Serveur torrent sécurisé derrière NordVPN

**Objectif** : depuis l'app, un compte admin lance le téléchargement d'un contenu **légal** (voir annexe 7). Le trafic BitTorrent passe **uniquement** par NordVPN, avec un kill switch impossible à contourner. À la fin, le fichier est importé automatiquement dans la bibliothèque avec ses métadonnées TMDB.

**Architecture recommandée sur ton serveur Ubuntu**
```
               ┌──────────── docker compose (lancé par une unit systemd) ────────────┐
Django ──HTTP──► 127.0.0.1:8080 ─► [ gluetun : WireGuard NordLynx + pare-feu ] ◄─ network_mode ─ [ qbittorrent-nox ]
(worker)       └──────────────────────────────────────────────────────────────────────┘
   │                                      │ tout le trafic torrent sort par le tunnel, sinon rien
   └─ import ─► /var/www/media/{movies,series}  ◄── /var/www/media/downloads (volume partagé)
```
- **gluetun** prend en charge NordVPN en WireGuard (NordLynx). Son pare-feu intégré bloque tout trafic hors tunnel : si le VPN tombe, qBittorrent n'a plus aucun accès réseau. On filtre sur les serveurs NordVPN **P2P** (option `SERVER_CATEGORIES`, à vérifier dans la doc gluetun). La clé privée WireGuard s'obtient avec un jeton d'accès NordVPN.
- **qBittorrent-nox** partage le réseau de gluetun (`network_mode: service:gluetun`). Son interface web n'est exposée que sur `127.0.0.1`, pour Django uniquement, jamais sur le LAN ni le tailnet. Le reste du serveur (nginx, Tailscale, SSH) **ne passe pas** par le VPN, ce qui évite le conflit classique entre le client NordVPN et Tailscale.
- **Alternative sans Docker** : qBittorrent-nox dans un namespace réseau Linux dédié dont la seule interface est le tunnel WireGuard (units systemd `netns` + `wg-quick` + `NetworkNamespacePath=`). Même garantie, mais plus de maintenance à la main.
- NordVPN ne propose pas de redirection de port : uniquement des connexions sortantes. C'est suffisant, d'autant que les torrents d'Internet Archive incluent des **web seeds** et se téléchargent même sans pairs.

**Côté Django**
- App `downloads` : modèle `Download` (source, magnet ou infohash, `tmdb_id`, type film ou série, statut, progression, taille, ETA, erreur, `requested_by`, dates).
- Service `downloads/qbit.py` basé sur `qbittorrent-api` : catégorie `cinematech`, dossier de destination dédié, identifiants lus dans l'environnement.
- **Worker** `manage.py downloads_worker` lancé par une unit systemd. Toutes les 5 s, il synchronise les états. À la fin d'un téléchargement : il vérifie les extensions (vidéo et sous-titres uniquement), choisit le fichier principal, le déplace ou crée un lien dur vers `/var/www/media/movies/Titre (Année)/`, lance `ffprobe`, crée le `Movie` avec son `tmdb_id` (déjà connu puisque l'utilisateur a choisi le film), puis supprime le torrent ou le laisse en seed selon un ratio.
- **Garde-fous** : réservé aux comptes staff, validation stricte des magnets, contrôle de l'espace disque avant ajout, nombre maximal de téléchargements simultanés, aucune exécution de fichier téléchargé, logs d'audit.
- **Sources** : un onglet « Catalogue libre » qui interroge l'API d'Internet Archive (collection `feature_films`, avec mention de licence), les Blender Open Movies, et un champ « magnet / .torrent » libre pour tes propres sources légales. **Pas de retour des indexeurs de type YTS**, qui existaient dans l'historique du projet : ils distribuent essentiellement des contenus sous droits.

**Côté frontend** : une page « Téléchargements » avec barres de progression rafraîchies toutes les quelques secondes (ou via SSE), et un bouton « Télécharger » sur la fiche d'un contenu du catalogue libre.

### 3.4 Bibliothèque et import

- Commande `manage.py scan_library [--movies] [--series] [--dry-run]` : chemins lus dans les settings, parsing avec `guessit`, durée et codecs via `ffprobe`, rapprochement TMDB par `tmdb_id` ou par titre + année, rapport final. Remplace `update_db.py` et `utilsUpdateDB.py`.
- Contraintes d'unicité : `Movie.tmdb_id`, `Movie.file_path`, `Series.tmdb_id`, `(series, season, episode)`.
- Métadonnées enrichies : `backdrop`, `runtime`, `vote_average`, casting principal, bande-annonce, titres et noms d'épisodes en français.
- Interface « Corriger l'association » : pour un fichier mal reconnu, choisir le bon film TMDB (dans l'admin d'abord, dans l'app ensuite).
- Plus tard : surveillance des dossiers (`watchdog`) ou scan périodique via un timer systemd.

### 3.5 Backend et exploitation

- **Configuration** par variables d'environnement (`python-dotenv` ou `django-environ`) avec un `.env.example` versionné.
- **Dépendances épinglées** : `requirements.in` + `pip-compile`, ou `uv` avec fichier de verrouillage. Django 5.2 LTS (supportée jusqu'en avril 2028) ou 6.x, selon ce qui tourne déjà sur le serveur (voir question 6.1).
- **API** : permissions par défaut, résolution centralisée du profil courant (mixin `CurrentProfileMixin`), serializers distincts pour les listes et les fiches, champ `media_type` explicite, pagination, `django-filter` pour recherche, filtres et tri dans la bibliothèque, documentation OpenAPI (`drf-spectacular`).
- **Qualité** : `pytest-django`, `factory_boy`, `responses` pour simuler TMDB ; Ruff (lint + format) ; `pre-commit` ; **GitHub Actions** (tests backend + lint et build frontend + tests visuels Playwright).
- **SQLite** reste adapté à un usage familial : activer le mode WAL et ajouter une **sauvegarde quotidienne** via un timer systemd (`sqlite3 .backup`).
- **Déploiement versionné** dans un dossier `deploy/` : `gunicorn.service` (socket Unix), `cinematech-worker.service`, `docker-compose.vpn.yml` + sa unit, site nginx (`/` → `dist/`, `/api` et `/admin` → gunicorn, `/static`, `/_protected` en `internal`), et un script `deploy.sh` (pull, pip install, migrate, collectstatic, `npm ci && npm run build`, restart).
- **Accès distant privé** : nginx écoute sur le LAN et l'interface Tailscale uniquement, avec HTTPS via `tailscale cert` ou `tailscale serve`. Aucun port ouvert sur Internet.
- Logs structurés via `logging`, rotation par journald.

---

## 4. Petites améliorations UX

Une sélection courte, choisie pour rendre l'app agréable au quotidien, par ordre de priorité.

| # | Fonctionnalité | Description | Taille |
|---|---|---|---|
| U1 | **Barre de progression et « Reprendre »** | Progression visible sur chaque carte, bouton « Reprendre à 42:10 », marquer vu ou non vu. | S |
| U2 | **Épisode suivant automatique** | Compte à rebours de 10 s en fin d'épisode, mémoire de la saison en cours. | S |
| U3 | **Ma liste** | Bouton « + Ma liste » sur chaque fiche, rangée dédiée sur l'accueil. | S |
| U4 | **Tier list des films** | Par profil, classer les films de la bibliothèque en S/A/B/C/D par glisser-déposer (`@dnd-kit`), avec un filtre « films vus uniquement », export en image et comparaison entre profils. Modèle `TierEntry(profile, movie, tier, position)`. | M |
| U5 | **« Je ne sais pas quoi regarder »** | Tirage aléatoire filtré : genre, durée maximale, pas encore vu, note TMDB minimale. | S |
| U6 | **Recherche, filtres et tri dans la bibliothèque** | Prévu dans le `TODO` : recherche instantanée, filtre par genre, année ou statut vu, tri. | S |
| U7 | **Position de défilement conservée** | Prévu dans le `TODO` : les rangées horizontales et la page retrouvent leur position au retour arrière. | S |
| U8 | **J'aime / je n'aime pas** | Le champ `liked` existe déjà mais n'est pas utilisé. À exploiter pour une rangée « Parce que vous avez aimé X » via les recommandations TMDB, filtrées sur ce qui est disponible localement. | M |
| U9 | **Raccourcis du lecteur** | Espace, F, M, ←/→ ±10 s, ↑/↓ volume, choix des sous-titres. | S |
| U10 | **Avatars de profil** | Choix d'un avatar ou d'une couleur, et éventuellement un profil Enfant filtré par classification d'âge TMDB. | S |
| U11 | **Statistiques de profil** | « Mon année ciné » : heures regardées, genres préférés, top 5. | M |

---

## 5. Plan de mise en œuvre par phases

Principe : **une PR par sujet** vers `main-AI`, chaque PR testée et relue. `master` ne reçoit `main-AI` qu'au moment d'un déploiement voulu.

### Phase 0 : socle et sécurité (P0)
- [x] Créer la branche `main-AI`
- [x] Corriger la migration `0006` pour les installations neuves
- [x] `.gitignore` du backend : ajout de `.venv/`
- [x] Resynchroniser `frontend/package-lock.json` (`npm ci` fonctionne de nouveau)
- [ ] Supprimer le `package-lock.json` vide de la racine
- [ ] Configuration par variables d'environnement + `.env.example` (`SECRET_KEY`, `DEBUG`, `ALLOWED_HOSTS`, `CORS`, `TMDB_TOKEN`, `MEDIA_ROOTS`)
- [ ] **Régénérer le jeton TMDB** (action de ton côté sur themoviedb.org) et retirer les secrets du code
- [ ] Épingler les dépendances (versions alignées sur le serveur)
- [ ] Permissions : `IsAuthenticated` par défaut, bibliothèque en lecture seule, profils filtrés par utilisateur, progression liée au profil de l'utilisateur (S1–S4)
- [ ] Middleware CSRF et ordre CORS (S7)
- [ ] Tests API qui verrouillent ces garanties (401/403/404 attendus)
- [ ] Frontend : tous les appels via l'instance authentifiée, correction de l'intercepteur (B12) et file d'attente de refresh (B13)
- **Critère de fin** : les appels non authentifiés de la section 2.1 renvoient 401, un compte ne voit que ses profils, et l'installation neuve suit un README à jour.

### Phase 1 : fiabilité du backend
- [ ] Module TMDB unique (session, timeouts, `params=`, gestion d'erreurs, cache, `fr-FR`) : corrige B2–B6
- [ ] Modèles : `Movie.tmdb_id`, contraintes d'unicité, `last_watched_at`, `completed` ; suppression de `ContinueWatchingList` ; méthodes `watched()` robustes (B7, B8)
- [ ] Endpoints de progression refondus (`/api/progress/...`, profil via en-tête validé), « continuer à regarder » calculé et trié
- [ ] `media_type` dans les serializers, pagination, filtres de la bibliothèque
- [ ] `manage.py scan_library` avec `guessit` + `ffprobe` ; suppression de moviepy et numpy
- [ ] Ruff, pytest et CI GitHub Actions
- **Critère de fin** : plus aucune erreur 500 connue, couverture de tests sur les vues et services TMDB (mockés), CI verte.

### Phase 2 : migration Vite et socle frontend
- [ ] Migration CRA → Vite (JavaScript), proxy `/api`, variables `VITE_*`, ESLint, Prettier, Vitest
- [ ] `api/client.js` unique, `AuthContext` et `ProfileContext`, `ProtectedRoute`, route 404, `ErrorBoundary`
- [ ] TanStack Query (suppression du cache `localStorage` de Discover)
- [ ] Corrections B9–B11, B14–B19, B21, B22 ; suppression de `videojs-contrib-dash` ; mise à jour d'`axios` et de `react-router-dom`
- [ ] `tokens.css` + nettoyage du CSS global ; premiers CSS Modules
- [ ] `.claude/launch.json` + données de démo + tests visuels Playwright
- **Critère de fin** : `npm run build` sans avertissement, toutes les pages fonctionnent derrière le proxy, captures de référence en place.

### Phase 3 : refonte visuelle et lecteur
- [ ] Accueil avec bandeau et rangées, cartes enrichies, squelettes
- [ ] Page détail unifiée film / série
- [ ] Composant `Player` unique (reprise fiable, épisode suivant, raccourcis, sous-titres) : U1, U2, U9
- [ ] Navigation responsive (barre supérieure / inférieure), clavier, interface en français
- [ ] Itérations guidées par captures d'écran (avant / après) à chaque PR
- **Critère de fin** : parcours complet login → profil → accueil → lecture → reprise validé sur bureau et mobile.

### Phase 4 : streaming protégé et déploiement
- [ ] URLs signées + `X-Accel-Redirect` ; suppression de l'accès nginx public aux médias (S6)
- [ ] `ffprobe` et remux à l'import ; sous-titres WebVTT
- [ ] Dossier `deploy/` (units systemd, site nginx, `deploy.sh`), build statique servi par nginx, sauvegardes SQLite
- [ ] Accès distant via Tailscale (HTTPS)
- **Critère de fin** : aucun fichier vidéo accessible sans session valide ; déploiement en une commande.

### Phase 5 : téléchargements légaux via NordVPN
- [ ] `docker-compose.vpn.yml` (gluetun NordLynx + qBittorrent-nox) + unit systemd ; vérification anti-fuite (l'IP vue par un tracker de test doit être celle de NordVPN, et couper le VPN doit couper le trafic)
- [ ] App `downloads` (modèle, service `qbittorrent-api`, worker systemd, import automatique)
- [ ] Catalogue libre (Internet Archive, Blender Open Movies) + champ magnet ; page « Téléchargements »
- [ ] Garde-fous (staff, quotas, extensions, journalisation)
- **Critère de fin** : un film du domaine public est téléchargé via le VPN, importé et lisible sans intervention manuelle.

### Phase 6 : petites améliorations UX
- [ ] U3 Ma liste · U4 Tier list · U5 Tirage aléatoire · U6/U7 Bibliothèque (TODO) · U8 J'aime + recommandations · U10 Avatars · U11 Statistiques

---

## 6. Questions ouvertes

1. **Versions en production** : quelles versions de Python et de Django tournent sur le serveur Ubuntu (`python3 --version`, `pip freeze`) ? Ça détermine les versions à épingler.
2. **Service Node en prod** : le service systemd Node lance-t-il `npm start` (serveur de développement CRA) ? Si oui, il sera remplacé par un build statique servi par nginx : plus rapide, plus sûr, un service de moins.
3. **Base de production** : SQLite en prod aussi ? Faut-il migrer les données existantes (profils, progression) lors du passage aux nouveaux modèles ? Si oui, une migration de données sera écrite plutôt qu'une remise à zéro.
4. **Docker sur le serveur** : acceptable pour la brique VPN + torrent (recommandé), ou préfères-tu la variante namespace réseau en pur systemd ?
5. **Dépôt GitHub public ou privé ?** S'il est public, la régénération du jeton TMDB est urgente, et on peut envisager de purger l'historique (`git filter-repo`). Un jeton régénéré suffit dans tous les cas.
6. **Langue de l'interface** : tout en français, ou bilingue FR/EN ?

---

## 7. Annexe : légalité des contenus téléchargés

Un client BitTorrent et un VPN sont légaux. Ce qui compte, c'est **le statut du contenu**. Le VPN protège ta vie privée mais ne rend pas légal le téléchargement d'une œuvre sous droits. Sur tes deux exemples (à vérifier pour ta situation exacte) :

- **Vertigo (Hitchcock, 1958)** est **sous droits**, en France comme aux États-Unis. Le télécharger par torrent n'est pas légal.
- **Metropolis (Fritz Lang, 1927)** est dans le domaine public **aux États-Unis** depuis 2023, mais **pas en France ni dans l'UE**. La durée s'y calcule à partir du décès des auteurs (Lang est mort en 1976), ce qui le protège jusqu'à fin 2046.

**Piège fréquent** : beaucoup de films marqués « domaine public » sur Internet Archive ne le sont **qu'aux États-Unis**, où les règles sont différentes (sortie avant 1930, absence de mention de copyright ou de renouvellement). C'est le cas, par exemple, de _Le Mécano de la General_ (Keaton, mort en 1966), _His Girl Friday_ ou _La Nuit des morts-vivants_. En France, un film entre dans le domaine public **70 ans après la mort du dernier de ses auteurs** : réalisateur, scénariste, dialoguiste et compositeur de la musique originale.

Sources sûres à intégrer dans le « Catalogue libre » :
- **Blender Open Movies** (_Big Buck Bunny_, _Sintel_, _Tears of Steel_, _Spring_…), sous licence Creative Commons : libres partout.
- **Classiques libres en France aussi** : _Nosferatu_ (Murnau, 1922), les films de Georges Méliès (_Le Voyage dans la Lune_…), les films Lumière. Internet Archive fournit pour chaque fiche un `.torrent` avec web seeds.
- Les œuvres sous **licences libres** (Creative Commons) et les contenus que tu as acquis sans DRM.

Recommandation pour l'app : le catalogue intégré affiche la licence de chaque fiche. Par défaut, il se limite aux contenus sous licence Creative Commons et à une **liste blanche que tu valides toi-même**, plutôt que de faire confiance aux étiquettes d'Internet Archive.
