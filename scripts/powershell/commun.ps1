# Fonctions partagees par les scripts du projet.
$ErrorActionPreference = 'Stop'
$Racine = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$Image = 'container-registry.oracle.com/database/express:21.3.0-xe'

function Get-Reglage($Cle, $Defaut) {
    $env_ = Join-Path $Racine '.env'
    if (Test-Path $env_) {
        foreach ($l in Get-Content $env_) { if ($l -match "^\s*$Cle\s*=\s*(.+?)\s*$") { return $Matches[1] } }
    }
    return $Defaut
}
function Update-Reglages {
    $script:Conteneur = Get-Reglage 'RMAN_CONTAINER' 'RMAN_G4_V3'
    $script:Projet = Get-Reglage 'COMPOSE_PROJECT_NAME' 'upf_rman_v3'
    $script:PortOracle = [int](Get-Reglage 'ORACLE_PORT' '1523')
    $script:PortApp = [int](Get-Reglage 'APP_PORT' '8323')
}
Update-Reglages

# Lance un programme externe sans que ses messages d'erreur interrompent PowerShell 5.1.
function Invoke-Silencieux([scriptblock]$Bloc) {
    $avant = $ErrorActionPreference; $ErrorActionPreference = 'SilentlyContinue'
    try { & $Bloc 2>$null } finally { $ErrorActionPreference = $avant }
}
function Test-Docker { Invoke-Silencieux { docker info --format '{{.ServerVersion}}' | Out-Null }; return $LASTEXITCODE -eq 0 }
function Start-DockerSiBesoin {
    if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker Desktop n''est pas installé. Voir docs\01_INSTALLATION.md.' }
    if (Test-Docker) { return }
    $exe = "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
    if (-not (Test-Path $exe)) { throw 'Démarrez Docker Desktop à la main, puis relancez.' }
    Write-Host 'Démarrage de Docker Desktop...'
    Start-Process $exe
    $n = 0; while (-not (Test-Docker)) { Start-Sleep 5; if (++$n -ge 60) { throw 'Docker Desktop ne répond pas après 5 minutes.' } }
}
# Vrai si le conteneur existe ; arrête tout s'il appartient à un autre projet (on n'y touche jamais).
function Test-NotreConteneur {
    $json = Invoke-Silencieux { docker inspect -f '{{json .Config.Labels}}' $Conteneur }
    if ($LASTEXITCODE -ne 0) { return $false }
    $etiquette = ($json | ConvertFrom-Json).'com.docker.compose.project'
    if ($etiquette -ne $Projet) {
        throw "Un conteneur nommé $Conteneur existe déjà et n'appartient pas à ce projet ($etiquette). Rien n'est modifié. Changez RMAN_CONTAINER, COMPOSE_PROJECT_NAME et ORACLE_PORT dans le fichier .env."
    }
    # Les volumes montes doivent aussi etre ceux de ce projet : jamais ceux d'un autre laboratoire.
    $montages = Invoke-Silencieux { docker inspect -f '{{json .Mounts}}' $Conteneur } | ConvertFrom-Json
    foreach ($v in @(@('/opt/oracle/oradata', "${Projet}_oradata"), @('/opt/oracle/fra', "${Projet}_fra"))) {
        $m = $montages | Where-Object { $_.Destination -eq $v[0] }
        if (-not $m -or $m.Name -ne $v[1]) { throw "Le volume de $($v[0]) est « $($m.Name) » au lieu de « $($v[1]) ». Rien n'est modifié." }
    }
    return $true
}
# Deux bases Oracle demandent trop de memoire sur un PC de 16 Go : on refuse au lieu de risquer un blocage.
function Test-Memoire {
    $autres = @(Invoke-Silencieux { docker ps --filter "ancestor=$Image" --format '{{.Names}}' } | Where-Object { $_ -and $_ -ne $Conteneur })
    $actif = Invoke-Silencieux { docker inspect -f '{{.State.Running}}' $Conteneur }
    if ($actif -eq 'true' -or -not $autres) { return }
    $libre = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1)
    if ($libre -lt 4) { throw "Une autre base Oracle tourne déjà ($($autres -join ', ')) et il reste $libre Go de mémoire libre. Arrêtez-la vous-même, ou libérez au moins 4 Go. Rien n'est modifié." }
}
function Wait-Base([int]$Minutes = 40) {
    $fin = (Get-Date).AddMinutes($Minutes); $avant = ''
    while ($true) {
        $sante = Invoke-Silencieux { docker inspect -f '{{.State.Health.Status}}' $Conteneur }
        if ($sante -eq 'healthy') { return }
        if ($sante -ne $avant) { Write-Host "  base Oracle : $sante (patientez)"; $avant = $sante }
        if ((Get-Date) -gt $fin) { throw "La base n'est pas prête après $Minutes minutes. Voir : docker logs $Conteneur" }
        Start-Sleep 5
    }
}
function Invoke-SqlLecture($Requete) {
    $r = "connect / as sysdba`nset heading off feedback off pagesize 0`n$Requete`nexit`n" | docker exec -i $Conteneur sqlplus -S /nolog
    return ($r -join ' ').Trim()
}
# Processus qui écoute sur le port de l'interface, avec l'indication « est-ce le nôtre ».
function Get-ServeurLocal {
    $c = Get-NetTCPConnection -State Listen -LocalPort $PortApp -ErrorAction SilentlyContinue | Select-Object -First 1
    if (-not $c) { return $null }
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$($c.OwningProcess)"
    $nous = $p.CommandLine -and $p.CommandLine.ToLower().Contains((Join-Path $Racine 'backend').ToLower())
    return [pscustomobject]@{ Id = $p.ProcessId; Nous = $nous }
}
