# Partie 1 — Contexte, architecture Oracle et préparation

Étapes 1 à 4 du mode pédagogique. Le groupe choisit librement qui présente cette partie.

## Notions à maîtriser
instance et base, CDB/PDB, datafile, tablespace, redo log, ARCHIVELOG.

## Manipulations et commandes
### Étape 1 — Vérifier le point de départ (SQL)
```text
SELECT name, log_mode, open_mode FROM v$database;
SHOW PARAMETER db_recovery_file_dest
SELECT COUNT(*) AS objets_demo FROM cdb_users WHERE username = 'RMAN_DEMO';
```
Prouver que la base est prête et qu'il n'y a pas d'ancien objet de démonstration.

- **À dire :** « La base est en mode ARCHIVELOG et la zone de récupération est configurée. »
- **Darija :** Kan-t2ekkdou belli l-base f ARCHIVELOG w ma kayn walou qdim.

### Étape 2 — Créer le tablespace de démonstration (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
CREATE TABLESPACE tbs_rman DATAFILE '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf' SIZE 20M;
```
Isoler nos données dans un seul fichier : la panne ne touchera que lui.

- **À dire :** « Je crée un tablespace réservé à la démonstration. »
- **Darija :** Sawbna blassa khassa b les données dyalna, f fichier wa7ed.

### Étape 3 — Créer l'utilisateur RMAN_DEMO (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
CREATE USER rman_demo NO AUTHENTICATION DEFAULT TABLESPACE tbs_rman QUOTA UNLIMITED ON tbs_rman;
```
Avoir un propriétaire pour la table, sans mot de passe à gérer.

- **À dire :** « Le compte possède la table mais ne permet aucune connexion. »
- **Darija :** Had l-compte ghir moul table, ma 3ndou mot de passe.

### Étape 4 — Créer la table CLIENTS (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
CREATE TABLE rman_demo.clients (id NUMBER PRIMARY KEY, nom VARCHAR2(30) NOT NULL, etape VARCHAR2(30) NOT NULL) TABLESPACE tbs_rman;
```
Avoir des données faciles à vérifier.

- **À dire :** « La table est stockée dans le tablespace TBS_RMAN. »
- **Darija :** Table fiha l-id, smiya, w f ach mn marhala tzadet.

## Questions possibles
### Différence entre redo log et journal archivé ?
Le redo log est réutilisé en boucle ; le journal archivé est sa copie gardée.

*Darija :* Redo kayt3awed, l-archive hiya l-copie li kat-bqa.

### Différence entre RESTORE et RECOVER ?
RESTORE recopie le fichier ; RECOVER rejoue les changements.

*Darija :* RESTORE kayrje3 l-fichier, RECOVER kayzid li tbeddel.

### Que se passe-t-il sans ARCHIVELOG ?
On revient seulement à la dernière sauvegarde : les changements suivants sont perdus.

*Darija :* Ghadi nkhesrou li tzad mora l-backup.

## Apprendre toute la démonstration
Suivre [les 16 étapes](../docs/06_DEMONSTRATION_COMPLETE.md) ou le **mode apprentissage** de l'application, au moins deux fois du début à la fin, puis une fois en **mode manuel**.

## Nouveau en V3.1
Pendant la démonstration Entreprise, garder la vue **Avant / après** (touche 2) à l'écran. Elle suit les terminaux et montre l'état des ventes au niveau 0, au niveau 1 et après RECOVER. À lire : [supervision en direct](../docs/19_SUPERVISION_DIRECT.md) et [les 14 étapes](../docs/15_DEMONSTRATION_ENTREPRISE.md).
