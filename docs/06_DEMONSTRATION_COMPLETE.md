# Démonstration complète (16 étapes)

Avant de commencer : `START_RMAN.ps1`, puis `RESET_LAB.ps1`. Trois façons de faire : boutons de l'interface, terminaux, ou les deux.

| N° | Étape | Fenêtre | Partie |
|---|---|---|---|
| 1 | Vérifier le point de départ | SQL | Partie 1 |
| 2 | Créer le tablespace de démonstration | SQL | Partie 1 |
| 3 | Créer l'utilisateur RMAN_DEMO | SQL | Partie 1 |
| 4 | Créer la table CLIENTS | SQL | Partie 1 |
| 5 | Insérer les clients 1 et 2 | SQL | Partie 2 |
| 6 | Sauvegarde de niveau 0 | RMAN | Partie 2 |
| 7 | Insérer les clients 3 et 4 | SQL | Partie 2 |
| 8 | Sauvegarde de niveau 1 | RMAN | Partie 2 |
| 9 | Insérer les clients 5 et 6, puis archiver le journal | SQL | Partie 3 |
| 10 | Valider les sauvegardes avant la panne | RMAN | Partie 3 |
| 11 | Contrôler le fichier puis mettre le tablespace hors ligne | SQL | Partie 4 |
| 12 | Simuler la panne (renommer le fichier) | PS | Partie 4 |
| 13 | Constater l'erreur Oracle | SQL | Partie 4 |
| 14 | Restaurer le fichier | RMAN | Partie 5 |
| 15 | Récupérer les changements | RMAN | Partie 5 |
| 16 | Remettre en ligne et vérifier les six clients | SQL | Partie 5 |

## Étape 1 — Vérifier le point de départ

**Objectif.** Prouver que la base est prête et qu'il n'y a pas d'ancien objet de démonstration.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
SELECT name, log_mode, open_mode FROM v$database;
SHOW PARAMETER db_recovery_file_dest
SELECT COUNT(*) AS objets_demo FROM cdb_users WHERE username = 'RMAN_DEMO';
```

**Syntaxe générale.** `SELECT colonnes FROM vue;`

| Paramètre | Signification |
|---|---|
| `v$database` | vue qui décrit la base |
| `log_mode` | ARCHIVELOG ou NOARCHIVELOG |
| `SHOW PARAMETER` | affiche un réglage |

**Résultat attendu.** ARCHIVELOG, READ WRITE, FRA /opt/oracle/fra, 0 objet.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

NAME      LOG_MODE     OPEN_MODE
--------- ------------ --------------------
XE        ARCHIVELOG   READ WRITE


NAME                                 TYPE        VALUE
------------------------------------ ----------- ------------------------------
db_recovery_file_dest                string      /opt/oracle/fra
db_recovery_file_dest_size           big integer 5G

OBJETS_DEMO
-----------
          0


```
</details>

**Note.** La valeur 5G est historique : elle date de ce test du 26/12. Le réglage actuel est 10G (script 01_fra.sql).

**Erreurs possibles.** ORA-01034 : la base n’est pas démarrée → `START_RMAN.ps1`.

**À expliquer au professeur.** « La base est en mode ARCHIVELOG et la zone de récupération est configurée. »

## Étape 2 — Créer le tablespace de démonstration

**Objectif.** Isoler nos données dans un seul fichier : la panne ne touchera que lui.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
CREATE TABLESPACE tbs_rman DATAFILE '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf' SIZE 20M;
```

**Syntaxe générale.** `CREATE TABLESPACE nom DATAFILE 'chemin' SIZE taille;`

| Paramètre | Signification |
|---|---|
| `ALTER SESSION SET CONTAINER` | entrer dans la base pluggable XEPDB1 |
| `TABLESPACE tbs_rman` | espace logique |
| `DATAFILE` | le fichier réel sur le disque |
| `SIZE 20M` | taille du fichier : 20 Mo |

**Résultat attendu.** Session altered. Tablespace created.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.


Tablespace created.


```
</details>

