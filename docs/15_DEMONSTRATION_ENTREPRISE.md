# Démonstration Entreprise (14 étapes)

**Question posée au professeur :** une facture validée après la dernière sauvegarde peut-elle être retrouvée si le fichier des ventes devient inaccessible ?

```mermaid
flowchart LR
  A[Lot A<br>déc. 2010 - oct. 2011] --> N0[Niveau 0] --> B[Lot B<br>novembre] --> N1[Niveau 1] --> C[Lot C<br>décembre<br>facture 581587] --> P[Panne]
  P --> R[RESTORE<br>niveau 0] --> V[RECOVER<br>niveau 1 + journaux] --> O[ONLINE] --> K[Comparer<br>541 909 lignes]
```

| Ventes | Où elles sont au moment de la panne | Ce qui les ramène |
|---|---|---|
| Lot A | niveau 0 | RESTORE |
| Lot B | niveau 1 | RECOVER applique le niveau 1 |
| Lot C, dont la facture 581587 | dans aucune sauvegarde, seulement dans le redo | RECOVER rejoue les journaux |

## Avant la séance
1. `.\CHECK_SYSTEM.ps1` : mémoire et disque suffisants. Fermer les gros programmes.
2. `.\START_RMAN.ps1`, puis `.\RESET_LAB.ps1` : session neuve, lot A déjà chargé.
3. Ouvrir SQL*Plus et RMAN (`OUVRIR_SQLPLUS.bat`, `OUVRIR_RMAN.bat`) si vous travaillez au terminal.
4. Bouton **Présentation**. Touches ← → pour les étapes, 1 2 3 pour les vues, Échap pour quitter.

## Plan de 11 minutes environ
Les temps ci-dessous sont des conseils pour parler et montrer. Ils n'ont pas encore été chronométrés avec des personnes : **répétez-les**. Le travail de la machine seul prend environ une minute et demie.

**Conseil V3.1 :** garder la vue **Avant / après** (touche 2) sur le vidéoprojecteur et taper les commandes dans les terminaux. Le titre passe tout seul à l'étape suivante.

| Étapes | Ce que le public doit regarder |
|---|---|
| 2 | la colonne **Niveau 0** se remplit : 431 673 lignes |
| 3 et 4 | **En direct** passe à 516 384, puis la colonne **Niveau 0 + niveau 1** |
| 5 | **Lot C** en orange : +25 525 lignes et 1 015 factures, dans aucune sauvegarde |
| 8 à 10 | **En direct** devient « hors ligne », avec le chronomètre et les vraies erreurs ORA |
| 11 et 12 | RESTORE, puis RECOVER ; le journal montre le niveau 1 appliqué et les journaux rejoués |
| 13 | les valeurs reviennent dans **En direct** ; le lot C reste orange |
| 14 | la **différence finale** affiche 0 et le lot C passe au vert |

Trois façons de faire, au choix à chaque étape : bouton Web, terminal, ou les deux. L'écran suit le terminal tout seul, et une étape déjà faite d'un côté est refusée de l'autre.

## Étape 1 — Contrôler le laboratoire et le lot A

**Où :** SQL*Plus (`OUVRIR_SQLPLUS.bat`). **Temps conseillé :** 30 s.

```sql
SELECT name, log_mode, open_mode FROM v$database;
ALTER SESSION SET CONTAINER = XEPDB1;
SELECT lot, factures, lignes FROM boutique.imports ORDER BY lot;
ALTER SESSION SET CONTAINER = CDB$ROOT;
```

**Pourquoi.** Partir d’un état connu : la boutique contient déjà les ventes de décembre 2010 à octobre 2011.

| Élément | Sens |
|---|---|
| `ARCHIVELOG` | Oracle garde une copie des journaux : indispensable pour tout récupérer |
| `boutique.imports` | table qui note chaque lot chargé |

**Résultat attendu.** ARCHIVELOG, READ WRITE, lot A : 21 423 factures et 431 673 lignes.

**À dire.** « Notre boutique contient de vraies ventes : 431 673 lignes de factures sont déjà dans Oracle. »

**Darija.** L-boutique fiha les ventes 7tal octobre, w l-base f ARCHIVELOG.

## Étape 2 — Sauvegarde de niveau 0

**Où :** RMAN (`OUVRIR_RMAN.bat`). **Temps conseillé :** 45 s.

```text
BACKUP INCREMENTAL LEVEL 0 TABLESPACE XEPDB1:TBS_VENTES TAG 'V3_N0';
```

**Pourquoi.** Faire la copie de base du tablespace des ventes. Elle contient seulement le lot A.

