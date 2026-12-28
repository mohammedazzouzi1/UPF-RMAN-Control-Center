# Guide b darija

## L-fikra f jouj stoura
Kan-dirou backup l-data, mn be3d kan-khesrou fichier b 3mda, w kan-rj3ouh b RMAN bla ma ykhes walo.

## Les mots
| Mot | B darija |
|---|---|
| instance | l-programme dyal Oracle li khddam f la mémoire |
| datafile | l-fichier li fih data |
| redo log | daftar li kayktb fih Oracle kolchi li kaytbeddel |
| ARCHIVELOG | Oracle kaykhbbi copie dyal daftar qbel ma ymse7ha |
| RMAN | l-outil dyal backup w restauration |
| RESTORE | rje3 l-fichier |
| RECOVER | zid fih li tbeddel |

## Les 16 étapes
**1. Vérifier le point de départ** — Kan-t2ekkdou belli l-base f ARCHIVELOG w ma kayn walou qdim.

**2. Créer le tablespace de démonstration** — Sawbna blassa khassa b les données dyalna, f fichier wa7ed.

**3. Créer l'utilisateur RMAN_DEMO** — Had l-compte ghir moul table, ma 3ndou mot de passe.

**4. Créer la table CLIENTS** — Table fiha l-id, smiya, w f ach mn marhala tzadet.

**5. Insérer les clients 1 et 2** — Zdna Amine w Sara w dernna COMMIT bach ytsajlou.

**6. Sauvegarde de niveau 0** — Niveau 0 hiya l-copie l-kamla, l-assas.

**7. Insérer les clients 3 et 4** — Jdad mora niveau 0.

**8. Sauvegarde de niveau 1** — Niveau 1 kat-copier ghir li tbeddel.

**9. Insérer les clients 5 et 6, puis archiver le journal** — Omar w Nora ma kaynin f 7ta backup : ghadi yrj3ou b les archives.

**10. Valider les sauvegardes avant la panne** — Qbel ma n-khesrou chi 7aja, kan-t2ekkdou belli l-backup khddam.

**11. Contrôler le fichier puis mettre le tablespace hors ligne** — Kan-chofou l-fichier w chkoun fih, 3ad kan-tfiw l-tablespace.

**12. Simuler la panne (renommer le fichier)** — Bddelna smiyt l-fichier, bhal ila tms7, walakin nqdrou nrj3ouh.

**13. Constater l'erreur Oracle** — Oracle ma lqach l-fichier : hadi hiya l-panne.

**14. Restaurer le fichier** — RESTORE kay-rje3 l-fichier mn l-backup.

**15. Récupérer les changements** — RECOVER kay-zid ga3 li tbeddel mora l-backup.

**16. Remettre en ligne et vérifier les six clients** — Rj3ou les 6 clients kif ma kanou qbel l-panne, ma da3 ta enregistrement.

## La vue Avant / après (V3.1)
**Niveau 0** — L-écran kaywerri ch7al kan f la boutique mlli derna niveau 0 : 431 673 ligne.

**Niveau 0 + niveau 1** — Mora novembre : 516 384 ligne. Hadchi howa li n9edrou nrej3ouh ghir b les sauvegardes.

**Lot C** — 25 525 ligne w 1 015 facture ma kaynin f 7ta sauvegarde. Ghir les journaux redo homa li kayrej3ouhom.

**En direct** — Hadchi li Oracle kay9ra daba. Ila l-tablespace OFFLINE, ma kan-werriw 7ta chiffre, 7it ma n9edrouch n9rawh.

**Les couleurs** — L-7mer : ma mwjoudch. L-limouni : mazal khassou yrje3 wla yt-vérifia. L-khder : rje3 w t-vérifia ligne b ligne.

**L'heure** — Oracle 3andou sa3a zayda, 7it l-image dyalo 9dima. L-application katwerri l-heure dyal l-PC. Data ma tbedlatch.