**Erreurs possibles.** ORA-01543 : le tablespace existe déjà → `RESET_LAB.ps1`.

**À expliquer au professeur.** « Je crée un tablespace réservé à la démonstration. »

## Étape 3 — Créer l'utilisateur RMAN_DEMO

**Objectif.** Avoir un propriétaire pour la table, sans mot de passe à gérer.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
CREATE USER rman_demo NO AUTHENTICATION DEFAULT TABLESPACE tbs_rman QUOTA UNLIMITED ON tbs_rman;
```

**Syntaxe générale.** `CREATE USER nom NO AUTHENTICATION DEFAULT TABLESPACE ts QUOTA taille ON ts;`

| Paramètre | Signification |
|---|---|
| `NO AUTHENTICATION` | personne ne peut se connecter avec ce compte |
| `DEFAULT TABLESPACE` | ses objets vont dans tbs_rman |
| `QUOTA UNLIMITED` | droit d'utiliser la place de ce tablespace |

**Résultat attendu.** User created.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.


User created.


```
</details>

**Erreurs possibles.** ORA-01920 : l’utilisateur existe déjà → `RESET_LAB.ps1`. ORA-65096 : vous êtes resté dans CDB$ROOT → refaire `ALTER SESSION SET CONTAINER = XEPDB1;`.

**À expliquer au professeur.** « Le compte possède la table mais ne permet aucune connexion. »

## Étape 4 — Créer la table CLIENTS

**Objectif.** Avoir des données faciles à vérifier.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
CREATE TABLE rman_demo.clients (id NUMBER PRIMARY KEY, nom VARCHAR2(30) NOT NULL, etape VARCHAR2(30) NOT NULL) TABLESPACE tbs_rman;
```

**Syntaxe générale.** `CREATE TABLE proprietaire.table (colonne TYPE contrainte, ...) TABLESPACE ts;`

| Paramètre | Signification |
|---|---|
| `PRIMARY KEY` | identifiant unique |
| `VARCHAR2(30)` | texte de 30 caractères maximum |
| `NOT NULL` | valeur obligatoire |
| `TABLESPACE tbs_rman` | la table est dans notre fichier |

**Résultat attendu.** Table created.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.


Table created.


```
</details>

**Erreurs possibles.** ORA-00955 : la table existe déjà.

**À expliquer au professeur.** « La table est stockée dans le tablespace TBS_RMAN. »

## Étape 5 — Insérer les clients 1 et 2

**Objectif.** Ces deux lignes seront contenues dans la sauvegarde de niveau 0.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (1,'Amine','avant niveau 0');
INSERT INTO rman_demo.clients VALUES (2,'Sara','avant niveau 0');
COMMIT;
SELECT * FROM rman_demo.clients ORDER BY id;
```

**Syntaxe générale.** `INSERT INTO table VALUES (valeur, 'texte', ...);  puis  COMMIT;`

| Paramètre | Signification |
|---|---|
| `INSERT INTO … VALUES` | ajoute une ligne |
| `COMMIT` | valide définitivement |
| `ORDER BY id` | affiche dans l'ordre |

**Résultat attendu.** 2 lignes, Commit complete.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.


1 row created.


1 row created.


Commit complete.


        ID NOM                            ETAPE
---------- ------------------------------ ------------------------------
         1 Amine                          avant niveau 0
         2 Sara                           avant niveau 0


```
</details>

**Erreurs possibles.** ORA-00001 : identifiant déjà inséré. Sans `COMMIT`, l’application ne voit pas les lignes.

**À expliquer au professeur.** « Deux clients sont validés avant la première sauvegarde. »

## Étape 6 — Sauvegarde de niveau 0

**Objectif.** C'est la sauvegarde de base : elle contient tous les blocs utilisés.

**Où la saisir.** Dans **RMAN** (double-clic sur `OUVRIR_RMAN.bat`).

