param([string]$ProjectPath = (Resolve-Path "$PSScriptRoot\.."))
$Python = Join-Path $ProjectPath ".venv\Scripts\python.exe"
$Manage = Join-Path $ProjectPath "manage.py"
if (!(Test-Path $Python)) { throw "Virtual environment Python not found at $Python" }
$Action = New-ScheduledTaskAction -Execute $Python -Argument "`"$Manage`" sync_jobs" -WorkingDirectory $ProjectPath
$Trigger = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Hours 2)
$Settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 30) -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName "KaziNova Job Sync" -Description "Refresh KaziNova public API job sources every two hours" -Action $Action -Trigger $Trigger -Settings $Settings -Force
Write-Host "KaziNova scheduled sync installed (every 2 hours)."
