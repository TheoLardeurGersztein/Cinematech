# Développer sous Windows avec les vrais médias (dual boot, lecture seule)

Sur la machine en dual boot, le disque NAS de 4 To (ext4, utilisé par le serveur Ubuntu sur
`/var/www/media`) est illisible pour Windows. Ces scripts le montent **en lecture seule** dans WSL2,
pour que le backend de développement Windows lise directement les films et les séries.

Windows et Ubuntu ne tournent jamais en même temps : il n'y a pas d'accès concurrent au disque.
Rien n'est à modifier côté Ubuntu.

## Protections

1. `wsl --mount ... --options ro,noload` : montage en lecture seule. `noload` empêche ext4 de rejouer
   son journal (avec `ro` seul, ext4 peut encore écrire sur le disque si Ubuntu s'est mal éteint).
2. `blockdev --setro` : le noyau Linux refuse toute écriture sur le périphérique lui-même.
3. Le script refuse de continuer si le disque est déjà monté en lecture-écriture.

Une écriture depuis Windows échoue avec « Média protégé en écriture ».

> **Ne jamais « initialiser » le disque de 4 To** si Windows ou la Gestion des disques le propose :
> cela écrirait une table de partitions et Ubuntu ne retrouverait plus les fichiers.

## Prérequis (une seule fois)

```powershell
wsl --install -d Ubuntu --no-launch   # PowerShell administrateur, puis redémarrer Windows
```

## Utilisation

Après chaque démarrage de Windows (une demande d'autorisation administrateur s'affiche) :

```powershell
powershell -ExecutionPolicy Bypass -File deploy\windows\nas-mount.ps1
```

Le script peut être relancé sans risque : si le disque est déjà monté, il vérifie seulement la
lecture seule. Le montage survit à l'arrêt automatique d'Ubuntu, mais pas à `wsl --shutdown` ni à un
redémarrage de Windows.

Chemins côté Windows :

- `\\wsl.localhost\Ubuntu\mnt\wsl\cinematech-nas\movies`
- `\\wsl.localhost\Ubuntu\mnt\wsl\cinematech-nas\series`

Pour détacher le disque (facultatif, Windows le fait à l'arrêt) :

```powershell
powershell -ExecutionPolicy Bypass -File deploy\windows\nas-unmount.ps1
```

## Configuration du backend (`backend/.env`)

```ini
MEDIA_MOVIES_DIR=//wsl.localhost/Ubuntu/mnt/wsl/cinematech-nas/movies
MEDIA_SERIES_DIR=//wsl.localhost/Ubuntu/mnt/wsl/cinematech-nas/series
# Base séparée pour ne pas mélanger avec la démo (ignorée par git)
DATABASE_PATH=C:/Users/<vous>/.../backend/db.nas.sqlite3
TMDB_READ_TOKEN=<votre jeton TMDB>
```

Puis, depuis `backend/` :

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py scan_library --dry-run   # aperçu, n'écrit rien
.\.venv\Scripts\python.exe manage.py scan_library
```

Le scan ne fait que lire les fichiers ; les sous-titres convertis vont dans `SUBTITLES_CACHE_DIR`
(sur le disque Windows). Pour revenir aux médias de démo, videz `MEDIA_*_DIR` et `DATABASE_PATH`.

Débit mesuré à travers WSL : environ 150 Mo/s, largement assez pour le streaming et ffprobe.