| Élément | Sens |
|---|---|
| `INCREMENTAL LEVEL 0` | tous les blocs utilisés ; base des niveaux 1 |
| `TABLESPACE XEPDB1:TBS_VENTES` | seulement les ventes, dans la PDB XEPDB1 |
| `TAG` | nom facile à retrouver |

**Résultat attendu.** Finished backup, puis Autobackup du control file.

**À dire.** « Je fais la sauvegarde de base du tablespace des ventes. »

**Darija.** Niveau 0 : l-copie l-kamla dyal les ventes.

**Si ça bloque.** Le lot B est déjà chargé : ouvrir une nouvelle démonstration.

## Étape 3 — Novembre : valider le lot B

**Où :** SQL*Plus (`OUVRIR_SQLPLUS.bat`). **Temps conseillé :** 30 s.

```sql
@/labo/scripts/v3/lot_B.sql
```

**Pourquoi.** La boutique continue de vendre après la sauvegarde.

| Élément | Sens |
|---|---|
| `@fichier` | exécute un script SQL |
| `une seule transaction` | tout le lot est validé, ou rien |

**Résultat attendu.** Lot B valide : 3462 factures, 84711 lignes.

**À dire.** « Les ventes de novembre arrivent après le niveau 0 : elles ne sont pas dans cette sauvegarde. »

**Darija.** Zadou les ventes dyal novembre mora niveau 0.

**Si ça bloque.** `ORA-20010` : lot déjà chargé, rien n’est modifié. `ORA-20011` : un lot précédent manque.

## Étape 4 — Sauvegarde de niveau 1 différentielle

**Où :** RMAN (`OUVRIR_RMAN.bat`). **Temps conseillé :** 45 s.

```text
BACKUP INCREMENTAL LEVEL 1 TABLESPACE XEPDB1:TBS_VENTES TAG 'V3_N1';
```

**Pourquoi.** Sauvegarder seulement les blocs changés depuis le niveau 0.

| Élément | Sens |
|---|---|
| `INCREMENTAL LEVEL 1` | différentielle par défaut : depuis le dernier niveau 1 ou 0 |

**Résultat attendu.** Finished backup. Elle est environ cinq fois plus petite que le niveau 0.

**À dire.** « Le niveau 1 est plus petit : il contient seulement les changements de novembre. »

**Darija.** Niveau 1 kay-copier ghir li tbeddel.

## Étape 5 — Décembre : valider le lot C et archiver le journal

**Où :** SQL*Plus (`OUVRIR_SQLPLUS.bat`). **Temps conseillé :** 1 min 15.

```sql
@/labo/scripts/v3/lot_C.sql
@/labo/scripts/v3/facture_temoin.sql
ALTER SYSTEM ARCHIVE LOG CURRENT;
```

**Pourquoi.** Ces ventes ne sont dans AUCUNE sauvegarde. Elles existent seulement dans le fichier et dans les journaux redo.

| Élément | Sens |
|---|---|
| `facture 581587` | notre témoin : la toute dernière vente de la boutique |
| `ARCHIVE LOG CURRENT` | ferme le journal en cours et l’archive ; se lance dans CDB$ROOT |

**Résultat attendu.** Lot C valide : 1015 factures, 25525 lignes. Facture 581587 : 15 lignes, 249.45 GBP d’origine, soit 3282.76 MAD.

**À dire.** « La facture 581587 est validée après la dernière sauvegarde. Peut-on la retrouver si le fichier est perdu ? »

**Darija.** Had les ventes ma kaynin f 7ta backup, ghir f les journaux.

**Si ça bloque.** `ORA-65040` : `ARCHIVE LOG CURRENT` se lance dans CDB$ROOT.

## Étape 6 — Figer la référence de toutes les lignes

**Où :** PowerShell. **Temps conseillé :** 45 s.

```powershell
docker exec RMAN_G4_V3 bash /labo/scripts/v3/figer_reference.sh
```

**Pourquoi.** Garder une preuve indépendante : toutes les lignes, triées par clé, sont écrites hors de la base avec leur empreinte.

| Élément | Sens |
|---|---|
| `SHA-256` | empreinte : un seul caractère changé donne une autre valeur |
| `ORDER BY clé` | même ordre à chaque fois : la méthode est reproductible |

**Résultat attendu.** Une empreinte par table, puis « Reference de la session … figee ».

**À dire.** « Avant l’incident, je fige une photographie complète, gardée hors du fichier de données. »

**Darija.** Kan-khebbiw copie dyal ga3 les lignes b l-empreinte dyalha bach nqarnou men be3d.

