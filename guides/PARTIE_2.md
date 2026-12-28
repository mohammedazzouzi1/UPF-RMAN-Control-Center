# Partie 2 — Stratégie de sauvegarde RMAN (niveaux 0 et 1)

Étapes 5 à 8 du mode pédagogique. Le groupe choisit librement qui présente cette partie.

## Notions à maîtriser
types de sauvegarde, niveau 0 et 1, FRA, control file, rétention.

## Manipulations et commandes
### Étape 5 — Insérer les clients 1 et 2 (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (1,'Amine','avant niveau 0');
INSERT INTO rman_demo.clients VALUES (2,'Sara','avant niveau 0');
COMMIT;
SELECT * FROM rman_demo.clients ORDER BY id;
```
Ces deux lignes seront contenues dans la sauvegarde de niveau 0.

- **À dire :** « Deux clients sont validés avant la première sauvegarde. »
- **Darija :** Zdna Amine w Sara w dernna COMMIT bach ytsajlou.

### Étape 6 — Sauvegarde de niveau 0 (RMAN)
```text
BACKUP INCREMENTAL LEVEL 0 TABLESPACE XEPDB1:TBS_RMAN TAG 'DEMO_N0';
```
C'est la sauvegarde de base : elle contient tous les blocs utilisés.

- **À dire :** « Je fais la sauvegarde de base de niveau 0. »
- **Darija :** Niveau 0 hiya l-copie l-kamla, l-assas.

### Étape 7 — Insérer les clients 3 et 4 (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (3,'Yassine','avant niveau 1');
INSERT INTO rman_demo.clients VALUES (4,'Imane','avant niveau 1');
COMMIT;
```
Créer des changements après le niveau 0.

- **À dire :** « J'ajoute deux clients après la sauvegarde de base. »
- **Darija :** Jdad mora niveau 0.

### Étape 8 — Sauvegarde de niveau 1 (RMAN)
```text
BACKUP INCREMENTAL LEVEL 1 TABLESPACE XEPDB1:TBS_RMAN TAG 'DEMO_N1';
```
Sauvegarder seulement les blocs changés depuis le niveau 0.

- **À dire :** « Le niveau 1 ne copie que les blocs modifiés. »
- **Darija :** Niveau 1 kat-copier ghir li tbeddel.

## Questions possibles
### Pourquoi ARCHIVELOG ?
Pour garder les journaux et récupérer les changements faits après la sauvegarde.

*Darija :* Bach nkhebbiw l-journaux w nrj3ou koulchi li tzad mora l-backup.

### Différentiel ou cumulatif ?
Différentiel : depuis le dernier niveau 1 ou 0. Cumulatif : depuis le dernier niveau 0.

*Darija :* Différentiel mn akhir backup, cumulatif mn akhir niveau 0.

### À quoi sert la FRA ?
Un dossier géré par Oracle pour les sauvegardes et journaux, avec une taille maximale.

*Darija :* Blassa li fiha l-backups w l-archives, 3andha taille maximale.

### Que contient le control file ?
La description de la base et le catalogue des sauvegardes RMAN.

*Darija :* Fih l-ma3loumat 3la l-base w 3la l-backups.

## Apprendre toute la démonstration
Suivre [les 16 étapes](../docs/06_DEMONSTRATION_COMPLETE.md) ou le **mode apprentissage** de l'application, au moins deux fois du début à la fin, puis une fois en **mode manuel**.

## Nouveau en V3.1
Pendant la démonstration Entreprise, garder la vue **Avant / après** (touche 2) à l'écran. Elle suit les terminaux et montre l'état des ventes au niveau 0, au niveau 1 et après RECOVER. À lire : [supervision en direct](../docs/19_SUPERVISION_DIRECT.md) et [les 14 étapes](../docs/15_DEMONSTRATION_ENTREPRISE.md).
