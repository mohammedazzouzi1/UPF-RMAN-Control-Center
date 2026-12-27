# Commandes RMAN

## Préparation (faite une seule fois par INSTALL.ps1)
| Commande | Objectif |
|---|---|
| `CONFIGURE CONTROLFILE AUTOBACKUP ON;` | sauvegarder le control file après chaque sauvegarde |
| `CONFIGURE RETENTION POLICY TO RECOVERY WINDOW OF 7 DAYS;` | garder de quoi revenir 7 jours en arrière |
| `SHUTDOWN IMMEDIATE; STARTUP MOUNT;` | base fermée proprement puis montée, pour la sauvegarde cohérente |
| `BACKUP AS COMPRESSED BACKUPSET TAG 'AVANT_ARCHIVELOG' DATABASE INCLUDE CURRENT CONTROLFILE;` | sauvegarde complète avant ARCHIVELOG |
| `BACKUP ... TAG 'APRES_ARCHIVELOG' DATABASE ... PLUS ARCHIVELOG;` | nouvelle sauvegarde complète, obligatoire après le changement de mode |
| `RESTORE DATABASE VALIDATE;` | lire la sauvegarde sans rien restaurer |

Ne tapez pas `SHUTDOWN` pendant la démonstration.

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
