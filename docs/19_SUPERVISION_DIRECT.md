# Supervision en direct (V3.1)

**Où :** bouton **Présentation**, puis **Avant / après** (touche 2). La page suit SQL*Plus, RMAN et PowerShell toute seule. Il n'y a rien à actualiser.

## Le tableau des états successifs
| Colonne | Ce qu'elle montre | Origine |
|---|---|---|
| Avant la panne | la référence figée à l'étape 6 | historique, avec l'heure |
| Niveau 0 | la boutique au moment du niveau 0 | historique, avec l'heure |
| Niveau 0 + niveau 1 | la boutique au moment du niveau 1 | historique, avec l'heure |
| Lot C, redo seulement | ce qui n'est dans aucune sauvegarde : avant la panne moins niveau 1 | calculé avec les deux colonnes |
| En direct | ce qu'Oracle donne maintenant | lecture réelle, seulement si `TBS_VENTES` est ONLINE |
| Après RECOVER | les valeurs relues par la comparaison finale | étape 14 |
| Différence finale | lignes modifiées, manquantes et ajoutées | étape 14, jamais avant |

Dans notre scénario : 431 673 lignes, puis 516 384, puis 541 909. Les 25 525 lignes et 1 015 factures du lot C reviennent seulement grâce aux journaux redo.

**Couleurs du lot C.** Orange : reste à récupérer ou à vérifier. Rouge : indisponible. Vert : récupéré **et** vérifié par la comparaison finale.

## D'où viennent les chiffres de chaque sauvegarde ?
Juste après une sauvegarde, le serveur lit une fois la boutique **telle qu'elle était au SCN de cette sauvegarde** :

```sql
SELECT COUNT(*) FROM boutique.lignes AS OF SCN <scn de la sauvegarde>;
```

- C'est une lecture historique d'Oracle (Flashback Query). Elle ne modifie rien.
- Le résultat est gardé dans `data/etats_v3.json`. Il reste visible après la récupération et après un redémarrage.
- Si Oracle n'a plus cet historique, le serveur compte seulement les lots validés avant ce SCN. La méthode utilisée est notée dans le fichier.
- Tablespace hors ligne : **aucune lecture n'est lancée**.

## D'où viennent les opérations ?
| Information | Source réelle |
|---|---|
| Opération RMAN en cours | `v$rman_status` |
| Pourcentage | `v$backup_async_io` ou `v$session_longops`. Sans mesure : barre sans pourcentage |
| Lot en cours de chargement | `v$transaction` |
| Heure exacte des commandes `ALTER`, niveau 1 appliqué, journaux rejoués | journal d'alerte d'Oracle |
| Fichier présent ou absent | disque du conteneur |
| Table en cours de comparaison | processus du conteneur |

Une seule connexion SQL*Plus et un seul bash restent ouverts. La sonde lit chaque seconde. Si une lecture dure plus de 0,45 s, elle passe à toutes les 2 secondes.

La validation des 14 étapes n'a pas changé : les règles restent dans `backend/preuves_v3.py`.

## L'heure affichée
L'image Oracle date de 2021. Pour elle, Casablanca est encore à GMT+1. Le Maroc est revenu à GMT le 20 septembre 2026 : Oracle a donc une heure de plus que Windows.

- L'application mesure l'écart et affiche partout **l'heure du PC**. L'écart est rappelé en haut à droite.
- L'horloge d'Oracle, la base et les fichiers de preuve ne sont **pas** modifiés.
- Les dates des factures ne sont pas converties : ce sont des données.
- Dans un terminal, `SYSDATE` donne toujours l'heure d'Oracle.

## Questions possibles
- **« Pourquoi le niveau 1 affiche 516 384 lignes, alors qu'il est petit ? »** Le niveau 1 contient seulement les blocs changés. Le nombre montre l'état obtenu avec niveau 0 + niveau 1.
- **« Pourquoi En direct est vide pendant la récupération ? »** Le tablespace est hors ligne. Nous ne montrons pas de valeur que nous ne pouvons pas lire.
- **« Pourquoi le lot C est encore orange après RECOVER ? »** RECOVER a fini, mais la preuve arrive seulement avec la comparaison de toutes les lignes.

## Limites
- Une commande SQL*Plus refusée sans effet (par exemple un lot chargé deux fois) n'est pas dans le journal : Oracle n'en garde pas de trace.
- La V3.1 doit être ouverte **avant** le début de la démonstration. Ouverte au milieu d'une panne, elle montre l'état d'Oracle, mais pas l'historique de cette session.

## Tests réels du 28 décembre 2026
Un seul ordinateur, de vraies commandes et un vrai navigateur. Le laboratoire a été **installé depuis le ZIP**, dans un dossier neuf, avec d'autres noms et d'autres ports.

| Série | Contenu | Résultat |
|---|---|---|
| `INSTALLER.bat` depuis le ZIP | installation complète, image Oracle déjà téléchargée | réussi en 9 min 22 s, FRA de 20 Go |
| `test_direct.py`, `test_devise.py`, `test_preuves.py`, `test_preuves_v3.py`, `test_donnees.py` | règles, données et conversion, sans Oracle | 135 sur 135 |
| `test_noms.py` | aucun nom inconnu dans le code du serveur | 15 fichiers sur 15 |
| `test_supervision.py terminal` | 14 étapes tapées dans SQL*Plus, RMAN et PowerShell | 37 sur 37 |
| `test_supervision.py web` | 14 étapes avec les boutons | 43 sur 43 |
| `test_supervision.py mixte` | terminal et boutons, page actualisée pendant la panne, serveur arrêté pendant RECOVER, une ligne modifiée | 37 sur 37 |
| `test_supervision.py demarrage` | page ouverte pendant le démarrage du serveur, dans les trois vues | 7 sur 7 |
| `test_entreprise.py web`, `mixte`, `robuste` | mode Entreprise, 3 tailles d'écran, 2 thèmes, rapport PDF | 43, 29 et 27 : tout est réussi |
| `test_complet.py` | mode pédagogique complet, séries a à g | 273 sur 273 |

Retard d'affichage après la fin d'une commande : 0,9 s en moyenne, 3,6 s au maximum. Durée d'une lecture de la sonde : environ 40 ms.

### Défauts trouvés et corrigés pendant ces tests
- **Page vide après un redémarrage du serveur.** La page ouverte avant la première lecture d'Oracle prenait la liste de 16 étapes au lieu de 14. Corrigé, et une erreur d'affichage ne laisse plus jamais un écran vide.
- **Rapport PDF en erreur** après l'ajout de l'heure du PC : un import manquait. Corrigé, avec un test de plus.

Pas testé : un autre ordinateur, Windows 10 et un vidéoprojecteur.