```text
BACKUP INCREMENTAL LEVEL 0 TABLESPACE XEPDB1:TBS_RMAN TAG 'DEMO_N0';
```

**Syntaxe générale.** `BACKUP INCREMENTAL LEVEL 0 TABLESPACE pdb:ts TAG 'nom';`

| Paramètre | Signification |
|---|---|
| `BACKUP` | sauvegarder |
| `INCREMENTAL LEVEL 0` | base de la stratégie incrémentale |
| `TABLESPACE XEPDB1:TBS_RMAN` | le tablespace TBS_RMAN de la PDB XEPDB1 |
| `TAG` | nom facile à retrouver |

**Résultat attendu.** Starting backup, Finished backup, puis Control File and SPFILE Autobackup.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Recovery Manager: Release 21.0.0.0.0 - Production on Sat Dec 26 21:46:36 2026
Version 21.3.0.0.0

Copyright (c) 1982, 2021, Oracle and/or its affiliates.  All rights reserved.

connected to target database: XE (DBID=3024951340)

RMAN> 
Starting backup at 26-DEC-26
using target database control file instead of recovery catalog
allocated channel: ORA_DISK_1
channel ORA_DISK_1: SID=360 device type=DISK
channel ORA_DISK_1: starting incremental level 0 datafile backup set
channel ORA_DISK_1: specifying datafile(s) in backup set
input datafile file number=00014 name=/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf
channel ORA_DISK_1: starting piece 1 at 26-DEC-26
channel ORA_DISK_1: finished piece 1 at 26-DEC-26
piece handle=/opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_26/o1_mf_nnnd0_DEMO_N0_om09xg42_.bkp tag=DEMO_N0 comment=NONE
channel ORA_DISK_1: backup set complete, elapsed time: 00:00:01
Finished backup at 26-DEC-26

Starting Control File and SPFILE Autobackup at 26-DEC-26
piece handle=/opt/oracle/fra/XE/autobackup/2026_12_26/o1_mf_s_1253051199_om09xhbg_.bkp comment=NONE
Finished Control File and SPFILE Autobackup at 26-DEC-26

RMAN> 

Recovery Manager complete.

```
</details>

**Erreurs possibles.** RMAN-06019 (tablespace introuvable) : l’étape 2 manque. ORA-19809 : la FRA est pleine.

**À expliquer au professeur.** « Je fais la sauvegarde de base de niveau 0. »

## Étape 7 — Insérer les clients 3 et 4

**Objectif.** Créer des changements après le niveau 0.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (3,'Yassine','avant niveau 1');
INSERT INTO rman_demo.clients VALUES (4,'Imane','avant niveau 1');
COMMIT;
```

**Syntaxe générale.** `INSERT INTO table VALUES (...);  puis  COMMIT;`

| Paramètre | Signification |
|---|---|
| `COMMIT` | sans lui, les lignes ne sont pas définitives |

**Résultat attendu.** 1 row created (2 fois), Commit complete.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.


1 row created.


1 row created.


Commit complete.


