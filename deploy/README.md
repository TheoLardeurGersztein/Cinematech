# Déploiement de Cinematech (Ubuntu, systemd, nginx)

Cible : un serveur Ubuntu 22.04 / 24.04 sur réseau privé (LAN et/ou Tailscale). **Aucun port ouvert sur Internet, aucun process Node en production** : nginx sert le build Vite, gunicorn sert l'API derrière une socket Unix, et les vidéos sont envoyées par nginx (`X-Accel-Redirect`) après vérification d'une URL signée par Django.

```
navigateur ──► nginx (LAN / Tailscale)
                ├─ /            frontend/build   (SPA, repli sur index.html)
                ├─ /assets/     idem, cache long (fichiers hachés)
                ├─ /api /admin  ──► /run/cinematech.sock ──► gunicorn ──► Django ──► SQLite (WAL)
                ├─ /static/     /var/lib/cinematech/static
                └─ /_protected/ (internal) /var/www/media/{movies,series}   ◄── X-Accel-Redirect de Django
```

Contenu du dossier :

| Fichier | Rôle |
|---|---|
| `systemd/cinematech-gunicorn.{socket,service}` | API (socket Unix `/run/cinematech.sock`) |
| `systemd/cinematech-backup.{service,timer}` + `backup-db.sh` | sauvegarde quotidienne de SQLite, 14 jours conservés |
| `nginx/cinematech.conf` | blocs `server` (adresses LAN / Tailscale, HTTPS en commentaire) |
| `nginx/cinematech-app.conf`, `nginx/cinematech-headers.conf` | routes partagées (snippets) et en-têtes de sécurité |
| `deploy.sh` | installation / mise à jour idempotente |
| `env.production.example` | modèle de `backend/.env` |
| `windows/` | dev sous Windows en dual boot : monter le disque des médias en lecture seule via WSL2 ([guide](windows/README.md)) |

Hypothèses de chemins (à adapter dans les fichiers si besoin) : code dans `/opt/cinematech`, vidéos dans `/var/www/media/movies` et `/var/www/media/series` (point de montage du disque de 4 To), données dans `/var/lib/cinematech`, sauvegardes dans `/var/backups/cinematech`.

## 1. Première installation

### 1.1 Paquets

```bash
sudo apt update
sudo apt install -y git nginx python3 python3-venv python3-pip sqlite3 ffmpeg curl
# Node 20+ pour construire le frontend (nodesource ou nvm). Il n'est utilisé qu'au build.
node --version   # >= 20
ffprobe -version # ffmpeg et ffprobe sont installés par le paquet ffmpeg
```

`ffprobe` est utilisé automatiquement par `scan_library` et `probe_media` (sans lui, le code se rabat sur `ffmpeg -i`).

### 1.2 Utilisateur et dossiers

```bash
sudo adduser --system --group --home /opt/cinematech cinematech
sudo mkdir -p /var/lib/cinematech/{static,subtitles} /var/backups/cinematech /var/www/media/{movies,series}
sudo chown -R cinematech:cinematech /opt/cinematech /var/lib/cinematech /var/backups/cinematech
```

Permissions des médias : les vidéos doivent être **lisibles par l'utilisateur nginx (`www-data`)** (c'est nginx qui les envoie) et lisibles/écrivables par `cinematech` si vous utilisez `remux_library`.

```bash
sudo chown -R cinematech:www-data /var/www/media
sudo chmod -R u=rwX,g=rX,o= /var/www/media
sudo chmod g+s /var/www/media /var/www/media/movies /var/www/media/series   # les nouveaux fichiers héritent du groupe
```

