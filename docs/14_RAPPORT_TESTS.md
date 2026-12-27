# Rapport de tests

Tous les tests ont été exécutés sur **un seul ordinateur** (Windows 11, 15 Go de RAM), les 26 et 27 décembre 2026. Aucun autre PC n'a été testé.

## Installation dans une copie isolée
Dossier neuf, chemin avec des espaces, conteneur, volumes et ports séparés du laboratoire d'origine.

| Vérification | Résultat |
|---|---|
| `CHECK_SYSTEM.ps1` | réussi |
| `INSTALL.ps1` (image Oracle déjà présente) | réussi en 7 min 16 s |
| `INSTALL.ps1` relancé | réussi en 11 s, rien recréé, `.env` inchangé |
| Conteneur du même nom appartenant à un autre projet | refus, rien modifié |
| `START_RMAN.ps1` | réussi en 16 s |
| `RESET_LAB.ps1` | refus sans « OUI », puis remise à zéro |
| `STOP_RMAN.ps1` | arrêt propre en 12 s, données conservées |
| `DEMARRER_APPLICATION.bat`, `ARRETER_APPLICATION.bat` | lancés par la même action Windows qu'un double-clic : démarrage en 19 s, arrêt en 45 s |
| `OUVRIR_SQLPLUS.bat`, `OUVRIR_RMAN.bat` | commandes tapées dans un vrai pseudo-terminal |
| SQL*Plus et RMAN interactifs (`tests/test_terminaux.py`) | réussi |
| Sans réseau (`tests/test_hors_ligne.py`) : 7 pages et une sauvegarde RMAN | réussi, aucune requête externe |

## Tests automatiques, version 2.2 (27/12/2026)
| Test | Portable (ce dépôt) | Originale |
|---|---|---|
| Règles de validation, sans Oracle (`tests/test_preuves.py`) | 34 sur 34 | 34 sur 34 |
| Suite réelle complète, séries A à G | **259 sur 259** | **255 sur 255**, sans la grande sauvegarde complète |
| Après le retrait des noms de l'interface, séries C et E | 96 sur 96 | 96 sur 96 |

Les séries A, B, D, F et G n'ont pas été relancées après le retrait des noms, qui touche seulement un texte du mode apprentissage. Les règles sans Oracle ne changent pas non plus.
Sur l'originale, la grande sauvegarde complète (environ 600 Mo) n'a pas été relancée, pour ne pas remplir sa zone de sauvegarde. Elle a réussi sur la version portable, qui a le même code.

| Série | Contenu | Vérifications (portable) |
|---|---|---|
| A | démonstration entière par le Web | 39 |
| B | démonstration entière au terminal, l'interface observe | 23 |
| C | mélange Web et terminal, synchronisation, toutes les sauvegardes | 31 |
| D | sécurité, erreurs, arrêt et reprise | 18 |
| E | interface V2, aucun nom de membre affiché | 63 |
| F | affichage à 1280×720, 1366×768, 1920×1080 dans les deux thèmes, sessions | 45 |
| G | audit : étapes sur preuve, étapes « À confirmer », données modifiées, chronomètre, ancien `.PANNE` | 36 |
| Contrôles globaux | aucune ressource Internet, aucune erreur JavaScript | 4 |

Les six clients ont été récupérés à l'identique dans les séries A, B, C, F et G.

## Défauts trouvés et corrigés
Par l'audit de la V2.1 (chaque cas a d'abord été reproduit) :
- Les étapes 10, 12 et 13 étaient validées sans preuve.
- Une récupération pouvait être annoncée réussie sans panne réelle, ou rester verte après un changement des données.
- La durée affichée comptait 15 secondes de trop.
- L'étape 10 annonçait la relecture des deux niveaux, mais seul le niveau 0 était relu.

Avant l'audit :
- Le contrôle « ce conteneur est-il au projet ? » ne marchait pas sous PowerShell 5.1.
- Oracle était coupé après 10 secondes à l'arrêt ; le délai est maintenant de 2 minutes.
- Un ancien résultat pouvait apparaître dans une nouvelle démonstration.
- La touche Échap ne quittait pas la présentation en plein écran.

## Pas testé
- Un autre ordinateur, Windows 10, un processeur ARM.
- Le téléchargement complet de l'image (3,75 Go) : seul l'accès sans compte a été vérifié.
- Un vidéoprojecteur et la frappe par une personne.

## Relancer
```powershell
backend\.venv\Scripts\python.exe -m pip install playwright
backend\.venv\Scripts\python.exe tests\test_preuves.py
backend\.venv\Scripts\python.exe tests\test_complet.py a b c d e f g
```
Les séries recréent les objets de démonstration et ajoutent environ 1 Go de sauvegardes. Elles utilisent Microsoft Edge.
