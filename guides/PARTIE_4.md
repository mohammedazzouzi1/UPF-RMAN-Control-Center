# Partie 4 — Simulation de la panne et erreurs Oracle

Étapes 11 à 13 du mode pédagogique. Le groupe choisit librement qui présente cette partie.

## Notions à maîtriser
conditions avant panne, OFFLINE IMMEDIATE, codes ORA.

## Manipulations et commandes
### Étape 11 — Contrôler le fichier puis mettre le tablespace hors ligne (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
SELECT file_name FROM dba_data_files WHERE tablespace_name = 'TBS_RMAN';
SELECT owner, segment_name FROM dba_segments WHERE tablespace_name = 'TBS_RMAN';
ALTER TABLESPACE tbs_rman OFFLINE IMMEDIATE;
```
Vérifier qu'on va toucher le bon fichier, qui contient seulement nos objets.

- **À dire :** « Je vérifie que seul notre objet est concerné, puis je mets le tablespace hors ligne. »
- **Darija :** Kan-chofou l-fichier w chkoun fih, 3ad kan-tfiw l-tablespace.

### Étape 12 — Simuler la panne (renommer le fichier) (PS)
```text
docker exec RMAN_G4_V3 mv -nv /opt/oracle/oradata/XE/XEPDB1/tbs_rman01.dbf /opt/oracle/oradata/XE/XEPDB1/tbs_rman01.PANNE
```
Simuler la perte du fichier sans rien détruire.

- **À dire :** « Je simule la perte du fichier de données. »
- **Darija :** Bddelna smiyt l-fichier, bhal ila tms7, walakin nqdrou nrj3ouh.

### Étape 13 — Constater l'erreur Oracle (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_rman ONLINE;
SELECT * FROM rman_demo.clients;
```
Montrer au professeur que la panne est réelle.

- **À dire :** « Oracle signale qu'il ne trouve plus le fichier de données. »
- **Darija :** Oracle ma lqach l-fichier : hadi hiya l-panne.

## Questions possibles
### Que se passe-t-il sans ARCHIVELOG ?
On revient seulement à la dernière sauvegarde : les changements suivants sont perdus.

*Darija :* Ghadi nkhesrou li tzad mora l-backup.

### La base s’arrête-t-elle pendant la panne ?
Non, seul TBS_RMAN est hors ligne.

*Darija :* La, ghir TBS_RMAN li msdoud.

### Pourquoi les clients 5 et 6 reviennent-ils ?
Ils sont dans les journaux redo, que RECOVER rejoue.

*Darija :* 7it kaynin f redo, w RECOVER kay3awed yqrahom.

## Apprendre toute la démonstration
Suivre [les 16 étapes](../docs/06_DEMONSTRATION_COMPLETE.md) ou le **mode apprentissage** de l'application, au moins deux fois du début à la fin, puis une fois en **mode manuel**.

## Nouveau en V3.1
Pendant la démonstration Entreprise, garder la vue **Avant / après** (touche 2) à l'écran. Elle suit les terminaux et montre l'état des ventes au niveau 0, au niveau 1 et après RECOVER. À lire : [supervision en direct](../docs/19_SUPERVISION_DIRECT.md) et [les 14 étapes](../docs/15_DEMONSTRATION_ENTREPRISE.md).
