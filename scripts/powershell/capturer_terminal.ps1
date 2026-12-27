# Execute les 14 etapes du mode Entreprise dans une vraie fenetre Windows et photographie cette fenetre seule.
#   Start-Process conhost.exe 'powershell -NoProfile -ExecutionPolicy Bypass -File scripts\powershell\capturer_terminal.ps1'
. "$PSScriptRoot\commun.ps1"
$ErrorActionPreference = 'Continue'
$sortie = Join-Path $Racine 'screenshots\terminal_v3'
New-Item -ItemType Directory -Force $sortie | Out-Null
Set-Location $Racine
if (-not (Test-NotreConteneur)) { throw 'Lancez INSTALL.ps1.' }
Add-Type -AssemblyName System.Drawing
Add-Type @'
using System; using System.Runtime.InteropServices;
public static class Fen {
  [StructLayout(LayoutKind.Sequential)] public struct R { public int L, T, Rg, B; }
  [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)] public struct Police {
    public int cb; public int n; public short X; public short Y; public int famille; public int graisse;
    [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string nom; }
  [DllImport("kernel32.dll")] public static extern IntPtr GetConsoleWindow();
  [DllImport("kernel32.dll")] public static extern IntPtr GetStdHandle(int n);
  [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] public static extern bool SetCurrentConsoleFontEx(IntPtr h, bool max, ref Police p);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int cmd);
  public static void Grande(short taille) {
    Police p = new Police(); p.cb = Marshal.SizeOf(typeof(Police)); p.Y = taille; p.famille = 54; p.graisse = 400; p.nom = "Consolas";
    SetCurrentConsoleFontEx(GetStdHandle(-11), false, ref p); }
}
'@
[void][Fen]::SetProcessDPIAware()
[Fen]::Grande(22)
$ui = $Host.UI.RawUI
$max = $ui.MaxPhysicalWindowSize
$larg = [Math]::Min(124, $max.Width); $haut = [Math]::Min(36, $max.Height - 1)
$ui.BufferSize = New-Object Management.Automation.Host.Size($larg, 9000)
$ui.WindowSize = New-Object Management.Automation.Host.Size($larg, $haut)

function Photo($fichier) {
    Start-Sleep -Milliseconds 500
    $h = [Fen]::GetConsoleWindow(); $r = New-Object Fen+R
    if ([Fen]::IsIconic($h)) { [void][Fen]::ShowWindow($h, 4); Start-Sleep -Milliseconds 800 }
    [void][Fen]::GetWindowRect($h, [ref]$r)
    $img = New-Object Drawing.Bitmap(($r.Rg - $r.L), ($r.B - $r.T))
    $g = [Drawing.Graphics]::FromImage($img); $dc = $g.GetHdc()
    [void][Fen]::PrintWindow($h, $dc, 2)
    $g.ReleaseHdc($dc); $g.Dispose()
    $img.Save("$sortie\$fichier.png", [Drawing.Imaging.ImageFormat]::Png); $img.Dispose()
}
$run = "docker exec $Conteneur bash /labo/scripts/run.sh v3_"
$etapes = @(
    @('00_nouvelle_session', "docker exec $Conteneur bash /labo/scripts/v3/nouvelle_session.sh"), @('02_niveau0', "${run}niveau0.rman"), @('03_lot_B', "${run}lot_B.sql"), @('04_niveau1', "${run}niveau1.rman"),
    @('05a_lot_C', "${run}lot_C.sql"), @('05b_facture_temoin', "${run}facture_temoin.sql"), @('05c_archiver', "${run}archiver.sql"), @('06_reference', "docker exec $Conteneur bash /labo/scripts/v3/figer_reference.sh"),
    @('07_relire', "docker exec $Conteneur bash /labo/scripts/v3/valider.sh"), @('08_hors_ligne', "${run}hors_ligne.sql"), @('09_panne', "docker exec $Conteneur bash /labo/scripts/v3/panne.sh"), @('10_erreur_attendue', "${run}erreur_attendue.sql"),
    @('11_restore', "${run}restore.rman"), @('12_recover', "${run}recover.rman"), @('13_en_ligne', "${run}en_ligne.sql"), @('14_comparer', "docker exec $Conteneur bash /labo/scripts/v3/comparer.sh"))
$etat = 'OK'
foreach ($e in $etapes) {
    Clear-Host
    Write-Host "PS RMAN_V3> $($e[1])" -ForegroundColor Green
    $global:LASTEXITCODE = 0
    Invoke-Expression "$($e[1]) | Out-Host"
    $code = $LASTEXITCODE; $fin = $ui.CursorPosition.Y; $debut = 0; $page = 1
    while ($true) {
        $ui.WindowPosition = New-Object Management.Automation.Host.Coordinates(0, $debut)
        Photo ($e[0] + $(if ($fin -ge $haut) { '_p{0:00}' -f $page } else { '' }))
        if ($debut + $haut -gt $fin) { break }
        $debut = [Math]::Min($debut + $haut - 3, $fin - $haut + 1); $page++
    }
    Start-Sleep 4
    if ($code -ne 0) { $etat = "ECHEC : $($e[0]) (code $code)"; break }
}
$etat | Set-Content (Join-Path $Racine 'journaux\captures_terminal.log')
