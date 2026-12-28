# Installation complète du laboratoire. Peut être relancée : rien n'est détruit ni créé en double.
. "$PSScriptRoot\scripts\powershell\commun.ps1"
Set-Location $Racine
$debut = Get-Date
New-Item -ItemType Directory -Force journaux, resultats, data | Out-Null
$journal = Join-Path $Racine 'journaux\installation.log'
function Etape($n, $texte) { $l = "[$n/9] $texte"; Write-Host "`n$l" -ForegroundColor Cyan; Add-Content $journal ("{0:HH:mm:ss} {1}" -f (Get-Date), $l) -Encoding UTF8 }

Etape 1 'Vérification de l''ordinateur'
& "$Racine\CHECK_SYSTEM.ps1"
if ($LASTEXITCODE -ne 0) { throw 'Corrigez les prérequis indiqués, puis relancez INSTALL.ps1.' }

Etape 2 'Réglages locaux et mot de passe Oracle (propre à cet ordinateur)'
if (-not (Test-Path '.env')) {
    $alphabet = [char[]]'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnpqrstuvwxyz23456789'
    $octets = New-Object byte[] 18
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($octets)
    $mdp = 'Ora1' + -join ($octets | ForEach-Object { $alphabet[$_ % $alphabet.Length] })
    $contenu = (Get-Content '.env.example' -Raw) -replace '(?m)^ORACLE_PWD=.*$', "ORACLE_PWD=$mdp"
    [IO.File]::WriteAllText((Join-Path $Racine '.env'), $contenu)
    Write-Host '  Fichier .env créé (il reste sur cet ordinateur).'
} else { Write-Host '  .env existe déjà : conservé.' }
Update-Reglages

Etape 3 'Serveur Python (environnement isolé)'
$venv = Join-Path $Racine 'backend\.venv\Scripts\python.exe'
if (-not (Test-Path $venv)) { python -m venv (Join-Path $Racine 'backend\.venv'); if ($LASTEXITCODE -ne 0) { throw 'Création de l''environnement Python impossible.' } }
& $venv -m pip install -q --disable-pip-version-check -r backend\requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Installation des paquets Python impossible (Internet nécessaire la première fois).' }
& $venv -c "import fastapi, uvicorn"
if ($LASTEXITCODE -ne 0) { throw 'Un paquet Python est bloqué sur cet ordinateur. Ne désactivez aucune protection : voir docs\09_ERREURS_SOLUTIONS.md.' }

Etape 4 'Interface Web'
if (Test-Path 'frontend\dist\index.html') { Write-Host '  Interface déjà construite, fournie avec le projet (Node.js inutile).' }
elseif (Get-Command npm -ErrorAction SilentlyContinue) {
    Push-Location frontend; npm ci --no-audit --no-fund; npm run build; $code = $LASTEXITCODE; Pop-Location
    if ($code -ne 0) { throw 'Construction de l''interface impossible.' }
} else { throw 'frontend\dist est absent : installez Node.js 20 ou plus, puis relancez.' }

Etape 5 'Ventes réelles UCI Online Retail (source fournie, préparation des trois lots)'
if (-not (Test-Path 'donnees\lots\manifeste.json')) {
    & $venv donnees\preparer.py
    if ($LASTEXITCODE -ne 0) { throw 'Préparation des données impossible : voir docs\16_DONNEES.md.' }
} else { Write-Host '  Lots déjà préparés.' }

Etape 6 'Image officielle Oracle XE et conteneur'
Start-DockerSiBesoin
$existe = Test-NotreConteneur
Test-Memoire
Invoke-Silencieux { docker image inspect $Image | Out-Null }
if ($LASTEXITCODE -ne 0) {
    Write-Host '  Téléchargement de l''image (plusieurs Go, une seule fois)...'
    docker pull $Image
    if ($LASTEXITCODE -ne 0) { throw 'Téléchargement impossible. Vérifiez Internet ; voir docs\01_INSTALLATION.md.' }
}
$ErrorActionPreference = 'Continue'; docker compose up -d; $code = $LASTEXITCODE; $ErrorActionPreference = 'Stop'
if ($code -ne 0) { throw 'La création du conteneur a échoué (message ci-dessus).' }
Write-Host '  Au premier démarrage, Oracle crée la base : cela peut prendre longtemps.'
Wait-Base
docker exec -u root $Conteneur chown oracle:oinstall /opt/oracle/fra

