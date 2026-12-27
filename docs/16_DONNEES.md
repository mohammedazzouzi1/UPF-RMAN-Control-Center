# Les données : UCI Online Retail

**Source.** D. Chen (2015), *Online Retail*, UCI Machine Learning Repository, [DOI 10.24432/C5BW33](https://doi.org/10.24432/C5BW33), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Ventes réelles d'un site britannique de cadeaux, du 01/12/2010 au 09/12/2011.

Le fichier officiel est fourni dans `donnees/source/online_retail.zip`. Son empreinte SHA-256 est contrôlée avant chaque préparation. Internet n'est donc pas nécessaire. Avec un autre exemplaire : `python donnees\preparer.py chemin.zip` (refusé s'il est différent).

## Quatre comptes à ne pas confondre
| Lignes | Factures | Clients identifiés | Produits et services |
|---|---|---|---|
| 541 909 | 25 900 | 4 372 | 4 070 |

Une facture a plusieurs lignes. Un client a plusieurs factures.

## Les trois lots
| Lot | Période | Factures | Lignes | Montant net d'origine (GBP) | Affiché |
|---|---|---|---|---|---|
| A | décembre 2010 à octobre 2011 | 21 423 | 431 673 | 7852323.674 | 103 336 579,55 MAD |
| B | novembre 2011 | 3 462 | 84 711 | 1461756.25 | 19 236 712,25 MAD |
| C | décembre 2011 | 1 015 | 25 525 | 433668.01 | 5 707 071,01 MAD |
| **Total** | | **25 900** | **541 909** | **9747747.934** | **128 280 362,81 MAD** |

Une facture n'est jamais coupée : elle va entière dans le lot de sa première ligne.

## Anomalies réelles, toutes conservées
| Cas | Nombre |
|---|---|
| Lignes sans client | 135 080 |
| Lignes sans description | 1 454 |
| Lignes a quantite negative | 10 624 |
| Factures d annulation (C) | 3 836 |
| Factures d ajustement (A) | 3 |
| Lignes a prix nul | 2 515 |
| Lignes a prix negatif | 2 |
| Repetitions exactes conservees | 5 268 |
| Factures a plusieurs horaires | 43 |
| Codes differant seulement par la casse | 112 |
| Lignes rejetees | 0 |

## Transformations
- Le numéro de ligne du classeur devient `ligne_id` : identifiant stable, même pour les répétitions.
- `536365.0` redevient `536365`. Les dates Excel deviennent des dates Oracle. Les prix restent décimaux, en livres (GBP).
- Un client reçoit le pays de sa première facture. La facture garde son propre pays.
- Un produit reçoit la description la plus fréquente du lot où il apparaît. **La description et le prix d'origine restent sur chaque ligne.**
- `C` au début du numéro : annulation. `A` : ajustement comptable.
- Le montant (quantité × prix) est calculé par Oracle. Ventes positives, retours et net signé sont séparés.
- Aucun paiement ni stock n'est inventé.

## Montants en dirhams (MAD)
Oracle garde les montants d'origine en livres sterling. **Aucune donnée n'est modifiée.** L'application convertit seulement à l'affichage.

| Élément | Valeur |
|---|---|
| Taux fixe | 1 GBP = 13,16 MAD |
| Source | [Bank Al-Maghrib, cours de référence, moyen](https://www.bkam.ma/Marches/Principaux-indicateurs/Marche-des-changes/Cours-de-change/Cours-de-reference) |
| Date du cours | 24/12/2026, le dernier publié lors de la consultation |
| Consulté le | 27/12/2026 |
| Fichier | `donnees/taux_mad.json`, seule source du taux pour l'application et le PDF |

- **Pourquoi un taux fixe ?** Pour travailler sans Internet et retrouver les mêmes chiffres à chaque démonstration.
- **Limite à dire honnêtement :** les ventes datent de 2010-2011. Le montant en MAD est un équivalent au cours du 24/12/2026, pas la valeur de l'époque.
- **Un seul arrondi :** le montant exact est converti, puis arrondi au centime. La somme des lignes arrondies d'une facture peut donc différer de quelques centimes du total. Pour la facture 581587 : 3 282,78 en additionnant les lignes, 3 282,76 pour le total exact.
- **Avant / après :** la comparaison porte sur les montants d'origine, sans arrondi. Les montants en MAD sont donc identiques aussi.
- Au terminal, les deux colonnes `MONTANT_GBP` et `MONTANT_MAD` sont affichées.

Pour changer le taux : modifier `donnees/taux_mad.json`, puis `scripts/v3/facture_temoin.sql` et `scripts/v3/en_ligne.sql`. `python tests/test_devise.py` signale un oubli.

## Tables
```mermaid
erDiagram
  CLIENTS ||--o{ FACTURES : passe
  FACTURES ||--|{ LIGNES : contient
  PRODUITS ||--o{ LIGNES : concerne
```

## Taille
Mesurée après chargement complet : 71 Mo de tables et d'index. Le fichier `ventes01.dbf` a donc été fixé à 200 Mo. `FORCE LOGGING` garantit que chaque changement est dans le redo.

## La facture témoin
581587, France, client 12680, 15 lignes, 3 282,76 MAD (249.45 GBP d'origine). C'est la toute dernière vente du fichier, donc dans le lot C.
