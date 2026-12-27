# Prépare une nouvelle démonstration. Par défaut : mode Entreprise. Toutes les sauvegardes sont conservées.
param([switch]$Oui, [switch]$Pedagogique)
. "$PSScriptRoot\scripts\powershell\commun.ps1"
Start-DockerSiBesoin
if (-not (Test-NotreConteneur)) { throw 'Le conteneur n''existe pas. Lancez .\INSTALL.ps1' }
$quoi = if ($Pedagogique) { 'le tablespace TBS_RMAN, l''utilisateur RMAN_DEMO et les six clients de démonstration' } else { 'les ventes des lots B et C (novembre et décembre 2011) et la copie ventes01.PANNE. Le lot A reste' }
if (-not $Oui) {
    Write-Host "Cette opération retire $quoi ($Conteneur)." -ForegroundColor Yellow
    if ((Read-Host 'Tapez OUI pour confirmer') -cne 'OUI') { Write-Host 'Annulé : rien n''a été modifié.'; return }
}
Test-Memoire
docker start $Conteneur | Out-Null
Wait-Base
if ($Pedagogique) { docker exec $Conteneur bash /labo/scripts/run.sh reinitialiser } else { docker exec $Conteneur bash /labo/scripts/v3/nouvelle_session.sh }
if ($LASTEXITCODE -ne 0) { throw 'La préparation a échoué : lisez le message ci-dessus.' }
Write-Host 'Prêt pour une nouvelle démonstration.' -ForegroundColor Green
