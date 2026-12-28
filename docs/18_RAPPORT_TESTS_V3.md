# Rapport de tests, version 3.0

> **Tests de la V3.1 :** [supervision en direct](19_SUPERVISION_DIRECT.md#tests-réels-du-28-décembre-2026).

Tests exécutés le 27 décembre 2026 sur **un seul ordinateur** : Windows 11, 15 Go de RAM. Aucun autre PC n'a été testé.

## Conditions
Le projet a été extrait d'un ZIP dans un dossier neuf, avec des espaces dans le chemin, puis installé dans un laboratoire séparé (conteneur, volumes et ports différents).

## Tests isolés, sans Oracle
| Test | Contenu | Résultat |
|---|---|---|
| `test_preuves.py` | règles du mode pédagogique | 34 sur 34 |
| `test_preuves_v3.py` | règles du mode Entreprise : preuve absente, ancienne session, journal manquant, ordre RESTORE/RECOVER | 33 sur 33 |
| `test_donnees.py` | 541 909 lignes, trois lots, anomalies conservées, préparation relancée à l'identique | 14 sur 14 |
| `test_devise.py` | conversion en dirhams, un seul arrondi, même taux partout | 11 sur 11 |

## Tests réels, avec Oracle, un navigateur et de vraies commandes
| Test | Résultat |
|---|---|
| Mode Entreprise (`test_entreprise.py`) | **97 sur 97** |
| Mode pédagogique complet (`test_complet.py`, séries A à G) | **259 sur 259** |
| Commandes tapées dans les fenêtres SQL*Plus et RMAN (`test_terminaux_v3.py`) | 7 sur 7 |
| Sans réseau (`test_hors_ligne.py`) : 11 pages, montants en MAD, PDF, une sauvegarde RMAN | réussi, aucune requête externe |
| Installation dans un dossier neuf, image Oracle déjà téléchargée | 8 min 6 s |
| `DEMARRER_APPLICATION.bat`, `ARRETER_APPLICATION.bat`, lancés par la même action Windows qu'un double-clic | réussi, 8 s et 23 s |

### Essai comme un visiteur
Le ZIP de la release publique a été téléchargé sans compte GitHub, extrait dans un dossier neuf, puis installé en suivant le README.

| Étape du README | Résultat |
|---|---|
| ZIP téléchargé, identique à l'original (SHA-256) | oui |
| `INSTALLER.bat`, lancé par la même action Windows qu'un double-clic | réussi en 8 min 3 s |
| `DEMARRER_APPLICATION.bat` | interface ouverte en 6 s, mot de passe créé |
| Tests isolés, puis mode Entreprise complet sur cette installation | 92 sur 92, puis 97 sur 97 |

Deux différences avec un vrai visiteur : c'est le même PC, avec Docker, Python et l'image Oracle déjà installés, et les noms et ports ont été changés dans `.env.example`, car d'autres laboratoires existaient déjà.

### Détail du mode Entreprise
| Série | Vérifications | Contenu |
|---|---|---|
| Web | 42 | 14 étapes au bouton, « Indisponible » pendant la panne, avant/après, PDF, montants en MAD, affichage à 1280×720, 1366×768 et 1920×1080 dans les deux thèmes |
| Mixte | 28 | terminal et Web mélangés, aucune double exécution, étapes sautées « À confirmer », donnée modifiée à nombre de lignes constant |
| Robustesse | 26 | chargement coupé en plein milieu puis relancé sans doublon, serveur arrêté pendant la panne, scénarios jamais mélangés |
| Contrôle global | 1 | aucune ressource Internet, aucune erreur JavaScript |

Les 541 909 lignes lues dans Oracle après la reprise sont identiques, octet pour octet, à celles du classeur officiel.

## Répétitions chronométrées
Quatorze étapes lancées l'une après l'autre par l'application. C'est le temps de la **machine seule**, sans parler.

| Répétition | Durée | Ventes indisponibles | RESTORE | RECOVER | Zone de sauvegarde avant | après |
|---|---|---|---|---|---|---|
| 1 | 1 min 21 s | 22 s | 3 s | 2 s | 4150 Mo | 4352 Mo |
| 2 | 1 min 18 s | 20 s | 1 s | 1 s | 4352 Mo | 4553 Mo |

Une répétition ajoute environ **202 Mo** à la zone de sauvegarde, limitée à 10 Go dans la V3.0 et à 20 Go dans la V3.1. Après une installation neuve, il y a donc la place pour plusieurs dizaines de répétitions. Aucune sauvegarde n'est supprimée automatiquement. L'application refuse une nouvelle sauvegarde s'il reste moins de 600 Mo.

## Défauts trouvés et corrigés pendant ces tests
- Juste après un changement de mode, les deux scénarios pouvaient être mélangés un instant.
- La facture témoin restait « pas encore enregistrée » quelques secondes après l'étape 5.
- Les grands montants en dirhams touchaient le bord des cartes.
- Au terminal, l'étape 6 affichait toutes les lignes au lieu d'un résumé.

## Pas testé
- Un autre ordinateur, Windows 10, un vidéoprojecteur.
- Le téléchargement complet de l'image Oracle (3,75 Go) : seul son accès sans compte a été vérifié.
- La durée devant une classe, avec les explications. Le guide propose environ 11 minutes : il faut répéter.

## Relancer les tests
```powershell
backend\.venv\Scripts\python.exe -m pip install playwright
backend\.venv\Scripts\python.exe tests\test_preuves_v3.py
backend\.venv\Scripts\python.exe tests\test_entreprise.py web mixte robuste
```
Microsoft Edge est utilisé. Les tests ajoutent des sauvegardes.
