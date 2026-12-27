# Ouvre SQL*Plus ou RMAN dans le conteneur du projet.
param([ValidateSet('sqlplus','rman')][string]$Outil)
. "$PSScriptRoot\commun.ps1"
if (-not (Test-Docker) -or -not (Test-NotreConteneur)) { Write-Host 'Lancez d''abord START_RMAN.ps1.'; return }
if ($Outil -eq 'sqlplus') { docker exec -it $Conteneur sqlplus / as sysdba } else { docker exec -it $Conteneur rman target / }
