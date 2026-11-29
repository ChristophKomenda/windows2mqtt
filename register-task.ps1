param([switch]$Elevated)
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\pythonw.exe'
$config = Join-Path $root 'config.local.json'
if (!(Test-Path $py) -or !(Test-Path $config)) { throw 'Install and configure first.' }
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
$level = if ($Elevated) { 'Highest' } else { 'Limited' }
$action = New-ScheduledTaskAction -Execute $py -Argument ('-m windows2mqtt.agent --config "' + $config + '"') -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel $level
$settings = New-ScheduledTaskSettingsSet -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
Register-ScheduledTask -TaskName 'Windows2MQTT' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Force
Write-Host 'Registered. Start with Start-ScheduledTask -TaskName Windows2MQTT after stopping the foreground agent.'
