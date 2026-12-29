![RMAN Control Center](docs/images/banniere.svg)

# Sauvegarde et restauration Oracle avec RMAN

![Oracle 21c XE, Docker Compose, Python FastAPI, React TypeScript, Tailwind CSS, données CC BY 4.0](docs/images/badges.svg)

**UPF · Groupe 4 · Atelier 1** — version 3.1

> **Une facture validée après la dernière sauvegarde peut-elle être retrouvée si le fichier des ventes est perdu ?**

Ce projet répond avec 541 909 lignes de ventes réelles, une vraie panne, un vrai `RESTORE`, un vrai `RECOVER` et une comparaison ligne par ligne. Tout tourne sur votre ordinateur, gratuitement, dans un laboratoire Docker isolé.

## Livrables du projet

[![Vidéo de démonstration (2 min 36 s) : cliquer pour la télécharger](livrables/video/miniature.jpg)](https://github.com/mohammedazzouzi1/UPF-RMAN-Control-Center/releases/download/livrables-v3.1/DEMONSTRATION_RMAN_V3.1_FULL_HD.mp4)

| Je veux | Lien |
|---|---|
| **Télécharger le projet complet** (tous les documents, la vidéo et le projet, environ 126 Mo) | **[ZIP complet](https://github.com/mohammedazzouzi1/UPF-RMAN-Control-Center/releases/download/livrables-v3.1/ATELIER_1_RMAN_GROUPE_4_UPF.zip)** |
| **Regarder la vidéo de démonstration** (avec voix, 46 Mo, à ouvrir après téléchargement) | [Vidéo Full HD](https://github.com/mohammedazzouzi1/UPF-RMAN-Control-Center/releases/download/livrables-v3.1/DEMONSTRATION_RMAN_V3.1_FULL_HD.mp4) |
| Consulter le rapport | [Rapport du projet](livrables/rapport/01_RAPPORT_PROJET.pdf) |
| Télécharger la présentation | [PowerPoint](https://github.com/mohammedazzouzi1/UPF-RMAN-Control-Center/releases/download/livrables-v3.1/PRESENTATION_RMAN_V3.1_GROUPE_4.pptx) · [PDF](livrables/presentation/PRESENTATION_RMAN_V3.1_GROUPE_4.pdf) |
| Consulter l'atelier étudiant | [Atelier étudiant](livrables/atelier/06_ATELIER_ETUDIANT.pdf) |
| Accéder aux guides | [Installation](livrables/guides/04_GUIDE_INSTALLATION.pdf) · [Utilisation](livrables/guides/05_GUIDE_UTILISATION.pdf) · [Commandes et requêtes](livrables/guides/07_COMMANDES_ET_REQUETES.pdf) |
| Voir les résultats et preuves | [Résultats des tests et de la récupération](livrables/resultats/) |
| Voir les captures de l'application | [Captures](screenshots/) |
| Accéder aux données originales UCI | [Online Retail (UCI)](https://archive.ics.uci.edu/dataset/352/online+retail) · [Sources et références](livrables/sources/09_SOURCES_ET_LIENS.pdf) |

Vue d'ensemble : [à lire en premier](livrables/00_LIRE_EN_PREMIER.pdf).

## Membres du groupe

- AZZOUZI Mohammed
- KAHHAK Abdelaziz
- EL HAMDAOUI Reda
- NOUR EL IDRISSI Houssam
- JADBAN Abdallah

**[Projet seul à installer (ZIP)](../../releases/latest/download/UPF-RMAN-Control-Center_V3.1.zip)** · [Installer](#installer-en-6-étapes) · [Démonstration](#faire-la-démonstration) · [Documentation](#documentation) · [Problèmes](#en-cas-de-problème)

| Boutique, montants en dirhams | Pendant la panne |
|---|---|
| ![Boutique](screenshots/entreprise/01_boutique_clair.png) | ![Panne](screenshots/entreprise/05_panne_boutique_sombre.png) |
| **Reprise après incident** | **Avant / après, en présentation** |
| ![Reprise](screenshots/entreprise/02_reprise_clair.png) | ![Avant après](screenshots/supervision/15_bilan_final.png) |

## Nouveau en V3.1
- La vue **Avant / après** du mode Présentation suit SQL*Plus, RMAN et PowerShell en direct, sans clic.
- Elle garde l'état des données au **niveau 0**, au **niveau 1** et **après RECOVER**. On voit ce que seuls les journaux redo peuvent ramener.
- Un journal montre chaque opération, avec son heure, sa commande et une explication simple.
- L'heure affichée est celle du PC. La zone de sauvegarde passe à 20 Go.

| Lot C, dans aucune sauvegarde | Pendant la récupération |
|---|---|
| ![Lot C](screenshots/supervision/05_lot_C.png) | ![RECOVER](screenshots/supervision/12_recover.png) |

Détail : [supervision en direct](docs/19_SUPERVISION_DIRECT.md). Vous avez déjà la V3.0 ? [Passer à la V3.1](docs/01_INSTALLATION.md#passer-de-la-v30-à-la-v31) sans perdre vos sauvegardes.

## Deux modes
| Mode | Contenu | Pour |
|---|---|---|
| **Entreprise** | boutique en ligne, 25 900 factures réelles, [14 étapes](docs/15_DEMONSTRATION_ENTREPRISE.md), avant/après, rapport PDF | la démonstration |
| **Pédagogique** | six clients fictifs, [16 étapes](docs/06_DEMONSTRATION_COMPLETE.md) | apprendre RMAN pas à pas |

Les deux modes sont séparés : une action de l'un est refusée dans l'autre. Chaque étape se fait au bouton, au terminal, ou en mélangeant les deux. Une étape devient verte seulement si l'application trouve une **preuve dans Oracle** ; sinon elle reste « À confirmer », avec la raison.

## Installer en 6 étapes
Il faut Windows 10 (22H2) ou 11, un processeur x86-64, **8 Go de RAM au minimum** (16 Go conseillés), **40 Go libres** sur C: et Internet pour la première installation.

1. **Docker Desktop** : [télécharger](https://www.docker.com/products/docker-desktop/), installer, redémarrer si demandé, puis l'ouvrir et attendre **« Engine running »**.
2. **Python 3.12** : [télécharger](https://www.python.org/downloads/) et installer en cochant **« Add python.exe to PATH »**.
3. **Le projet** : [télécharger le ZIP](../../releases/latest/download/UPF-RMAN-Control-Center_V3.1.zip). Clic droit → **Propriétés** → cocher **Débloquer** → OK. Puis clic droit → **Extraire tout**.
4. Ouvrir le dossier `UPF-RMAN-Control-Center`, double-cliquer **`INSTALLER.bat`** et attendre **« Installation terminée »**.
5. Double-cliquer **`DEMARRER_APPLICATION.bat`**. Le navigateur s'ouvre sur `http://127.0.0.1:8323`.
6. Se connecter avec le mot de passe écrit dans `data\MOT_DE_PASSE_ADMIN.txt`. Il est créé sur votre ordinateur, différent pour chacun.

**Durée :** environ 8 minutes sur le PC de référence, plus le téléchargement de l'image Oracle officielle (3,75 Go), qui dépend de votre connexion. L'installation peut être relancée sans danger : ce qui est fait est conservé.

<details><summary>La même chose en commandes (avec Git)</summary>

Copier l'adresse du dépôt avec le bouton vert **Code**, puis dans PowerShell :

```powershell
git clone ADRESSE_DU_DEPOT
cd UPF-RMAN-Control-Center
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\CHECK_SYSTEM.ps1
.\INSTALL.ps1
.\START_RMAN.ps1
```
`Set-ExecutionPolicy -Scope Process` autorise les scripts pour cette fenêtre seulement. Aucune protection de Windows n'est désactivée.
</details>

## Tous les jours
| Action | Double-clic | Commande |
|---|---|---|
| Démarrer | `DEMARRER_APPLICATION.bat` | `.\START_RMAN.ps1` |
| Arrêter (données conservées) | `ARRETER_APPLICATION.bat` | `.\STOP_RMAN.ps1` |
| Nouvelle démonstration | bouton dans l'application | `.\RESET_LAB.ps1` |
| Fenêtre SQL*Plus | `OUVRIR_SQLPLUS.bat` | |
| Fenêtre RMAN | `OUVRIR_RMAN.bat` | |

## Faire la démonstration
**Avant la panne**
```mermaid
flowchart LR
  A[Lot A<br>jusqu'à octobre] --> N0[Niveau 0] --> B[Lot B<br>novembre] --> N1[Niveau 1] --> C[Lot C<br>facture 581587]
```
**Après la panne**
```mermaid
flowchart LR
  P[Fichier perdu] --> R[RESTORE<br>niveau 0] --> V[RECOVER<br>niveau 1 + journaux] --> O[ONLINE] --> K[Comparer<br>541 909 lignes]
```

1. **Nouvelle démonstration**, puis bouton **Présentation**. Touches ← → pour les étapes, **1 2 3** pour les vues, **Échap** pour quitter.
2. Suivre les [14 étapes](docs/15_DEMONSTRATION_ENTREPRISE.md) : commandes, explications, phrases à dire et darija.
3. Télécharger le **rapport PDF** à la fin. [Exemple réel](docs/exemples/rapport_reprise.pdf).

| Ventes | Où elles sont au moment de la panne | Ce qui les ramène |
|---|---|---|
| Lot A | sauvegarde de niveau 0 | `RESTORE` |
| Lot B | sauvegarde de niveau 1 | `RECOVER` applique le niveau 1 |
| Lot C, dont la facture 581587 | **dans aucune sauvegarde**, seulement dans les journaux redo | `RECOVER` rejoue les journaux |

Avec de vrais terminaux :

| RECOVER | Comparaison de toutes les lignes |
|---|---|
| ![RECOVER](screenshots/terminal_v3/12_recover.png) | ![Comparaison](screenshots/terminal_v3/14_comparer.png) |

## Architecture
```mermaid
flowchart LR
  N[Navigateur] --> S[Serveur FastAPI<br>127.0.0.1]
  S -->|docker exec| O[(Oracle XE 21c<br>XEPDB1)]
  T[SQL*Plus / RMAN] --> O
  O --> R[Redo] --> A[Archives]
  O --> D[Datafiles]
  D --> M[RMAN] --> F[FRA 20 Go]
  A --> M
```
L'application écoute seulement sur votre ordinateur. Elle n'exécute que des opérations prévues, vérifie que le conteneur, les volumes et la base sont bien les siens, et demande une confirmation avant toute action risquée. Détail : [architecture et preuves](docs/02_ARCHITECTURE.md).

```text
backend/       serveur Python et règles de preuve      frontend/   interface React, déjà construite
scripts/       SQL, RMAN, Bash et PowerShell           donnees/    source officielle UCI et préparation
docs/          documentation en français et darija     guides/     cinq parties à apprendre
screenshots/   captures réelles                        tests/      tests automatiques
```

## Documentation
| Commencer | Comprendre | Présenter |
|---|---|---|
| [Installation](docs/01_INSTALLATION.md) | [Architecture](docs/02_ARCHITECTURE.md) | **[14 étapes Entreprise](docs/15_DEMONSTRATION_ENTREPRISE.md)** |
| [Guide de l'interface](docs/03_GUIDE_INTERFACE.md) | [Simulation de panne](docs/07_SIMULATION_PANNE.md) | **[16 étapes pédagogiques](docs/06_DEMONSTRATION_COMPLETE.md)** |
| [Commandes SQL*Plus](docs/04_COMMANDES_SQLPLUS.md) | [RESTORE et RECOVER](docs/08_RESTORE_RECOVER.md) | [Questions du professeur](docs/10_QUESTIONS_PROFESSEUR.md) |
| [Commandes RMAN](docs/05_COMMANDES_RMAN.md) | [Les données](docs/16_DONNEES.md) | [Questions Entreprise](docs/17_QUESTIONS_ENTREPRISE.md) |
| [Erreurs et solutions](docs/09_ERREURS_SOLUTIONS.md) | [Guide en darija](docs/13_GUIDE_DARIJA.md) | [Les cinq parties](docs/11_PARTIES.md) |
| [GitHub pour débutants](docs/12_GUIDE_GITHUB.md) | [Tests V3](docs/18_RAPPORT_TESTS_V3.md) | [Tests du mode pédagogique](docs/14_RAPPORT_TESTS.md) |
| **[Supervision en direct](docs/19_SUPERVISION_DIRECT.md)** | | |

## En cas de problème
| Problème | Solution |
|---|---|
| Moteur Docker arrêté | ouvrir Docker Desktop, attendre « Engine running », relancer |
| « Python absent » | réinstaller Python en cochant « Add python.exe to PATH » |
| Windows affiche un avertissement au double-clic | refaire l'étape 3 : **Débloquer** le ZIP avant de l'extraire |
| Port déjà utilisé | changer `ORACLE_PORT` ou `APP_PORT` dans le fichier `.env` |
| « Une autre base Oracle tourne déjà » | arrêter l'autre base, ou libérer 4 Go de mémoire |

Plus de cas : [erreurs et solutions](docs/09_ERREURS_SOLUTIONS.md). Ne lancez jamais `docker compose down -v` : la base et les sauvegardes seraient effacées.

## Tests
| Test | Résultat |
|---|---|
| **V3.1 :** supervision en direct, au terminal, aux boutons, en mélangeant les deux, et pendant le démarrage | 124 sur 124 |
| Mode Entreprise, vraie base et vrai navigateur | 99 sur 99 (V3.1) |
| Mode pédagogique, vraie base et vrai navigateur | 273 sur 273 (V3.1) |
| Règles, données et conversion, sans Oracle | 150 sur 150 |
| Lignes identiques après la panne et la reprise | 541 909 sur 541 909 |
| Parcours complet des 14 étapes, machine seule | 1 min 21 s et 1 min 18 s |
| Sans Internet après l'installation | réussi |

Exécutés sur un seul PC. Détail et limites : [rapport de tests V3](docs/18_RAPPORT_TESTS_V3.md).

## Limites connues
- Testé sur un seul ordinateur (Windows 11).
- Oracle XE est l'édition gratuite, avec ses limites. La zone de sauvegarde est fixée à 20 Go.
- Les ventes datent de 2010-2011. Les montants en dirhams sont un équivalent au cours du 24/12/2026, pas la valeur de l'époque.

## Licences et sources
- **Données :** D. Chen (2015), *Online Retail*, UCI Machine Learning Repository, [DOI 10.24432/C5BW33](https://doi.org/10.24432/C5BW33), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Attribution et transformations](donnees/LICENCE_DONNEES.md).
- **Taux :** 1 GBP = 13,16 MAD, [Bank Al-Maghrib](https://www.bkam.ma/Marches/Principaux-indicateurs/Marche-des-changes/Cours-de-change/Cours-de-reference), cours de référence du 24/12/2026. Oracle garde les montants d'origine en GBP.
- **Oracle Database XE :** l'image officielle est téléchargée chez Oracle, sous ses propres conditions. Elle n'est pas dans ce dépôt.
- **Composants de l'interface :** [licences](frontend/LICENCES_TIERS.txt).
- **Code du projet :** travail universitaire du Groupe 4. Aucune licence libre n'a encore été choisie.