**Si ça bloque.** « la reference … existe deja » : elle n’est jamais remplacée dans une session.

## Étape 7 — Relire N0, N1 et les journaux nécessaires

**Où :** RMAN (`OUVRIR_RMAN.bat`). **Temps conseillé :** 1 min.

```text
LIST BACKUP OF TABLESPACE XEPDB1:TBS_VENTES;
VALIDATE BACKUPSET <n° niveau 0>, <n° niveau 1>;
RESTORE ARCHIVELOG FROM SEQUENCE <première séquence> UNTIL SEQUENCE <dernière séquence> VALIDATE;
```

**Pourquoi.** Ne jamais provoquer une panne sans avoir relu tout ce qui servira à la reprise.

| Élément | Sens |
|---|---|
| `VALIDATE BACKUPSET` | relit en entier les deux jeux ; leurs numéros sont les « BS Key » de LIST BACKUP |
| `FROM SEQUENCE … UNTIL SEQUENCE` | les journaux écrits entre le niveau 1 et la dernière vente |
| `VALIDATE` | lit sans rien restaurer |

**Résultat attendu.** validation complete pour chaque jeu, puis scanning archived log pour chaque journal.

**À dire.** « RMAN relit les deux sauvegardes et les journaux : j’ai tout ce qu’il faut pour récupérer. »

**Darija.** Kan-t2ekkdou belli les backups w les journaux kaytqraw mezyan.

**Si ça bloque.** Un numéro copié d’une ancienne démonstration relit une ancienne sauvegarde. Prendre les « BS Key » de `LIST BACKUP`. Sans calcul : `docker exec RMAN_G4_V3 bash /labo/scripts/v3/valider.sh` trouve les bons numéros.

## Étape 8 — Mettre le tablespace des ventes hors ligne

**Où :** SQL*Plus (`OUVRIR_SQLPLUS.bat`). **Temps conseillé :** 30 s.

```sql
@/labo/scripts/v3/hors_ligne.sql
```

**Pourquoi.** Le script contrôle le fichier et les sauvegardes de la session, puis coupe l’accès aux ventes seulement.

| Élément | Sens |
|---|---|
| `OFFLINE IMMEDIATE` | coupe sans écrire dans le fichier : RECOVER sera obligatoire |
| `contrôles` | bon fichier, seulement la boutique, niveaux 0 et 1 présents |

**Résultat attendu.** Controles reussis, TBS_VENTES OFFLINE.

**À dire.** « Seul le tablespace des ventes est arrêté ; le reste de la base continue. »

**Darija.** Kan-tfiw ghir les ventes, l-base mazal khddama.

**Si ça bloque.** `ORA-20003` : niveau 0 ou 1 de cette session absent.

## Étape 9 — Simuler la perte du fichier

**Où :** PowerShell. **Temps conseillé :** 30 s.

```powershell
docker exec RMAN_G4_V3 bash /labo/scripts/v3/panne.sh
```

**Pourquoi.** Renommer le seul fichier ventes01.dbf. Rien n’est supprimé et SYSTEM, SYSAUX et UNDO ne sont pas touchés.

| Élément | Sens |
|---|---|
| `mv -nv` | renomme sans jamais écraser un ancien fichier, et affiche ce qui est fait |

**Résultat attendu.** 'ventes01.dbf' -> 'ventes01.PANNE'.

**À dire.** « Le fichier des ventes devient introuvable pour Oracle. »

**Darija.** Bddelna smiyt l-fichier, bhal ila tkhser.

**Si ça bloque.** « ARRET » : un contrôle a refusé la panne ; lire la raison.

## Étape 10 — Constater l’erreur Oracle