Etape 7 'ARCHIVELOG, FRA 20 Go, RMAN et sauvegardes initiales'
$mode = Invoke-SqlLecture 'select log_mode from v$database;'
if ($mode -match 'NOARCHIVELOG') {
    docker exec $Conteneur bash /labo/scripts/run.sh preparation
    if ($LASTEXITCODE -ne 0) { throw 'La préparation a échoué : voir le dossier journaux.' }
} elseif ((Invoke-SqlLecture 'select count(*) from v$backup_set;') -eq '0') {
    docker exec $Conteneur bash /labo/scripts/run.sh 01_fra.sql 02_config.rman 05_sauvegarde_apres.rman
    if ($LASTEXITCODE -ne 0) { throw 'La sauvegarde initiale a échoué : voir le dossier journaux.' }
} else { Write-Host '  Déjà fait : rien à refaire.' }
# Laboratoire venant d'une version précédente (FRA de 10 Go) : agrandie si le disque le permet. Les sauvegardes ne sont pas touchées.
$fra = (Invoke-SqlLecture "select round(space_limit/1073741824)||' '||round(space_used/1073741824) from v`$recovery_file_dest;") -split '\s+'
$libre = [math]::Floor((Get-PSDrive $env:SystemDrive.Substring(0,1)).Free / 1GB)
if ([int]$fra[0] -lt 20) {
    if ($libre -ge (20 - [int]$fra[1] + 5)) {
        docker exec $Conteneur bash /labo/scripts/run.sh fra_20.sql | Out-Null
        if ($LASTEXITCODE -ne 0) { throw 'L''agrandissement de la zone de récupération a échoué : voir le dossier journaux.' }
        Write-Host '  Zone de récupération agrandie à 20 Go, sauvegardes conservées.'
    } else { Write-Host "  Zone de récupération gardée à $($fra[0]) Go : le disque n'a que $libre Go libres." }
}

Etape 8 'Boutique : tables et lot A (431 673 lignes)'
$fait = Invoke-SqlLecture "alter session set container=XEPDB1;`nselect 'T'||count(*) from dba_tablespaces where tablespace_name='TBS_VENTES';"
if ($fait -match 'T0') {
    docker exec $Conteneur bash /labo/scripts/run.sh v3_01_creer.sql | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'La création de la boutique a échoué : voir le dossier journaux.' }
}
$lots = Invoke-SqlLecture "alter session set container=XEPDB1;`nselect 'L'||count(*) from boutique.imports where lot='A';"
if ($lots -match 'L0') {
    docker exec $Conteneur bash /labo/scripts/run.sh v3_lot_A.sql | Out-Null
    if ($LASTEXITCODE -ne 0) { throw 'Le chargement du lot A a échoué : rien n''a été gardé, relancez INSTALL.ps1.' }
    Write-Host '  Lot A chargé.'
} else { Write-Host '  Boutique déjà prête : rien à refaire.' }

Etape 9 'Contrôle final'
$controle = Invoke-SqlLecture "select log_mode||' '||open_mode from v`$database;`nselect count(*) from v`$backup_set;`nselect round(space_limit/1073741824) from v`$recovery_file_dest;"
$v = $controle -split '\s+'
if ($v[0] -ne 'ARCHIVELOG' -or [int]$v[-2] -lt 1 -or [int]$v[-1] -lt 10) { throw "Contrôle final en échec : $controle" }
Write-Host "  ARCHIVELOG, $($v[-2]) jeux de sauvegarde, FRA $($v[-1]) Go."
$duree = [int]((Get-Date) - $debut).TotalSeconds
Add-Content $journal "Installation terminee en $duree secondes" -Encoding UTF8
Write-Host "`nInstallation terminée en $([math]::Floor($duree/60)) min $($duree % 60) s. Lancez maintenant : .\START_RMAN.ps1" -ForegroundColor Green
