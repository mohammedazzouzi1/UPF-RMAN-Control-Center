# Arrête l'interface et le conteneur de CE projet. Les données et les sauvegardes sont conservées.
param([switch]$GarderBase)
. "$PSScriptRoot\scripts\powershell\commun.ps1"
$s = Get-ServeurLocal
if ($s -and $s.Nous) { Stop-Process -Id $s.Id -Force; Write-Host 'Interface arrêtée.' }
elseif ($s) { Write-Host "Le port $PortApp appartient à un autre programme : rien n'est arrêté." }
else { Write-Host 'L''interface n''était pas lancée.' }
if (-not $GarderBase -and (Test-Docker) -and (Test-NotreConteneur)) {
    Write-Host 'Arrêt propre d''Oracle...'
    docker stop -t 120 $Conteneur | Out-Null
    Write-Host "Conteneur $Conteneur arrêté (données conservées)."
}