```
</details>

**Erreurs possibles.** ORA-00001 : identifiant déjà inséré.

**À expliquer au professeur.** « J'ajoute deux clients après la sauvegarde de base. »

## Étape 8 — Sauvegarde de niveau 1

**Objectif.** Sauvegarder seulement les blocs changés depuis le niveau 0.

**Où la saisir.** Dans **RMAN** (double-clic sur `OUVRIR_RMAN.bat`).

```text
BACKUP INCREMENTAL LEVEL 1 TABLESPACE XEPDB1:TBS_RMAN TAG 'DEMO_N1';
```

**Syntaxe générale.** `BACKUP INCREMENTAL LEVEL 1 [CUMULATIVE] TABLESPACE pdb:ts TAG 'nom';`

| Paramètre | Signification |
|---|---|
| `LEVEL 1` | blocs modifiés depuis la dernière sauvegarde de niveau 1 ou 0 (différentielle) |
| `TAG` | DEMO_N1 |

**Résultat attendu.** Finished backup ; la sauvegarde est beaucoup plus petite.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Recovery Manager: Release 21.0.0.0.0 - Production on Sat Dec 26 21:46:41 2026
Version 21.3.0.0.0

Copyright (c) 1982, 2021, Oracle and/or its affiliates.  All rights reserved.

connected to target database: XE (DBID=3024951340)

RMAN> 
Starting backup at 26-DEC-26
using target database control file instead of recovery catalog
allocated channel: ORA_DISK_1
channel ORA_DISK_1: SID=402 device type=DISK
channel ORA_DISK_1: starting incremental level 1 datafile backup set
channel ORA_DISK_1: specifying datafile(s) in backup set
input datafile file number=00014 name=/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf
channel ORA_DISK_1: starting piece 1 at 26-DEC-26
channel ORA_DISK_1: finished piece 1 at 26-DEC-26
piece handle=/opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_26/o1_mf_nnnd1_DEMO_N1_om09xlqq_.bkp tag=DEMO_N1 comment=NONE
channel ORA_DISK_1: backup set complete, elapsed time: 00:00:01
Finished backup at 26-DEC-26

Starting Control File and SPFILE Autobackup at 26-DEC-26
piece handle=/opt/oracle/fra/XE/autobackup/2026_12_26/o1_mf_s_1253051203_om09xmvb_.bkp comment=NONE
Finished Control File and SPFILE Autobackup at 26-DEC-26

RMAN> 

Recovery Manager complete.

```
</details>

**Erreurs possibles.** Si le niveau 0 manque, RMAN fait un niveau 0 à la place : lire le message.

**À expliquer au professeur.** « Le niveau 1 ne copie que les blocs modifiés. »

## Étape 9 — Insérer les clients 5 et 6, puis archiver le journal

**Objectif.** Ces deux clients ne sont dans aucune sauvegarde : ils seront récupérés grâce aux journaux redo.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (5,'Omar','apres les sauvegardes');
INSERT INTO rman_demo.clients VALUES (6,'Nora','apres les sauvegardes');
COMMIT;
ALTER SESSION SET CONTAINER = CDB$ROOT;
ALTER SYSTEM ARCHIVE LOG CURRENT;
ALTER SESSION SET CONTAINER = XEPDB1;
SELECT * FROM rman_demo.clients ORDER BY id;
```

**Syntaxe générale.** `ALTER SYSTEM ARCHIVE LOG CURRENT;`

| Paramètre | Signification |
|---|---|
| `ALTER SYSTEM ARCHIVE LOG CURRENT` | ferme le journal courant et l'archive |
| `CDB$ROOT` | cette commande se lance à la racine |

**Résultat attendu.** Commit complete, System altered, 6 lignes.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.


1 row created.


1 row created.


Commit complete.


Session altered.


System altered.


Session altered.


        ID NOM                            ETAPE
---------- ------------------------------ ------------------------------
         1 Amine                          avant niveau 0
         2 Sara                           avant niveau 0
         3 Yassine                        avant niveau 1
         4 Imane                          avant niveau 1
         5 Omar                           apres les sauvegardes
         6 Nora                           apres les sauvegardes

6 rows selected.


```
</details>

**Erreurs possibles.** ORA-65040 : `ARCHIVE LOG CURRENT` doit être lancé dans CDB$ROOT.

**À expliquer au professeur.** « Les six clients sont validés ; les deux derniers ne sont que dans les journaux. »

## Étape 10 — Valider les sauvegardes avant la panne

**Objectif.** Ne jamais provoquer une panne sans savoir que la sauvegarde est lisible.

**Où la saisir.** Dans **RMAN** (double-clic sur `OUVRIR_RMAN.bat`).

