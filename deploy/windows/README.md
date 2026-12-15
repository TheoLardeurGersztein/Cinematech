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

## Lancer le backend sur les vrais médias : `dev-nas.ps1`

`backend/.env` garde les médias de démo : les tests, la config de lancement par défaut et les
sessions de Claude ne touchent jamais le NAS. Pour tes tests sur les vrais médias, `dev-nas.ps1`
monte le disque si besoin, puis lance `manage.py` avec, **pour ce processus seulement**, les chemins
du NAS et une base séparée `backend/db.nas.sqlite3` (ignorée par git, créée au premier lancement).

Il faut `TMDB_READ_TOKEN` dans `backend/.env` pour le scan.

```powershell
powershell -ExecutionPolicy Bypass -File deploy\windows\dev-nas.ps1 scan_library --dry-run   # aperçu, n'écrit rien
powershell -ExecutionPolicy Bypass -File deploy\windows\dev-nas.ps1 scan_library
powershell -ExecutionPolicy Bypass -File deploy\windows\dev-nas.ps1                           # runserver sur :8000
```

Le frontend se lance comme d'habitude (`npm.cmd run dev` dans `frontend/`) et parle au backend sur
le port 8000.

## Claude n'a pas accès au NAS

Un hook Claude Code de ton profil (`~/.claude/hooks/nas-guard.js`, déclaré dans
`~/.claude/settings.json`) bloque tout appel d'outil de Claude qui vise le disque : commandes `wsl`,
chemins `\\wsl.localhost\...` ou `/mnt/wsl/...`, ces scripts, `db.nas.sqlite3`. C'est un garde-fou
sur les outils de Claude, pas une protection du système : toi, tu gardes un accès complet.

Le scan ne fait que lire les fichiers ; les sous-titres convertis vont dans `SUBTITLES_CACHE_DIR`
(sur le disque Windows).

Débit mesuré à travers WSL : environ 150 Mo/s, largement assez pour le streaming et ffprobe.
