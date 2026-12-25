# Pasang/hapus autostart Remote TV (Task Scheduler, berjalan saat pengguna ini login, tanpa jendela).
#   Pasang : powershell -ExecutionPolicy Bypass -File autostart.ps1
#   Hapus  : powershell -ExecutionPolicy Bypass -File autostart.ps1 -Hapus
param([switch]$Hapus)

$ErrorActionPreference = 'Stop'
$name = 'Remote TV'
$dir = $PSScriptRoot

# Bahasa teks: culture id-* atau region Indonesia (GeoId 111), selain itu Inggris.
$intl = Get-ItemProperty 'HKCU:\Control Panel\International' -ErrorAction SilentlyContinue
$geo = Get-ItemProperty 'HKCU:\Control Panel\International\Geo' -ErrorAction SilentlyContinue
$indonesia = $intl.LocaleName -like 'id-*' -or $geo.Nation -eq '111'
function t($id, $en) { if ($indonesia) { $id } else { $en } }

if ($Hapus) {
    Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    Write-Output (t "Autostart '$name' dihapus." "Autostart '$name' removed.")
    return
}

$pyw = Join-Path $dir '.venv\Scripts\pythonw.exe'
if (-not (Test-Path $pyw)) { throw (t "Belum ada $pyw. Buka jalankan.bat sekali dulu." "$pyw not found. Run jalankan.bat once first.") }

$user = [Security.Principal.WindowsIdentity]::GetCurrent().Name
$action = New-ScheduledTaskAction -Execute $pyw -Argument "`"$(Join-Path $dir 'server.py')`"" -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$trigger.Delay = 'PT15S'
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable `
    -MultipleInstances IgnoreNew
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited

Register-ScheduledTask -TaskName $name -Description "Server web Remote TV ($dir)" `
    -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force | Out-Null
Write-Output (t "Beres. '$name' bakal nyala sendiri buat $user." "Done. '$name' now starts on its own for $user.")
