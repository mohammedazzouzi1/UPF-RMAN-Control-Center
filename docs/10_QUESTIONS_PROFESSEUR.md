# Questions probables du professeur

### Que veut dire RMAN ?
Recovery Manager : l’outil d’Oracle pour sauvegarder et restaurer.

*Darija :* RMAN howa l-outil dyal Oracle li kaydir backup w kayrje3 l-base.

### Pourquoi ARCHIVELOG ?
Pour garder les journaux et récupérer les changements faits après la sauvegarde.

*Darija :* Bach nkhebbiw l-journaux w nrj3ou koulchi li tzad mora l-backup.

### Différence entre redo log et journal archivé ?
Le redo log est réutilisé en boucle ; le journal archivé est sa copie gardée.

*Darija :* Redo kayt3awed, l-archive hiya l-copie li kat-bqa.

### Différence entre RESTORE et RECOVER ?
RESTORE recopie le fichier ; RECOVER rejoue les changements.

*Darija :* RESTORE kayrje3 l-fichier, RECOVER kayzid li tbeddel.

### Différence entre niveau 0 et complète ?
Mêmes blocs, mais seule la niveau 0 peut servir de base aux niveaux 1.

*Darija :* Nefs l-blocs, walakin ghir niveau 0 li t9der tbni 3lih niveau 1.

### Différentiel ou cumulatif ?
Différentiel : depuis le dernier niveau 1 ou 0. Cumulatif : depuis le dernier niveau 0.

*Darija :* Différentiel mn akhir backup, cumulatif mn akhir niveau 0.

### À quoi sert la FRA ?
Un dossier géré par Oracle pour les sauvegardes et journaux, avec une taille maximale : 20 Go dans notre laboratoire.

*Darija :* Blassa li fiha l-backups w l-archives, 3andha taille maximale : 20 Go.

### Que contient le control file ?
La description de la base et le catalogue des sauvegardes RMAN.

*Darija :* Fih l-ma3loumat 3la l-base w 3la l-backups.

### Pourquoi sauvegarder avant et après ARCHIVELOG ?
Avant : sécurité avant de changer. Après : les anciennes sauvegardes ne suffisent pas pour la nouvelle stratégie.

*Darija :* Qbel bach nkounou mhmiyin, mora 7it tbeddel l-mode.

### Pourquoi un tablespace dédié ?
La panne ne touche que nos données.

*Darija :* L-panne kat-mess ghir data dyalna.

### Que se passe-t-il sans ARCHIVELOG ?
On revient seulement à la dernière sauvegarde : les changements suivants sont perdus.

*Darija :* Ghadi nkhesrou li tzad mora l-backup.

### Pourquoi les clients 5 et 6 reviennent-ils ?
Ils sont dans les journaux redo, que RECOVER rejoue.

*Darija :* 7it kaynin f redo, w RECOVER kay3awed yqrahom.

### À quoi sert VALIDATE ?
Vérifier que la sauvegarde est lisible, sans rien restaurer.

*Darija :* Kan-t2ekkdou belli l-backup salih bla ma nrj3ou walo.

### La base s’arrête-t-elle pendant la panne ?
Non, seul TBS_RMAN est hors ligne.

*Darija :* La, ghir TBS_RMAN li msdoud.

### RESTORE … VALIDATE relit-il aussi le niveau 1 ?
Non : ici il relit le niveau 0, celui que RESTORE utilisera. Nous ajoutons VALIDATE BACKUPSET avec les deux numéros pour relire aussi le niveau 1, que RECOVER utilisera.

*Darija :* La, kay9ra ghir niveau 0. VALIDATE BACKUPSET b jouj nmari kay9ra 7ta niveau 1.

### Comment prouvez-vous que la récupération a réussi ?
Le fichier a vraiment été perdu, RESTORE puis RECOVER sont terminés, le tablespace est ONLINE, V$RECOVER_FILE est vide et les six lignes sont identiques à la référence.

*Darija :* L-fichier tkhser, RESTORE w RECOVER salaw, tablespace ONLINE, w les 6 lignes kif kif.
