# Pasang/hapus autostart Remote TV (Task Scheduler, berjalan saat pengguna ini login, tanpa jendela).
#   Pasang : powershell -ExecutionPolicy Bypass -File autostart.ps1
#   Hapus  : powershell -ExecutionPolicy Bypass -File autostart.ps1 -Hapus
param([switch]$Hapus)

$ErrorActionPreference = 'Stop'
$name = 'Remote TV'
$dir = $PSScriptRoot

if ($Hapus) {
    Stop-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $name -Confirm:$false -ErrorAction SilentlyContinue
    Write-Output "Autostart '$name' dihapus."
    return
}

$pyw = Join-Path $dir '.venv\Scripts\pythonw.exe'
if (-not (Test-Path $pyw)) { throw "Belum ada $pyw. Buka jalankan.bat sekali dulu." }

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
Write-Output "Beres. '$name' bakal nyala sendiri buat $user."
