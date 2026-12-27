# GitHub pour débutants

Le dépôt est **public** : pas besoin de compte ni d'invitation pour le télécharger.

```mermaid
flowchart LR
  A[Ouvrir le lien] --> B[Releases<br>télécharger le ZIP] --> C[Débloquer<br>et extraire] --> D[INSTALLER.bat] --> E[DEMARRER_APPLICATION.bat]
```

## Le plus simple : le ZIP
1. Ouvrir la page du dépôt, puis **Releases** à droite (ou le lien de téléchargement du [README](../README.md)).
2. Télécharger `UPF-RMAN-Control-Center_V3.0.zip`.
3. Clic droit → **Propriétés** → cocher **Débloquer** → OK.
4. Clic droit → **Extraire tout**.

Le bouton vert **Code** → **Download ZIP** marche aussi :

![télécharger le ZIP](images/telecharger_zip.svg)

## Avec Git
[Installer Git](https://git-scm.com/download/win), garder les choix proposés. Dans l'Explorateur, ouvrir le dossier voulu, taper `powershell` dans la barre d'adresse, puis Entrée :

![ouvrir PowerShell](images/ouvrir_powershell.svg)

```powershell
git clone ADRESSE_DU_DEPOT
cd UPF-RMAN-Control-Center
```
L'adresse se copie avec le bouton vert **Code**.

## Recevoir les mises à jour
- Avec Git : `git pull` dans le dossier.
- Avec le ZIP : télécharger la nouvelle release dans un **nouveau** dossier.

Votre base et vos sauvegardes sont dans Docker, pas dans le dossier du projet.

## Proposer une modification
Il faut un compte GitHub gratuit. Sur la page du dépôt : **Fork**, modifier votre copie, puis **Pull request**. Pour signaler un problème : onglet **Issues**, avec le message d'erreur copié.

**Ne publiez jamais** le fichier `.env` ni le dossier `data` : ils contiennent vos mots de passe.

## Erreurs courantes
| Message | Solution |
|---|---|
| `git` n'est pas reconnu | installer Git, puis rouvrir PowerShell |
| `Your local changes would be overwritten` | `git stash`, puis `git pull`, puis `git stash pop` |
| Windows bloque un fichier du ZIP | **Débloquer** le ZIP avant de l'extraire |
