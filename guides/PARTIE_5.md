# Partie 5 — RESTORE, RECOVER et vérification finale

Étapes 14 à 16 du mode pédagogique. Le groupe choisit librement qui présente cette partie.

## Notions à maîtriser
RESTORE, RECOVER, vérification des données.

## Manipulations et commandes
### Étape 14 — Restaurer le fichier (RMAN)
```text
RESTORE TABLESPACE XEPDB1:TBS_RMAN;
```
Recopier le fichier depuis la sauvegarde de niveau 0.

- **À dire :** « RESTORE recrée le fichier à partir de la sauvegarde. »
- **Darija :** RESTORE kay-rje3 l-fichier mn l-backup.

### Étape 15 — Récupérer les changements (RMAN)
```text
RECOVER TABLESPACE XEPDB1:TBS_RMAN;
```
Appliquer le niveau 1 puis les journaux redo.

- **À dire :** « RECOVER applique la sauvegarde de niveau 1 et les journaux. »
- **Darija :** RECOVER kay-zid ga3 li tbeddel mora l-backup.

### Étape 16 — Remettre en ligne et vérifier les six clients (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
ALTER TABLESPACE tbs_rman ONLINE;
SELECT * FROM rman_demo.clients ORDER BY id;
SELECT * FROM v$recover_file;
```
Prouver que rien n'est perdu.

- **À dire :** « Les six clients sont récupérés, sans aucune perte. »
- **Darija :** Rj3ou les 6 clients kif ma kanou qbel l-panne, ma da3 ta enregistrement.

## Questions possibles
### Différence entre niveau 0 et complète ?
Mêmes blocs, mais seule la niveau 0 peut servir de base aux niveaux 1.

*Darija :* Nefs l-blocs, walakin ghir niveau 0 li t9der tbni 3lih niveau 1.

### À quoi sert VALIDATE ?
Vérifier que la sauvegarde est lisible, sans rien restaurer.

*Darija :* Kan-t2ekkdou belli l-backup salih bla ma nrj3ou walo.

### Différence entre redo log et journal archivé ?
Le redo log est réutilisé en boucle ; le journal archivé est sa copie gardée.

*Darija :* Redo kayt3awed, l-archive hiya l-copie li kat-bqa.

## Apprendre toute la démonstration
Suivre [les 16 étapes](../docs/06_DEMONSTRATION_COMPLETE.md) ou le **mode apprentissage** de l'application, au moins deux fois du début à la fin, puis une fois en **mode manuel**.

## Nouveau en V3.1
Pendant la démonstration Entreprise, garder la vue **Avant / après** (touche 2) à l'écran. Elle suit les terminaux et montre l'état des ventes au niveau 0, au niveau 1 et après RECOVER. À lire : [supervision en direct](../docs/19_SUPERVISION_DIRECT.md) et [les 14 étapes](../docs/15_DEMONSTRATION_ENTREPRISE.md).
