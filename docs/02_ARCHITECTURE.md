# Architecture

```mermaid
flowchart LR
  N[Navigateur<br>127.0.0.1:8323] --> S[Serveur Python FastAPI<br>opérations prédéfinies]
  S -->|docker exec| C
  T[Terminaux SQL*Plus / RMAN] -->|docker exec -it| C
  subgraph C[Conteneur RMAN_G4_V3 - Oracle XE 21c]
    I[(Instance XE<br>PDB XEPDB1)] --> D[Datafiles<br>tbs_rman01.dbf]
    I --> R[Redo logs]
    R --> A[Journaux archivés]
    M[RMAN] --> F[FRA 10 Go]
    D --> M
    A --> M
  end
```

| Partie | Dossier | Rôle |
|---|---|---|
| Interface | `frontend/` | React, TypeScript, Tailwind |
| Serveur | `backend/` | lit l'état réel, lance seulement des opérations listées |
| Laboratoire | `docker-compose.yml`, `scripts/` | base Oracle et scripts testés |

## Deux scénarios séparés
| | Entreprise | Pédagogique |
|---|---|---|
| Tablespace | `TBS_VENTES` (`ventes01.dbf`) | `TBS_RMAN` (`tbs_rman01.dbf`) |
| Propriétaire | `BOUTIQUE` | `RMAN_DEMO` |
| Règles de preuve | `backend/preuves_v3.py` | `backend/preuves.py` |
| Scripts | `scripts/v3/` | `scripts/sql`, `rman`, `bash` |

Le serveur refuse une action qui n'appartient pas au scénario actif. On ne change pas de scénario tant qu'un tablespace est hors ligne.

## Contrôles avant toute action du mode Entreprise
1. Le conteneur porte l'étiquette du projet `upf_rman_v3`.
2. Ses deux volumes sont `upf_rman_v3_oradata` et `upf_rman_v3_fra`.
3. L'identifiant de la base (DBID) est celui enregistré à l'installation.
4. Le fichier visé est `ventes01.dbf`, dans XEPDB1, avec seulement des objets de `BOUTIQUE`.

Si un point est faux, toutes les actions sont refusées.

## D'où viennent les preuves
| Preuve | Source |
|---|---|
| Session en cours | table `boutique.sessions` : son SCN de départ écarte les anciennes sauvegardes |
| Niveaux 0 et 1, ordre avec les lots | `v$backup_datafile`, SCN de chaque sauvegarde et de chaque lot |
| Sauvegardes relues | `v$backup_async_io` : pièce lue jusqu'au bout par un `VALIDATE` terminé |
| Journaux nécessaires et relus | `v$archived_log` (séquences sans trou) et `v$rman_output` |
| Fichier perdu | même numéro d'inode entre `ventes01.dbf` et `ventes01.PANNE` |
| Erreur Oracle | journal d'alerte (`ORA-1157 signalled during: ALTER TABLESPACE …`) |
| Données identiques | toutes les lignes de toutes les tables, avant et après, comparées par clé |

## Sécurité
- Accès local uniquement (127.0.0.1), mot de passe administrateur créé sur chaque ordinateur.
- Aucune commande libre : la liste des opérations est fixe.
- L'application ne touche qu'à son conteneur ; elle n'utilise pas le socket Docker côté navigateur.
- Une seule opération à la fois ; les opérations destructives demandent une confirmation.

## Limites
Oracle XE : 2 Go de RAM Oracle, 12 Go de données utilisateur. FRA : 10 Go. Si elle se remplit, l'interface refuse la sauvegarde complète.
La lecture passe par SQL*Plus dans le conteneur (le pilote Python Oracle était bloqué par Windows Smart App Control sur le PC de référence ; la protection n'a pas été contournée).
