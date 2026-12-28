# Installation

## Ce qu'il faut
| Élément | Minimum |
|---|---|
| Windows | 10 (22H2) ou 11, processeur x86-64 |
| RAM | 8 Go (fermer les gros programmes) |
| Disque libre | 40 Go sur C: |
| Docker Desktop | avec WSL 2 |
| Python | 3.11 ou plus (testé avec 3.12), coché « Add to PATH » |
| Internet | seulement pour la première installation (image Oracle : 3,75 Go à télécharger, environ 15 Go sur le disque) |

Node.js n'est pas nécessaire : l'interface est déjà construite.

## Méthode simple : tout au double-clic
1. **Docker Desktop** : [télécharger](https://www.docker.com/products/docker-desktop/), installer, redémarrer si demandé, ouvrir, attendre « Engine running ».
2. **Python 3.12** : [télécharger](https://www.python.org/downloads/), cocher **« Add python.exe to PATH »**, installer.
3. **Le projet** : télécharger le ZIP. Clic droit → **Propriétés** → cocher **Débloquer** → OK. Puis clic droit → **Extraire tout**.
4. Double-cliquer **`INSTALLER.bat`** et attendre « Installation terminée ».
5. Double-cliquer **`DEMARRER_APPLICATION.bat`**. Le navigateur s'ouvre.
6. Le mot de passe est dans le fichier `data\MOT_DE_PASSE_ADMIN.txt` du projet. Il est créé sur votre ordinateur, différent pour chacun.

## La même chose en commandes
Dans PowerShell, ouvert dans le dossier du projet :
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\CHECK_SYSTEM.ps1
.\INSTALL.ps1
.\START_RMAN.ps1
```
La première ligne autorise les scripts pour cette fenêtre seulement. Aucune protection de Windows n'est désactivée.

## Ce que fait INSTALL.ps1
1. Vérifie l'ordinateur.
2. Crée `.env` avec un mot de passe Oracle tiré au hasard sur **votre** ordinateur.
3. Installe le serveur Python dans un environnement isolé.
4. Vérifie l'interface Web.
5. Prépare les trois lots de ventes à partir du fichier officiel UCI fourni.
6. Télécharge l'image Oracle XE officielle et crée le conteneur `RMAN_G4_V3` et ses volumes.
7. Active ARCHIVELOG, règle la FRA à 20 Go, configure RMAN, fait les sauvegardes initiales.
8. Crée la boutique et charge le lot A (431 673 lignes).
9. Contrôle le résultat.

## Passer de la V3.0 à la V3.1
1. Fermer la V3.0 avec `ARRETER_APPLICATION.bat`. **Ne supprimer aucun volume Docker.**
2. Extraire le ZIP de la V3.1 dans un **nouveau dossier**. Garder l'ancien : c'est la version de secours.
3. Double-cliquer `INSTALLER.bat` dans le nouveau dossier, puis `DEMARRER_APPLICATION.bat`.

La base, les ventes et toutes les sauvegardes sont conservées : elles sont dans les volumes Docker, pas dans le dossier. La FRA passe de 10 à 20 Go si le disque a assez de place. Le mot de passe de l'interface est nouveau.

Terminer d'abord la démonstration en cours, puis ouvrir une **Nouvelle démonstration** : la V3.1 enregistre les états pendant qu'elle est ouverte.

**Une seule base Oracle à la fois.** Si une autre base (par exemple la V2.2) tourne et qu'il reste moins de 4 Go de mémoire, les scripts s'arrêtent sans rien modifier.

On peut le relancer sans danger : ce qui est fait est conservé.

**Durée mesurée** sur le PC de référence, dans un dossier neuf : 8 min 6 s, avec l'image Oracle déjà téléchargée. Ajoutez le temps de téléchargement, qui dépend de votre connexion (non mesuré).

Si un conteneur nommé `RMAN_G4_V3` existe déjà et ne vient pas de ce projet, l'installation s'arrête sans y toucher.
