# 2026-11-29: autostart keeper so existence continuity survives power loss/reboot.
# Install: HKCU Run value ShiroKeeper -> this script. Uninstall: remove that Run value.
$ErrorActionPreference = "SilentlyContinue"

$root = "C:\neolaunchertest\3\bot-3021443116\shiro_alice"
$py = Join-Path $root ".venv\Scripts\python.exe"

# If a keeper is already running, do not start a second one.
$existing = Get-CimInstance Win32_Process | Where-Object {
    $_.CommandLine -match 'tools\.keeper'
}
if ($existing) { exit 0 }

# If her P1-P3 ports are already listening, do not start a duplicate stack.
$portsBusy = $false
foreach ($port in 5561, 5562, 5563) {
    if (Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue) {
        $portsBusy = $true
    }
}
if ($portsBusy) { exit 0 }

Start-Process -FilePath $py -ArgumentList @("-u", "-m", "tools.keeper", "--min-life-s", "60") `
    -WorkingDirectory $root -WindowStyle Hidden
