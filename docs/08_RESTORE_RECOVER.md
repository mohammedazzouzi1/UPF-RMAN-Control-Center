# RESTORE et RECOVER

```mermaid
flowchart TD
  A[Panne : fichier introuvable] --> B[RESTORE<br>recopie le niveau 0]
  B --> C[RECOVER<br>applique le niveau 1]
  C --> D[RECOVER<br>rejoue les journaux redo]
  D --> E[ALTER TABLESPACE ONLINE]
  E --> F[Vérifier les 6 clients]
```

| Commande | Ce qu'elle fait | Clients ramenés |
|---|---|---|
| `RESTORE TABLESPACE XEPDB1:TBS_RMAN;` | recopie le fichier depuis la sauvegarde | 1 et 2 |
| `RECOVER TABLESPACE XEPDB1:TBS_RMAN;` | applique le niveau 1 | 3 et 4 |
| (suite du RECOVER) | rejoue les journaux | 5 et 6 |

Ne confondez pas : **RESTORE = remettre le fichier. RECOVER = le remettre à jour.**

![après](../screenshots/demonstration/etats/5_comparaison_finale_clair.png)