```text
LIST BACKUP OF TABLESPACE XEPDB1:TBS_RMAN;
RESTORE TABLESPACE XEPDB1:TBS_RMAN VALIDATE;
VALIDATE BACKUPSET <n° niveau 0>, <n° niveau 1>;
RESTORE ARCHIVELOG FROM TIME 'SYSDATE-1/24' VALIDATE;
```

**Syntaxe générale.** `RESTORE TABLESPACE pdb:ts VALIDATE;  et  VALIDATE BACKUPSET numéro [, numéro];`

| Paramètre | Signification |
|---|---|
| `LIST BACKUP` | liste les deux niveaux ; la colonne « BS Key » donne leurs numéros |
| `RESTORE … VALIDATE` | relit la sauvegarde que RESTORE utilisera (ici le niveau 0), sans rien restaurer |
| `VALIDATE BACKUPSET n°, n°` | relit en entier les jeux indiqués : niveau 0 et niveau 1. Les numéros changent à chaque démonstration |
| `SYSDATE-1/24` | journaux de la dernière heure |

**Résultat attendu.** DEMO_N0 et DEMO_N1 listés, puis « validation complete » pour chaque jeu relu.

<details><summary>Résultat réellement obtenu (test du 27/12/2026 sur le PC de référence)</summary>

```text

Recovery Manager: Release 21.0.0.0.0 - Production on Sun Dec 27 15:25:18 2026
Version 21.3.0.0.0

Copyright (c) 1982, 2021, Oracle and/or its affiliates.  All rights reserved.

connected to target database: XE (DBID=3024951340)

RMAN> 
using target database control file instead of recovery catalog

List of Backup Sets
===================


BS Key  Type LV Size       Device Type Elapsed Time Completion Time
------- ---- -- ---------- ----------- ------------ ---------------
222     Incr 0  1.15M      DISK        00:00:00     27-DEC-26      
        BP Key: 222   Status: AVAILABLE  Compressed: NO  Tag: DEMO_N0
        Piece Name: /opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_27/o1_mf_nnnd0_DEMO_N0_om27xnhb_.bkp
  List of Datafiles in backup set 222
  File LV Type Ckp SCN    Ckp Time  Abs Fuz SCN Sparse Name
  ---- -- ---- ---------- --------- ----------- ------ ----
  42   0  Incr 5807659    27-DEC-26              NO    /opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf

BS Key  Type LV Size       Device Type Elapsed Time Completion Time
------- ---- -- ---------- ----------- ------------ ---------------
224     Incr 1  64.00K     DISK        00:00:01     27-DEC-26      
        BP Key: 224   Status: AVAILABLE  Compressed: NO  Tag: DEMO_N1
        Piece Name: /opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_27/o1_mf_nnnd1_DEMO_N1_om27y0z0_.bkp
  List of Datafiles in backup set 224
  File LV Type Ckp SCN    Ckp Time  Abs Fuz SCN Sparse Name
  ---- -- ---- ---------- --------- ----------- ------ ----
  42   1  Incr 5807726    27-DEC-26              NO    /opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf

RMAN> 
Starting restore at 27-DEC-26
allocated channel: ORA_DISK_1
channel ORA_DISK_1: SID=238 device type=DISK

channel ORA_DISK_1: starting validation of datafile backup set
channel ORA_DISK_1: reading from backup piece /opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_27/o1_mf_nnnd0_DEMO_N0_om27xnhb_.bkp
channel ORA_DISK_1: piece handle=/opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_27/o1_mf_nnnd0_DEMO_N0_om27xnhb_.bkp tag=DEMO_N0
channel ORA_DISK_1: restored backup piece 1
channel ORA_DISK_1: validation complete, elapsed time: 00:00:01
Finished restore at 27-DEC-26

RMAN> 
Starting validate at 27-DEC-26
using channel ORA_DISK_1
channel ORA_DISK_1: starting validation of datafile backup set
channel ORA_DISK_1: reading from backup piece /opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_27/o1_mf_nnnd0_DEMO_N0_om27xnhb_.bkp
channel ORA_DISK_1: piece handle=/opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_27/o1_mf_nnnd0_DEMO_N0_om27xnhb_.bkp tag=DEMO_N0
channel ORA_DISK_1: restored backup piece 1
channel ORA_DISK_1: validation complete, elapsed time: 00:00:01
channel ORA_DISK_1: starting validation of datafile backup set
channel ORA_DISK_1: reading from backup piece /opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_27/o1_mf_nnnd1_DEMO_N1_om27y0z0_.bkp
channel ORA_DISK_1: piece handle=/opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_27/o1_mf_nnnd1_DEMO_N1_om27y0z0_.bkp tag=DEMO_N1
channel ORA_DISK_1: restored backup piece 1
channel ORA_DISK_1: validation complete, elapsed time: 00:00:00
Finished validate at 27-DEC-26

RMAN> 
Starting restore at 27-DEC-26
using channel ORA_DISK_1

channel ORA_DISK_1: scanning archived log /opt/oracle/fra/XE/archivelog/2026_12_27/o1_mf_1_61_om27jcg1_.arc
channel ORA_DISK_1: scanning archived log /opt/oracle/fra/XE/archivelog/2026_12_27/o1_mf_1_62_om27k83r_.arc
channel ORA_DISK_1: scanning archived log /opt/oracle/fra/XE/archivelog/2026_12_27/o1_mf_1_63_om27y7op_.arc
Finished restore at 27-DEC-26

RMAN> 

Recovery Manager complete.

```
</details>

