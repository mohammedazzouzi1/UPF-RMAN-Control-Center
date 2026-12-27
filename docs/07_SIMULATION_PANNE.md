# Simulation de panne

La panne **renomme** un seul fichier du laboratoire : `tbs_rman01.dbf` devient `tbs_rman01.PANNE`. Rien n'est supprimé.

## Conditions obligatoires
Base en ARCHIVELOG, sauvegardes de niveau 0 et 1, tablespace en ligne, aucun ancien fichier `.PANNE`.

## Dans l'interface
Page **Simulation de panne** → « Simuler une panne » → confirmer. Elle lance dans l'ordre : relecture des sauvegardes (niveaux 0 et 1) et des journaux, OFFLINE, renommage, constat de l'erreur.

## À la main
Étapes 10 à 13 de [la démonstration](06_DEMONSTRATION_COMPLETE.md).

`mv -nv` ne remplace jamais un ancien fichier `.PANNE`. Si rien ne s'affiche, le renommage n'a pas eu lieu : lancez `RESET_LAB.ps1`.

## Les erreurs voulues
| Code | Sens simple |
|---|---|
| ORA-01157 | Oracle ne peut pas ouvrir le fichier |
| ORA-01110 | indique quel fichier |
| ORA-00376 | le fichier ne peut pas être lu |

![panne](../screenshots/demonstration/etats/2_pendant_panne_simulation_clair.png)

**Phrase clé :** « Les données sont indisponibles, mais pas perdues : nous avons les sauvegardes et les journaux. »
