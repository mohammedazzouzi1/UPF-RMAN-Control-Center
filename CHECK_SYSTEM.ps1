# Vérifie que cet ordinateur peut faire tourner le laboratoire. Ne modifie rien.
. "$PSScriptRoot\scripts\powershell\commun.ps1"
$ErrorActionPreference = 'Continue'
$bloquant = 0
function Note($ok, $titre, $detail, $solution, [switch]$Conseil) {
    if ($ok) { Write-Host ("  [OK]      {0} : {1}" -f $titre, $detail) -ForegroundColor Green; return }
    if ($Conseil) { Write-Host ("  [ATTENTION] {0} : {1}" -f $titre, $detail) -ForegroundColor Yellow }
    else { Write-Host ("  [MANQUE]  {0} : {1}" -f $titre, $detail) -ForegroundColor Red; $script:bloquant++ }
    Write-Host "              -> $solution"
}
Write-Host 'Vérification de l''ordinateur' -ForegroundColor Cyan
$os = Get-CimInstance Win32_OperatingSystem
Note ([Environment]::OSVersion.Version.Build -ge 19045) 'Windows' "$($os.Caption) (build $($os.BuildNumber))" 'Mettez à jour Windows 10 (22H2) ou Windows 11.'
$arch = $env:PROCESSOR_ARCHITECTURE
Note ($arch -eq 'AMD64') 'Processeur' $arch 'L''image Oracle XE demande un processeur x86-64 (pas ARM).'
$cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
$virt = (Get-CimInstance Win32_ComputerSystem).HypervisorPresent -or $cpu.VirtualizationFirmwareEnabled
Note $virt 'Virtualisation' $(if ($virt) { 'active' } else { 'non détectée' }) 'Activez la virtualisation (Intel VT-x / AMD-V) dans le BIOS.'
Invoke-Silencieux { wsl.exe --status | Out-Null }
Note ($LASTEXITCODE -eq 0) 'WSL 2' $(if ($LASTEXITCODE -eq 0) { 'présent' } else { 'absent' }) 'Dans PowerShell administrateur : wsl --install  puis redémarrez.' -Conseil
$docker = [bool](Get-Command docker -ErrorAction SilentlyContinue)
Note $docker 'Docker Desktop' $(if ($docker) { 'installé' } else { 'absent' }) 'Installez Docker Desktop : https://www.docker.com/products/docker-desktop/'
if ($docker) { Note (Test-Docker) 'Moteur Docker' $(if (Test-Docker) { 'démarré' } else { 'arrêté' }) 'Ouvrez Docker Desktop et attendez « Engine running ».' -Conseil }
$total = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1); $libre = [math]::Round($os.FreePhysicalMemory / 1MB, 1)
Note ($total -ge 7.5) 'Mémoire totale' "$total Go" 'Il faut environ 8 Go de RAM.'
Note ($libre -ge 2.5) 'Mémoire libre' "$libre Go" 'Fermez des programmes avant de lancer le laboratoire.' -Conseil
$disque = [math]::Round((Get-PSDrive $Racine.Substring(0,1)).Free / 1GB, 1)
Note ($disque -ge 10) 'Espace disque (dossier du projet)' "$disque Go libres" 'Libérez de la place.'
$sys = [math]::Round((Get-PSDrive $env:SystemDrive.Substring(0,1)).Free / 1GB, 1)
Note ($sys -ge 40) 'Espace disque (Docker)' "$sys Go libres sur $env:SystemDrive" 'Prévoyez 40 Go : image Oracle (environ 15 Go), base et sauvegardes.' -Conseil
foreach ($port in $PortOracle, $PortApp) {
    $pris = Get-NetTCPConnection -State Listen -LocalPort $port -ErrorAction SilentlyContinue
    Note (-not $pris) "Port $port" $(if ($pris) { 'déjà utilisé (normal si le projet tourne)' } else { 'libre' }) 'Arrêtez l''autre programme ou changez le port dans .env.' -Conseil
}
$py = Invoke-Silencieux { python -c "import sys;print('%d.%d'%sys.version_info[:2])" }
Note ($py -and [version]$py -ge [version]'3.11') 'Python' $(if ($py) { $py } else { 'absent' }) 'Installez Python 3.12 : https://www.python.org/downloads/ (cochez « Add to PATH »).'
$git = [bool](Get-Command git -ErrorAction SilentlyContinue)
Note $git 'Git' $(if ($git) { 'présent' } else { 'absent' }) 'Facultatif : https://git-scm.com/download/win (sinon téléchargez le ZIP).' -Conseil
if ($bloquant) { Write-Host "`n$bloquant prérequis manquant(s)." -ForegroundColor Red; exit 1 }
Write-Host "`nL'ordinateur peut continuer." -ForegroundColor Green
exit 0