**Note.** RESTORE TABLESPACE … VALIDATE relit seulement le niveau 0. C’est VALIDATE BACKUPSET qui relit aussi le niveau 1. Les numéros de jeux de cette sortie sont ceux du test : ne pas les recopier.

**Erreurs possibles.** RMAN-06023 : aucune sauvegarde trouvée → ne pas continuer. Un numéro copié d’une ancienne capture relit une ancienne sauvegarde : prendre les « BS Key » affichés juste avant par LIST BACKUP.

**À expliquer au professeur.** « Je liste les deux niveaux, puis RMAN relit en entier le niveau 0 et le niveau 1 : les deux sauvegardes sont lisibles. »

## Étape 11 — Contrôler le fichier puis mettre le tablespace hors ligne

**Objectif.** Vérifier qu'on va toucher le bon fichier, qui contient seulement nos objets.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
SELECT file_name FROM dba_data_files WHERE tablespace_name = 'TBS_RMAN';
SELECT owner, segment_name FROM dba_segments WHERE tablespace_name = 'TBS_RMAN';
ALTER TABLESPACE tbs_rman OFFLINE IMMEDIATE;
```

**Syntaxe générale.** `ALTER TABLESPACE ts OFFLINE [NORMAL | IMMEDIATE];`

| Paramètre | Signification |
|---|---|
| `dba_data_files` | liste des fichiers |
| `dba_segments` | objets stockés |
| `OFFLINE IMMEDIATE` | coupe l'accès sans écrire dans le fichier (exige ARCHIVELOG) |

**Résultat attendu.** Le chemin tbs_rman01.dbf, seulement RMAN_DEMO, Tablespace altered.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.


FILE_NAME
----------------------------------------------------------------------------------------------------
/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf


OWNER
----------------------------------------------------------------------------------------------------
SEGMENT_NAME
----------------------------------------------------------------------------------------------------
RMAN_DEMO
CLIENTS

RMAN_DEMO
SYS_C008225



Tablespace altered.


```
</details>

**Erreurs possibles.** ORA-01145 : la base n’est pas en ARCHIVELOG.

**À expliquer au professeur.** « Je vérifie que seul notre objet est concerné, puis je mets le tablespace hors ligne. »

## Étape 12 — Simuler la panne (renommer le fichier)

**Objectif.** Simuler la perte du fichier sans rien détruire.

**Où la saisir.** Dans **PowerShell** (fenêtre Windows).