**Où :** SQL*Plus (`OUVRIR_SQLPLUS.bat`). **Temps conseillé :** 45 s.

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_ventes ONLINE;
SELECT COUNT(*) FROM boutique.lignes;
ALTER SESSION SET CONTAINER = CDB$ROOT;
```

**Pourquoi.** Montrer que la panne est réelle : Oracle refuse la remise en ligne et la lecture.

| Élément | Sens |
|---|---|
| `ORA-01157` | Oracle ne trouve plus le fichier |
| `ORA-00376` | les ventes ne peuvent pas être lues |

**Résultat attendu.** ORA-01157, ORA-01110, puis ORA-00376. Ces erreurs sont voulues.

**À dire.** « Voici l’erreur réelle : les ventes sont indisponibles. »

**Darija.** Oracle ma lqach l-fichier : les ventes ma kaytqrawch.

**Si ça bloque.** Aucune erreur : le fichier n’a pas été renommé.

## Étape 11 — RESTORE : ramener le fichier

**Où :** RMAN (`OUVRIR_RMAN.bat`). **Temps conseillé :** 45 s.

```text
RESTORE TABLESPACE XEPDB1:TBS_VENTES;
```

**Pourquoi.** Recopier le fichier depuis le niveau 0. À ce moment, il contient seulement les ventes jusqu’à octobre.

| Élément | Sens |
|---|---|
| `RESTORE` | remet le fichier physique, pas encore les derniers changements |

**Résultat attendu.** restoring datafile …, Finished restore.

**À dire.** « RESTORE ramène le fichier, dans l’état du niveau 0. »

**Darija.** RESTORE kay-rje3 l-fichier mn niveau 0.

**Si ça bloque.** `RMAN-06023` : aucune sauvegarde du fichier.

## Étape 12 — RECOVER : rejouer les changements

**Où :** RMAN (`OUVRIR_RMAN.bat`). **Temps conseillé :** 1 min.

```text
RECOVER TABLESPACE XEPDB1:TBS_VENTES;
```

**Pourquoi.** Appliquer le niveau 1 (novembre), puis les journaux redo (décembre), jusqu’à la dernière vente validée.

| Élément | Sens |
|---|---|
| `niveau 1` | ramène novembre |
| `journaux redo` | ramènent décembre, donc la facture témoin |

**Résultat attendu.** media recovery complete, Finished recover.

**À dire.** « RECOVER applique le niveau 1, puis rejoue les journaux jusqu’à la facture 581587. »

**Darija.** RECOVER kay-zid novembre w décembre mn les journaux.

**Si ça bloque.** `RMAN-06054` : un journal archivé manque.

## Étape 13 — Remettre en ligne et contrôler

**Où :** SQL*Plus (`OUVRIR_SQLPLUS.bat`). **Temps conseillé :** 45 s.

```sql
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_ventes ONLINE;
SELECT tablespace_name, status FROM dba_tablespaces WHERE tablespace_name = 'TBS_VENTES';
SELECT * FROM v$recover_file;
SELECT numero, COUNT(*) AS lignes, SUM(montant) AS montant_gbp, ROUND(SUM(montant) * 13.16, 2) AS montant_mad FROM boutique.lignes WHERE numero = '581587' GROUP BY numero;
ALTER SESSION SET CONTAINER = CDB$ROOT;
```

**Pourquoi.** Rouvrir les ventes et chercher la facture témoin.

| Élément | Sens |
|---|---|
| `v$recover_file` | fichiers qui attendent encore une récupération : doit être vide |
| `* 13.16` | conversion en dirhams à l’affichage ; la valeur d’origine reste en GBP |

**Résultat attendu.** ONLINE, no rows selected, facture 581587 : 15 lignes, 3282.76 MAD.

**À dire.** « La facture validée après la dernière sauvegarde est revenue. »

**Darija.** L-facture rj3at : 15 lignes, 3282.76 dirham.

**Si ça bloque.** `ORA-01113` : RECOVER n’a pas été fait.

## Étape 14 — Comparer toutes les données

**Où :** PowerShell. **Temps conseillé :** 1 min 15.

```powershell
docker exec RMAN_G4_V3 bash /labo/scripts/v3/comparer.sh
```

**Pourquoi.** Une facture ne suffit pas : on relit toutes les lignes dans Oracle et on les compare une par une à la référence.

| Élément | Sens |
|---|---|
| `identiques / modifiées / manquantes / ajoutées` | résultat pour chaque table |
| `aucun CSV source` | les données viennent seulement de RESTORE et RECOVER |

**Résultat attendu.** 541909 lignes identiques, 0 différence.

**À dire.** « Les 541 909 lignes sont identiques : aucune vente validée n’est perdue. »

**Darija.** Qarenna ga3 les lignes : ma da3 walou, ma tbeddel walou.

**Si ça bloque.** « DIFFERENCES » : les premières lignes différentes sont affichées.


## Après la démonstration
- Bouton **Rapport PDF** (page Reprise après incident) : preuves, durées, avant/après.
- **Nouvelle démonstration** : retire les lots B et C. Le lot A et toutes les sauvegardes restent.

## RPO et RTO en deux phrases
- **RPO** : combien de données on accepte de perdre. Objectif de l'exercice : 0 facture validée.
- **RTO** : combien de temps on accepte d'être arrêté. Objectif de l'exercice : 10 minutes.

L'application affiche à part les objectifs, les durées observées et les pertes mesurées.
