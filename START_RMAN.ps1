# Lance le laboratoire : Docker, base Oracle, serveur local, navigateur.
param([switch]$SansNavigateur)
. "$PSScriptRoot\scripts\powershell\commun.ps1"
Set-Location $Racine
$venv = Join-Path $Racine 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path '.env') -or -not (Test-Path $venv)) { throw 'Le projet n''est pas installé. Lancez d''abord .\INSTALL.ps1' }
Start-DockerSiBesoin
if (-not (Test-NotreConteneur)) { throw 'Le conteneur n''existe pas. Lancez .\INSTALL.ps1' }
Test-Memoire
docker start $Conteneur | Out-Null
if ($LASTEXITCODE -ne 0) { throw 'Le conteneur n''a pas démarré.' }
Write-Host 'Attente de la base Oracle...'
Wait-Base
$s = Get-ServeurLocal
if ($s -and -not $s.Nous) { throw "Le port $PortApp est utilisé par un autre programme. Changez APP_PORT dans .env." }
if (-not $s) {
    New-Item -ItemType Directory -Force data | Out-Null
    $app = Join-Path $Racine 'backend\app.py'
    Start-Process $venv "`"$app`"" -WorkingDirectory (Join-Path $Racine 'backend') -WindowStyle Hidden `
        -RedirectStandardOutput (Join-Path $Racine 'data\serveur.log') -RedirectStandardError (Join-Path $Racine 'data\serveur_erreurs.log')
    $n = 0; while (-not (Get-ServeurLocal)) { Start-Sleep 1; if (++$n -ge 60) { throw 'Le serveur n''a pas démarré : voir data\serveur_erreurs.log' } }
}
Write-Host "`nRMAN Control Center : http://127.0.0.1:$PortApp" -ForegroundColor Green
Write-Host "Mot de passe administrateur (créé sur cet ordinateur) : $(Join-Path $Racine 'data\MOT_DE_PASSE_ADMIN.txt')"
if (-not $SansNavigateur) { Start-Process "http://127.0.0.1:$PortApp" }