```powershell
docker exec RMAN_G4_V3 mv -nv /opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf /opt/oracle/oradata/XE/XEPDB1/tbs_rman01.PANNE
```

**Syntaxe générale.** `docker exec conteneur mv -nv ancien nouveau`

| Paramètre | Signification |
|---|---|
| `docker exec RMAN_G4_V3` | exécuter dans notre conteneur |
| `mv ancien nouveau` | renommer |
| `-n` | ne jamais écraser un ancien fichier .PANNE |
| `-v` | affiche le renommage réellement fait |
| `.PANNE` | le fichier existe toujours sous ce nom |

**Résultat attendu.** Une ligne « 'tbs_rman01.dbf' -> 'tbs_rman01.PANNE' ». Si rien ne s'affiche, un ancien .PANNE existe : réinitialiser d'abord.

<details><summary>Résultat réellement obtenu (test du 27/12/2026 sur le PC de référence)</summary>

```text
'/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf' -> '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.PANNE'
```
</details>

**Erreurs possibles.** « No such file » : le fichier est déjà renommé. Rien ne s’affiche : un ancien .PANNE existe et n’a pas été écrasé → `RESET_LAB.ps1`.

**À expliquer au professeur.** « Je simule la perte du fichier de données. »

## Étape 13 — Constater l'erreur Oracle

**Objectif.** Montrer au professeur que la panne est réelle.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_rman ONLINE;
SELECT * FROM rman_demo.clients;
```

**Syntaxe générale.** `ALTER TABLESPACE ts ONLINE;`

| Paramètre | Signification |
|---|---|
| `ONLINE` | essaie de rouvrir le fichier |

**Résultat attendu.** ORA-01157, ORA-01110 puis ORA-00376. Ces erreurs sont voulues.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.

ALTER TABLESPACE tbs_rman ONLINE
*
ERROR at line 1:
ORA-01157: cannot identify/lock data file 14 - see DBWR trace file
ORA-01110: data file 14: '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf'


SELECT * FROM rman_demo.clients
                        *
ERROR at line 1:
ORA-00376: file 14 cannot be read at this time
ORA-01110: data file 14: '/opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf'



```
</details>

**Erreurs possibles.** Aucune erreur : le fichier n’a pas été renommé, la panne n’est pas active.

**À expliquer au professeur.** « Oracle signale qu'il ne trouve plus le fichier de données. »

## Étape 14 — Restaurer le fichier

**Objectif.** Recopier le fichier depuis la sauvegarde de niveau 0.

**Où la saisir.** Dans **RMAN** (double-clic sur `OUVRIR_RMAN.bat`).

```text
RESTORE TABLESPACE XEPDB1:TBS_RMAN;
```

**Syntaxe générale.** `RESTORE TABLESPACE pdb:ts;`

| Paramètre | Signification |
|---|---|
| `RESTORE` | remet le fichier physique, pas encore les derniers changements |

**Résultat attendu.** restoring datafile …, restore complete.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Recovery Manager: Release 21.0.0.0.0 - Production on Sat Dec 26 21:46:52 2026
Version 21.3.0.0.0

Copyright (c) 1982, 2021, Oracle and/or its affiliates.  All rights reserved.

connected to target database: XE (DBID=3024951340)

RMAN> 
Starting restore at 26-DEC-26
using target database control file instead of recovery catalog
allocated channel: ORA_DISK_1
channel ORA_DISK_1: SID=360 device type=DISK

channel ORA_DISK_1: starting datafile backup set restore
channel ORA_DISK_1: specifying datafile(s) to restore from backup set
channel ORA_DISK_1: restoring datafile 00014 to /opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf
channel ORA_DISK_1: reading from backup piece /opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_26/o1_mf_nnnd0_DEMO_N0_om09xg42_.bkp
channel ORA_DISK_1: piece handle=/opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_26/o1_mf_nnnd0_DEMO_N0_om09xg42_.bkp tag=DEMO_N0
channel ORA_DISK_1: restored backup piece 1
channel ORA_DISK_1: restore complete, elapsed time: 00:00:01
Finished restore at 26-DEC-26

