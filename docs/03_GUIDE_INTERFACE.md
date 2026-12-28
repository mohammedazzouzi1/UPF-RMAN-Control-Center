# Guide de l'interface

En haut de la barre latérale, choisissez **Entreprise** ou **Pédagogique**.

## Mode Entreprise
| Page | Utilité | Capture |
|---|---|---|
| Boutique | chiffres réels, courbe, produits, pays, recherche de facture | ![boutique](../screenshots/entreprise/01_boutique_clair.png) |
| Reprise après incident | chronologie, actions, avant/après, objectifs, durées et pertes, PDF | ![reprise](../screenshots/entreprise/02_reprise_clair.png) |
| Mode apprentissage | 14 étapes avec français, darija et phrase à dire | ![apprentissage](../screenshots/entreprise/03_mode_apprentissage_clair.png) |
| Commandes et journaux | commandes, résultats et historique | ![commandes](../screenshots/entreprise/06_commandes_clair.png) |

Tous les montants sont en dirhams (MAD), au taux fixe de Bank Al-Maghrib : voir [les données](16_DONNEES.md).

**Facture témoin en deux actions :** page Boutique, puis bouton « Facture témoin ».

Pendant la panne, tous les chiffres affichent « Indisponible ». Le dernier état connu est marqué « Historique » avec son heure.

![panne](../screenshots/entreprise/05_panne_boutique_clair.png)

En présentation : **1** Étape, **2** Avant / après, **3** Facture et bilan.

### La vue Avant / après (V3.1)
| Zone | Ce qu'elle montre |
|---|---|
| En haut | la chronologie, avec l'heure de chaque opération et l'état de la synchronisation |
| Au milieu | avant la panne, niveau 0, niveau 0 + niveau 1, lot C, en direct, après RECOVER, différence finale |
| En bas à gauche | les états d'Oracle, ou la comparaison des cinq tables |
| En bas à droite | le journal en direct : cliquer sur un événement pour lire la commande et l'explication |

Il n'y a rien à cliquer : l'écran suit SQL*Plus, RMAN et PowerShell. Explication complète : [supervision en direct](19_SUPERVISION_DIRECT.md).

![niveau 1 et lot C](../screenshots/supervision/05_lot_C.png)

![après la comparaison](../screenshots/supervision/15_bilan_final.png)

**Heure affichée.** C'est l'heure du PC. L'image Oracle garde une heure de plus, car elle date d'avant le retour du Maroc à GMT (20 septembre 2026). Les données ne sont pas modifiées.

## Mode Pédagogique (six clients)
Les captures ci-dessous viennent de la V2.2 ; ces pages n'ont pas changé.

| Page | Utilité | Capture |
|---|---|---|
| Tableau de bord | état réel, architecture animée, FRA, historique | ![tableau](../screenshots/interface/mode_clair/01_Tableau_de_bord.png) |
| Clients | trois groupes, ajout, modification, suppression, recherche | ![clients](../screenshots/interface/mode_clair/02_Clients.png) |
| Sauvegardes | commandes, résultat propre à chaque opération, schéma des blocs (illustration) | ![sauvegardes](../screenshots/interface/mode_clair/03_Sauvegardes.png) |
| Simulation de panne | conditions, erreur Oracle réelle | ![panne](../screenshots/demonstration/etats/2_pendant_panne_simulation_clair.png) |
| Récupération | chronologie, bilan, comparaison | ![recuperation](../screenshots/demonstration/etats/4_apres_restauration_clair.png) |
| Mode apprentissage | 16 étapes avec français, darija et phrase à dire | ![apprentissage](../screenshots/interface/mode_clair/06_Mode_apprentissage.png) |
| Commandes et journaux | recherche, filtres, plein écran | ![commandes](../screenshots/interface/mode_clair/07_Commandes_et_journaux.png) |

## En haut de l'écran
- **Mode interface** : les boutons agissent. **Mode manuel** : vous tapez dans les terminaux, l'écran suit.
- Thème clair ou sombre.
- **Présentation** : plein écran, sans barre latérale, sans darija ni notes. Touches ← → (étapes), 1 2 3 (Étape, Schéma, Clients), Échap (quitter). Les commandes longues passent à la ligne entre deux clauses ; « Copier » donne toujours la commande exacte.

## Une étape est validée seulement sur preuve
| Statut | Sens |
|---|---|
| Vert « Validée » | l'application a trouvé une preuve Oracle de cette démonstration |
| Orange « À confirmer » | la preuve manque ; la raison est écrite et vous pouvez continuer |
| Gris « En attente » | pas encore fait |

Les preuves des étapes sensibles, au bouton comme au terminal :

| Étape | Preuve demandée |
|---|---|
| 10 | RMAN a relu en entier le niveau 0 **et** le niveau 1 du fichier actuel, avant la panne |
| 12 | `tbs_rman01.PANNE` est bien l'ancien `tbs_rman01.dbf` (même numéro interne de fichier) |
| 13 | Oracle a noté dans son journal d'alerte le refus de la remise en ligne (ORA-01157) |
| 16 | six clients prévus, fichier perdu, RESTORE puis RECOVER, ONLINE, rien à récupérer, lignes identiques |

Si les données changent après la vérification, le bilan reste affiché avec son heure, en orange : « Données modifiées depuis la vérification ». La comparaison est toujours refaite sur les lignes actuelles.

La durée « de la détection de la panne à la vérification » commence quand l'application voit le tablespace hors ligne. Le temps RESTORE + RECOVER est donné à part.

## Une démonstration = une session
Une nouvelle session commence quand le laboratoire est réinitialisé, par l'application, `RESET_LAB.ps1` ou un terminal. Les pages ne montrent que les résultats de la session en cours. Les anciens sont dans **Commandes et journaux**, sous « Historique ».

## Lire les couleurs
| Couleur | Sens |
|---|---|
| Vert « réussie » | la commande a fonctionné |
| Orange « Erreur attendue confirmée » | l'erreur voulue de l'étape 13 a bien été obtenue, avec son explication |
| Rouge « échec » | erreur imprévue : lire le message |

## Étape 16 : les preuves
Tablespace ONLINE, six clients, `6 rows selected`, `V$RECOVER_FILE` et comparaison avant/après sont affichés ensemble. Si vous avez travaillé dans un terminal, l'écran indique « lu par l'application » au lieu de « sortie SQL*Plus ».

![étape 16](../screenshots/demonstration/presentation/etape16_verification_1920x1080.png)