Les médias sont sous `/var/www`, mais **aucun bloc `server` ne doit les servir directement** : seul `location /_protected/` (marqué `internal`) y accède. Vérifiez qu'aucun site actif n'a `root /var/www;` ou un `alias` vers `/var/www/media` (le site `default` d'Ubuntu utilise `/var/www/html`, sans danger) : `grep -rn "/var/www" /etc/nginx/sites-enabled/`.

Rangez les films dans `/var/www/media/movies` (`Titre (2010)/Titre (2010).mkv`) et les séries dans `/var/www/media/series` (`Série/Season 01/Série S01E01.mkv`). Les sous-titres `.srt`/`.vtt` à côté de la vidéo (`Titre (2010).fr.srt`) sont détectés au scan.

Si les médias sont ailleurs : changez `MEDIA_MOVIES_DIR`/`MEDIA_SERIES_DIR` dans `.env` **et** le `alias` de `location /_protected/` dans `nginx/cinematech-app.conf` (`MEDIA_ROOT` = dossier qui contient `movies/` et `series/`).

### 1.3 Code et configuration

```bash
sudo -u cinematech git clone <url-du-depot> /opt/cinematech
cd /opt/cinematech && sudo -u cinematech git checkout <branche>   # master ou main-AI selon ce que vous déployez
sudo -u cinematech cp deploy/env.production.example backend/.env
sudo -u cinematech chmod 600 backend/.env
sudo -u cinematech nano backend/.env     # SECRET_KEY, ALLOWED_HOSTS, TMDB_READ_TOKEN, adresses...
chmod +x deploy/deploy.sh deploy/backup-db.sh
```

Générer la clé secrète : `python3 -c "import secrets; print(secrets.token_urlsafe(64))"`.

### 1.4 nginx : adresses d'écoute (LAN et Tailscale uniquement)

Éditez `deploy/nginx/cinematech.conf` : remplacez `192.168.1.20` par l'IP LAN du serveur (`ip -4 addr`) et, si besoin, `100.64.0.10` par l'IP Tailscale (`tailscale ip -4`). **N'écoutez jamais sur `0.0.0.0`.** Vérifiez aussi le pare-feu : `sudo ufw allow from 192.168.1.0/24 to any port 80` et `sudo ufw allow in on tailscale0`.

### 1.5 Tailscale (accès distant privé)

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
tailscale ip -4                    # à reporter dans nginx
```

HTTPS recommandé (les navigateurs exigent un contexte sécurisé pour certaines fonctions) : activez MagicDNS et HTTPS dans la console Tailscale, puis

```bash
sudo tailscale cert cinema.<tailnet>.ts.net
sudo install -d /etc/ssl/tailscale && sudo mv cinema.<tailnet>.ts.net.* /etc/ssl/tailscale/
```

Décommentez le second bloc `server` de `cinematech.conf`, puis dans `backend/.env` : `DJANGO_HTTPS=true`, `DJANGO_CSRF_TRUSTED_ORIGINS=https://cinema.<tailnet>.ts.net`, `DJANGO_ALLOWED_HOSTS` incluant ce nom. Les certificats durent 90 jours : renouvelez-les avec la même commande (timer mensuel) puis `sudo systemctl reload nginx`. Variante sans certificat à gérer : `sudo tailscale serve --bg 8080` et un `server` nginx sur `127.0.0.1:8080`.

### 1.6 Premier déploiement

```bash
INSTALL_CONFIG=1 /opt/cinematech/deploy/deploy.sh      # depuis un compte sudoer
```

Le script s'exécute depuis un compte administrateur : les étapes « code » (git, pip, migrate, npm) tournent en tant que `cinematech` (via `sudo -u`), les étapes systemd/nginx via `sudo`. `INSTALL_CONFIG=1` copie les unités systemd et les snippets nginx, active `cinematech-gunicorn.socket` et le timer de sauvegarde. Il fait ensuite : `git pull`, venv + `pip install -r requirements.txt`, sauvegarde de la base, `migrate`, `collectstatic`, `npm ci && npm run build`, `nginx -t`, redémarrage de gunicorn, rechargement de nginx, test de santé.

Puis, une seule fois :

```bash
cd /opt/cinematech/backend
sudo -u cinematech .venv/bin/python manage.py createsuperuser
sudo -u cinematech .venv/bin/python manage.py sync_genres      # genres TMDB
sudo -u cinematech .venv/bin/python manage.py scan_library     # import, métadonnées, codecs, sous-titres voisins
sudo -u cinematech .venv/bin/python manage.py extract_subtitles   # pistes intégrées (optionnel)
```

Ouvrez `http://<ip-lan>/`, connectez-vous (compte créé dans `/admin/` ou via `createsuperuser`), créez un profil.

Contrôles utiles : `systemctl status cinematech-gunicorn.socket cinematech-gunicorn`, `journalctl -u cinematech-gunicorn -f`, `sudo nginx -t`, `systemctl list-timers cinematech-backup.timer`.

## 2. Mise à jour

```bash
/opt/cinematech/deploy/deploy.sh      # depuis un compte sudoer
```

Le script est idempotent (relançable sans risque). Options : `SKIP_PULL=1`, `SKIP_FRONTEND=1`, `BRANCH=autre-branche`. Si `nginx/*.conf` ou `systemd/*` ont changé : relancez avec `INSTALL_CONFIG=1` (le fichier `sites-available/cinematech` n'est jamais écrasé s'il existe : vos adresses IP sont conservées ; comparez à la main avec `deploy/nginx/cinematech.conf`).

Après une mise à jour qui ajoute des analyses de fichiers (colonnes codecs, sous-titres) : `manage.py probe_media --missing-only` puis `manage.py scan_library` (les sous-titres voisins sont convertis à chaque scan).

### Compatibilité des fichiers dans le navigateur

`probe_media` (ou `scan_library`) enregistre conteneur et codecs ; l'API expose `playback.browser_compatible`. Pour les fichiers dont **seul l'audio** est incompatible (AC3, DTS...) :

```bash
sudo -u cinematech .venv/bin/python manage.py remux_library --dry-run   # voir ce qui serait fait
sudo -u cinematech .venv/bin/python manage.py remux_library             # écrit <nom>.remux.mp4 à côté de l'original (conservé)
```

Les fichiers HEVC (vidéo incompatible) ne sont pas transcodés : ils sont seulement signalés.

## 3. Sauvegarde et restauration

La base est dans `/var/lib/cinematech/db.sqlite3` (mode WAL). Le timer `cinematech-backup.timer` lance chaque nuit (03:30) `backup-db.sh` : `sqlite3 .backup` (copie cohérente à chaud) vers `/var/backups/cinematech/db-AAAA-MM-JJ.sqlite3`, 14 jours conservés. Sauvegarde manuelle : `sudo systemctl start cinematech-backup.service`.

À sauvegarder aussi, hors serveur : `backend/.env` et le dossier de sauvegardes. Le cache `subtitles/` est régénérable (`scan_library`, `extract_subtitles --force`), les vidéos relèvent de votre propre stratégie.

Restauration :

```bash
sudo systemctl stop cinematech-gunicorn.service
sudo -u cinematech cp /var/backups/cinematech/db-2026-12-01.sqlite3 /var/lib/cinematech/db.sqlite3
sudo rm -f /var/lib/cinematech/db.sqlite3-wal /var/lib/cinematech/db.sqlite3-shm
sudo systemctl start cinematech-gunicorn.service
```

## 4. Migrer depuis l'ancienne installation

L'ancienne version tournait avec un service Node (serveur de dev React / `serve`) et nginx qui exposait directement les dossiers vidéos. À faire, dans l'ordre :

1. **Sauvegarder** l'ancienne base : `cp db.sqlite3 db.sqlite3.avant-v2` (et le dossier des vidéos n'est pas touché).
2. **Désactiver le service Node** et tout ce qui servait `/movies/` et `/series/` en libre :
   ```bash
   systemctl list-units --type=service | grep -i -E "node|cinema|react"
   sudo systemctl disable --now <ancien-service-node>.service
   sudo rm /etc/systemd/system/<ancien-service-node>.service && sudo systemctl daemon-reload
   ```
   Retirez l'ancien site nginx (`/etc/nginx/sites-enabled/<ancien>`) : les URL publiques `/movies/` et `/series/` disparaissent, les vidéos ne sont plus servies que via `/api/stream/...` signé.