RMAN> 

Recovery Manager complete.

```
</details>

**Erreurs possibles.** RMAN-06023 : aucune sauvegarde du fichier.

**À expliquer au professeur.** « RESTORE recrée le fichier à partir de la sauvegarde. »

## Étape 15 — Récupérer les changements

**Objectif.** Appliquer le niveau 1 puis les journaux redo.

**Où la saisir.** Dans **RMAN** (double-clic sur `OUVRIR_RMAN.bat`).

```text
RECOVER TABLESPACE XEPDB1:TBS_RMAN;
```

**Syntaxe générale.** `RECOVER TABLESPACE pdb:ts;`

| Paramètre | Signification |
|---|---|
| `RECOVER` | rejoue les changements jusqu'au dernier COMMIT |

**Résultat attendu.** DEMO_N1 utilisé, media recovery complete.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Recovery Manager: Release 21.0.0.0.0 - Production on Sat Dec 26 21:46:54 2026
Version 21.3.0.0.0

Copyright (c) 1982, 2021, Oracle and/or its affiliates.  All rights reserved.

connected to target database: XE (DBID=3024951340)

RMAN> 
Starting recover at 26-DEC-26
using target database control file instead of recovery catalog
allocated channel: ORA_DISK_1
channel ORA_DISK_1: SID=360 device type=DISK
channel ORA_DISK_1: starting incremental datafile backup set restore
channel ORA_DISK_1: specifying datafile(s) to restore from backup set
destination for restore of datafile 00014: /opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf
channel ORA_DISK_1: reading from backup piece /opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_26/o1_mf_nnnd1_DEMO_N1_om09xlqq_.bkp
channel ORA_DISK_1: piece handle=/opt/oracle/fra/XE/01F61DF5197F090CE06307FEA8C03EE4/backupset/2026_12_26/o1_mf_nnnd1_DEMO_N1_om09xlqq_.bkp tag=DEMO_N1
channel ORA_DISK_1: restored backup piece 1
channel ORA_DISK_1: restore complete, elapsed time: 00:00:01

starting media recovery
media recovery complete, elapsed time: 00:00:00

Finished recover at 26-DEC-26

RMAN> 

Recovery Manager complete.

```
</details>

**Erreurs possibles.** RMAN-06054 : un journal archivé manque.

**À expliquer au professeur.** « RECOVER applique la sauvegarde de niveau 1 et les journaux. »

## Étape 16 — Remettre en ligne et vérifier les six clients

**Objectif.** Prouver que rien n'est perdu.

**Où la saisir.** Dans **SQL*Plus** (double-clic sur `OUVRIR_SQLPLUS.bat`).

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_rman ONLINE;
SELECT * FROM rman_demo.clients ORDER BY id;
SELECT * FROM v$recover_file;
```

**Syntaxe générale.** `ALTER TABLESPACE ts ONLINE;`

| Paramètre | Signification |
|---|---|
| `v$recover_file` | fichiers qui ont encore besoin d'une récupération ; doit être vide |

**Résultat attendu.** Tablespace altered, 6 lignes, no rows selected.

<details><summary>Résultat réellement obtenu (test du 26/12/2026 sur le PC de référence)</summary>

```text

Session altered.


Tablespace altered.


        ID NOM                            ETAPE
---------- ------------------------------ ------------------------------
         1 Amine                          avant niveau 0
         2 Sara                           avant niveau 0
         3 Yassine                        avant niveau 1
         4 Imane                          avant niveau 1
         5 Omar                           apres les sauvegardes
         6 Nora                           apres les sauvegardes

6 rows selected.


no rows selected


```
</details>

**Erreurs possibles.** ORA-01113 : `RECOVER` n’a pas été fait.

**À expliquer au professeur.** « Les six clients sont récupérés, sans aucune perte. »
