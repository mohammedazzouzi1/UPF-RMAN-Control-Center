# Commandes SQL*Plus

Les numéros sont ceux de la démonstration. Les commandes SQL finissent par `;`.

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