3. Arrêtez l'ancien gunicorn/runserver s'il existe, puis suivez la section 1 (le code est dans `/opt/cinematech`). Copiez l'ancienne base : `sudo cp db.sqlite3.avant-v2 /var/lib/cinematech/db.sqlite3 && sudo chown cinematech: /var/lib/cinematech/db.sqlite3`.
4. `deploy.sh` fait une **sauvegarde automatique avant `migrate`** (dans `/var/backups/cinematech`). Les migrations nettoient les doublons, ajoutent les contraintes d'unicité et les colonnes TMDB.
5. Rattrapez les métadonnées :
   ```bash
   sudo -u cinematech .venv/bin/python manage.py sync_genres     # table des genres TMDB (ids)
   sudo -u cinematech .venv/bin/python manage.py scan_library    # retrouve tmdb_id, genres, durées, codecs, sous-titres
   ```
6. Comptes : les mots de passe existants restent valides ; l'API v2 utilise des jetons JWT (les anciennes sessions sont ignorées). Les profils existants sont conservés.

## 5. Avertissements `manage.py check --deploy`

Avec `DJANGO_HTTPS=true` et une vraie clé secrète, il ne reste que **`security.W004` (HSTS)** : volontaire, HSTS est désactivé par défaut (`DJANGO_HSTS_SECONDS=0`) car un site privé mal configuré en HTTPS deviendrait inaccessible pendant la durée du HSTS ; activez-le quand HTTPS fonctionne partout.

Sur un LAN en **HTTP simple** (`DJANGO_HTTPS=false`), s'ajoutent W008 (redirection SSL), W012 et W016 (cookies secure) : attendus tant que le site n'est pas servi en HTTPS ; les cookies ne servent qu'à l'admin Django (le front utilise des jetons JWT en en-tête), donc le risque est limité à un réseau privé. Passez à HTTPS via Tailscale pour tout supprimer.
