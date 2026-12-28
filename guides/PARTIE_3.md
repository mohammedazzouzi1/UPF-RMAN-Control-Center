# Partie 3 — Interface Web, synchronisation et validation des sauvegardes

Étapes 9 et 10 du mode pédagogique. Le groupe choisit librement qui présente cette partie.

## Notions à maîtriser
synchronisation Web/terminal, VALIDATE, COMMIT, sécurité de l’application.

## Manipulations et commandes
### Étape 9 — Insérer les clients 5 et 6, puis archiver le journal (SQL)
```text
ALTER SESSION SET CONTAINER = XEPDB1;
INSERT INTO rman_demo.clients VALUES (5,'Omar','apres les sauvegardes');
INSERT INTO rman_demo.clients VALUES (6,'Nora','apres les sauvegardes');
COMMIT;
ALTER SESSION SET CONTAINER = CDB$ROOT;
ALTER SYSTEM ARCHIVE LOG CURRENT;
ALTER SESSION SET CONTAINER = XEPDB1;
SELECT * FROM rman_demo.clients ORDER BY id;
```
Ces deux clients ne sont dans aucune sauvegarde : ils seront récupérés grâce aux journaux redo.

- **À dire :** « Les six clients sont validés ; les deux derniers ne sont que dans les journaux. »
- **Darija :** Omar w Nora ma kaynin f 7ta backup : ghadi yrj3ou b les archives.

### Étape 10 — Valider les sauvegardes avant la panne (RMAN)
```text
LIST BACKUP OF TABLESPACE XEPDB1:TBS_RMAN;
RESTORE TABLESPACE XEPDB1:TBS_RMAN VALIDATE;
VALIDATE BACKUPSET <n° niveau 0>, <n° niveau 1>;
RESTORE ARCHIVELOG FROM TIME 'SYSDATE-1/24' VALIDATE;
```
Ne jamais provoquer une panne sans savoir que la sauvegarde est lisible.

- **À dire :** « Je liste les deux niveaux, puis RMAN relit en entier le niveau 0 et le niveau 1 : les deux sauvegardes sont lisibles. »
- **Darija :** Qbel ma n-khesrou chi 7aja, kan-t2ekkdou belli l-backup khddam.

## Questions possibles
### RESTORE … VALIDATE relit-il aussi le niveau 1 ?
Non : ici il relit le niveau 0, celui que RESTORE utilisera. Nous ajoutons VALIDATE BACKUPSET avec les deux numéros pour relire aussi le niveau 1, que RECOVER utilisera.

*Darija :* La, kay9ra ghir niveau 0. VALIDATE BACKUPSET b jouj nmari kay9ra 7ta niveau 1.

### La base s’arrête-t-elle pendant la panne ?
Non, seul TBS_RMAN est hors ligne.

*Darija :* La, ghir TBS_RMAN li msdoud.

### À quoi sert VALIDATE ?
Vérifier que la sauvegarde est lisible, sans rien restaurer.

*Darija :* Kan-t2ekkdou belli l-backup salih bla ma nrj3ou walo.

### Pourquoi sauvegarder avant et après ARCHIVELOG ?
Avant : sécurité avant de changer. Après : les anciennes sauvegardes ne suffisent pas pour la nouvelle stratégie.

*Darija :* Qbel bach nkounou mhmiyin, mora 7it tbeddel l-mode.

## À dire pendant la manipulation (étapes 9 et 10)
« Nous ajoutons Omar et Nora après les deux sauvegardes du tablespace. Je valide les insertions avec COMMIT, puis je demande à Oracle d'archiver le journal courant. Vous voyez maintenant six lignes. Dans RMAN, je liste les deux niveaux, puis RMAN relit en entier le niveau 0 et le niveau 1. Nous vérifierons après RECOVER que les six lignes sont identiques à celles d'avant la panne. »

**بالدارجة**

زدنا عمر ونورا من بعد السوفگارد ديال المستوى 0 و1. درنا COMMIT باش نثبتو التغييرات، ومن بعد طلبنا من Oracle يأرشف الـjournal الحالي. دابا عندنا ستة زبناء. منين غادي نرجعو الملف ونطبقو التغييرات، غادي نقارنو كل سطر باللي كان قبل العطب.

**Attention à l'étape 10 :** les numéros de `VALIDATE BACKUPSET` sont les « BS Key » affichés par `LIST BACKUP` juste avant. Ils changent à chaque démonstration. L'application les écrit toute seule dans la commande.

## Apprendre toute la démonstration
Suivre [les 16 étapes](../docs/06_DEMONSTRATION_COMPLETE.md) ou le **mode apprentissage** de l'application, au moins deux fois du début à la fin, puis une fois en **mode manuel**.

## Nouveau en V3.1
Pendant la démonstration Entreprise, garder la vue **Avant / après** (touche 2) à l'écran. Elle suit les terminaux et montre l'état des ventes au niveau 0, au niveau 1 et après RECOVER. À lire : [supervision en direct](../docs/19_SUPERVISION_DIRECT.md) et [les 14 étapes](../docs/15_DEMONSTRATION_ENTREPRISE.md).
