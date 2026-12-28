# Questions possibles sur le mode Entreprise

### Pourquoi la facture revient-elle, alors qu’elle n’est dans aucune sauvegarde ?
Parce que son COMMIT a été écrit dans le redo. RECOVER rejoue ce journal après RESTORE.

*Darija :* 7it COMMIT tkteb f redo, w RECOVER 3awed qrah.

### Et sans le mode ARCHIVELOG ?
On reviendrait à la dernière sauvegarde : les ventes de décembre pourraient être perdues.

*Darija :* Bla ARCHIVELOG nqdrou nkhesrou les ventes dyal décembre.

### Que se passe-t-il s’il manque un journal ?
RECOVER s’arrête avant le trou. C’est pour cela que nous relisons les journaux avant la panne.

*Darija :* RECOVER kay-w9ef 9bel l-journal li na9es.

### Comment savez-vous que rien n’a changé ?
Nous comparons les 541 909 lignes, champ par champ, à une copie figée avant la panne et gardée hors du fichier.

*Darija :* Qarenna ga3 les lignes m3a copie li khebbina qbel l-panne.

### Pourquoi ne pas recharger simplement le fichier CSV ?
Dans une vraie entreprise, les dernières ventes n’existent que dans la base. L’application interdit donc tout nouvel import après la panne.

*Darija :* F charika 7a9i9iya, les ventes kaynin ghir f l-base.

### Quelle différence entre RPO et RTO ?
RPO : perte de données acceptée. RTO : durée d’arrêt acceptée.

*Darija :* RPO ch7al nqdrou nkhesrou, RTO ch7al dyal lwe9t nqdrou nb9aw waqfin.

### Le niveau 1 suffit-il pour restaurer ?
Non. Il contient seulement les blocs changés ; il faut d’abord le niveau 0.

*Darija :* La, khass niveau 0 howa l-lowel.

### Toute la base est-elle arrêtée ?
Non, seulement le tablespace des ventes. SYSTEM, SYSAUX et UNDO ne sont pas touchés.

*Darija :* La, ghir les ventes.

### Pourquoi des dirhams, alors que la boutique est britannique ?
Pour parler avec notre monnaie. Oracle garde les livres d’origine ; l’application affiche l’équivalent avec le cours officiel de Bank Al-Maghrib du 24/12/2026 : 1 GBP = 13,16 MAD.

*Darija :* L-flous f Oracle b la livre, w 7na kan-3erdouha b dirham b taux dyal Bank Al-Maghrib.

### La conversion peut-elle cacher une différence après la récupération ?
Non. Nous comparons les montants d’origine, sans arrondi, ligne par ligne. Le même taux est appliqué avant et après.

*Darija :* La, kan-qarnou l-montant l-asli, machi li m-7ewel.

### Pourquoi 541 909 lignes mais 25 900 factures ?
Une facture contient en moyenne une vingtaine de lignes.

*Darija :* Koul facture fiha bezzaf dyal les lignes.

### Pourquoi le niveau 1 affiche-t-il 516 384 lignes, alors qu’il est petit ?
Le niveau 1 contient seulement les blocs changés. Le nombre montre l’état obtenu avec niveau 0 + niveau 1.

*Darija :* Niveau 1 fih ghir li tbeddel. 516 384 hiya niveau 0 + niveau 1.

### D’où viennent les chiffres de chaque sauvegarde ?
Juste après la sauvegarde, l’application relit la boutique telle qu’elle était à ce moment, avec `AS OF SCN`. C’est une lecture, rien n’est modifié.

*Darija :* Kan-9raw la boutique kif kant f l-we9t dyal la sauvegarde, b AS OF SCN.

### Pourquoi le lot C reste-t-il orange après RECOVER ?
RECOVER est terminé, mais la preuve arrive seulement avec la comparaison de toutes les lignes.

*Darija :* RECOVER sala, walakin l-preuve kat-ji ghir mora la comparaison.

### Pourquoi l’heure d’Oracle est-elle différente de celle du PC ?
L’image Oracle est ancienne : elle ne connaît pas le retour du Maroc à GMT, le 20 septembre 2026. L’application convertit l’heure à l’affichage. Les données gardent l’heure d’Oracle.

*Darija :* L-image dyal Oracle 9dima, 3andha GMT+1. 7na kan-werriw l-heure dyal l-PC, w data ma tbedlatch.
