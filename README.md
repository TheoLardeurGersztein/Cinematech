# Cinematech

Cinematech est une médiathèque personnelle auto-hébergée, à la manière de Netflix : l'application affiche votre propre bibliothèque de films et de séries (affiches, synopsis, notes et genres venus de TMDB), gère plusieurs comptes avec plusieurs profils, mémorise la progression de lecture de chaque profil et lit les vidéos directement dans le navigateur, avec sous-titres. Elle est pensée pour un usage familial sur un serveur privé (réseau local ou Tailscale), pas pour Internet.

## Architecture

```
                  ┌─────────────────────────── navigateur ───────────────────────────┐
                  │  React 18 + Vite (SPA)  ·  React Query  ·  lecteur vidéo + VTT   │
                  └───────────────┬──────────────────────────────────┬───────────────┘
                     JSON + JWT   │                                  │  <video src=URL signée>
                                  ▼                                  ▼
 dev  : Vite (5173, proxy /api) ─► Django 5.2 + DRF (8000)      Django vérifie la signature
 prod : nginx (build statique) ─► gunicorn (socket Unix)        puis X-Accel-Redirect ─► nginx envoie le fichier
                                  │                                  (Range, sendfile)
                    ┌─────────────┴─────────────┐
                    ▼                           ▼
             SQLite (WAL)              fichiers vidéo (movies/, series/)
        comptes, profils, catalogue,   + sous-titres .srt/.vtt voisins,
        progression, sous-titres       cache WebVTT (SUBTITLES_CACHE_DIR)
                                  ▲
                 TMDB (métadonnées, via le serveur uniquement, avec cache)
```

- `backend/` : Django (apps `accounts`, `profiles`, `media_management`), API REST décrite dans [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md).
- `frontend/` : application React (Vite), construite en fichiers statiques.
- `deploy/` : déploiement Ubuntu (systemd, nginx, sauvegardes), voir [`deploy/README.md`](deploy/README.md).
- `docs/` : contrat d'API et [plan d'amélioration](docs/PLAN_AMELIORATION.md).

## Démarrage rapide en développement

Prérequis : Python 3.10+ (3.12 conseillé) et Node 20+. Aucun compte TMDB n'est nécessaire pour la démo : le catalogue vient d'un fichier versionné et les vidéos sont générées localement.

### 1. Backend

Windows (PowerShell) :

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Linux / macOS :

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
```

Dans `backend/.env`, mettez au minimum `DJANGO_DEBUG=true` (une clé de développement est alors utilisée). Pour l'import réel de votre bibliothèque, renseignez aussi `TMDB_READ_TOKEN`, `MEDIA_MOVIES_DIR` et `MEDIA_SERIES_DIR`. Puis :

```bash
python manage.py migrate
python manage.py seed_demo --with-media     # comptes, catalogue, vidéos de test et sous-titres français
python manage.py runserver                  # http://127.0.0.1:8000
```

`--with-media` génère de petites vidéos synthétiques avec ffmpeg (fourni par le paquet `imageio-ffmpeg`, rien à installer). `seed_demo` est relançable sans danger (`--reset` repart de zéro) et ne fonctionne qu'avec `DJANGO_DEBUG=true`.

Comptes de démonstration (développement uniquement) :

| Utilisateur | Mot de passe | Profils | Droits |
|---|---|---|---|
| `theo` | `theotheo` | Theo, Enfants | administrateur |
| `helo` | `helohelo` | Helo | utilisateur |

### 2. Frontend

```bash
cd frontend
npm.cmd ci
npm.cmd run dev        # http://localhost:5173, /api est relayé vers le backend sur le port 8000
```

## Tests et qualité

Backend (depuis `backend/`, environnement virtuel activé) :

```bash
pytest                       # tests unitaires et API
ruff check .                 # lint
ruff format --check .        # format (ruff format . pour corriger)
python manage.py check
python manage.py makemigrations --check --dry-run
```

Frontend (depuis `frontend/`) :

```bash
npm run lint
npm test -- --run            # tests Vitest
npm run build                # build de production dans frontend/build
npm run e2e                  # tests de bout en bout Playwright (si installés)
```

## Commandes de gestion (`python manage.py ...`)

| Commande | Rôle |
|---|---|
| `seed_demo [--with-media] [--reset] [--force]` | Données de démonstration : utilisateurs, profils, catalogue, progression, vidéos et sous-titres de test |
| `sync_genres` | Récupère les genres TMDB (films et séries) |
| `scan_library [--movies] [--series] [--dry-run]` | Importe les vidéos de `MEDIA_MOVIES_DIR` / `MEDIA_SERIES_DIR` : nom (guessit), correspondance TMDB, durée, conteneur et codecs, sous-titres `.srt`/`.vtt` voisins convertis en WebVTT. Relançable |
| `probe_media [--missing-only]` | (Ré)analyse conteneur, codecs et durée des fichiers déjà en base |
| `extract_subtitles [--force]` | Extrait les pistes de sous-titres texte intégrées (MKV...) en WebVTT |
| `remux_library [--dry-run]` | Pour les fichiers dont seul l'audio est incompatible avec les navigateurs : écrit un `.remux.mp4` à côté de l'original (conservé), sans réencoder la vidéo. Les fichiers HEVC sont seulement signalés |

`ffprobe` est utilisé s'il est présent (paquet `ffmpeg` sur Ubuntu), sinon l'analyse passe par `ffmpeg -i`.

## Sous-titres et compatibilité vidéo

Les sous-titres voisins de la vidéo (`Film.fr.srt`, `Film.srt`, `Film.en.vtt`...) sont convertis en WebVTT et servis par une URL signée (`/api/stream/subtitle/<id>/`). L'API indique pour chaque fichier si le navigateur peut le lire sans conversion (`playback.browser_compatible` : conteneur mp4/webm/mkv, vidéo h264/vp9/av1, audio aac/mp3/opus/vorbis).

## Configuration

Tout passe par les variables d'environnement, voir [`backend/.env.example`](backend/.env.example) (développement) et [`deploy/env.production.example`](deploy/env.production.example) (production).

## Documentation

- [`docs/API_CONTRACT.md`](docs/API_CONTRACT.md) : contrat d'API entre le backend et le frontend
- [`docs/PLAN_AMELIORATION.md`](docs/PLAN_AMELIORATION.md) : analyse et plan d'amélioration
- [`deploy/README.md`](deploy/README.md) : installation sur Ubuntu, mise à jour, sauvegarde, migration depuis l'ancienne version
