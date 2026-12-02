param(
    [string]$SourcePath = (Resolve-Path "$PSScriptRoot\.."),
    [string]$TargetPath = "C:\Users\ITIntern\Documents\Nova"
)
$ErrorActionPreference = "Stop"
if (!(Test-Path $TargetPath)) { throw "Existing KaziNova folder not found at $TargetPath" }
$SourcePath = (Resolve-Path $SourcePath).Path
$TargetPath = (Resolve-Path $TargetPath).Path
if ($SourcePath -eq $TargetPath) { throw "Extract the update to a temporary folder, then target the existing Nova folder." }
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$Backup = "$TargetPath-backup-$Stamp"
Write-Host "Backing up local data to $Backup"
New-Item -ItemType Directory -Path $Backup | Out-Null
foreach ($item in @("db.sqlite3", ".env", "media")) {
    $candidate = Join-Path $TargetPath $item
    if (Test-Path $candidate) { Copy-Item $candidate $Backup -Recurse -Force }
}
Write-Host "Copying application update without replacing .venv, .env, database or uploads"
robocopy $SourcePath $TargetPath /E /XD .venv media __pycache__ .git /XF db.sqlite3 .env *.pyc | Out-Null
if ($LASTEXITCODE -ge 8) { throw "Robocopy failed with exit code $LASTEXITCODE" }
$Python = Join-Path $TargetPath ".venv\Scripts\python.exe"
if (!(Test-Path $Python)) { throw "Virtual environment not found at $Python" }
Push-Location $TargetPath
try {
    & $Python -m pip install --upgrade pip
    & $Python -m pip install -r requirements.txt
    if (!(Test-Path ".env")) { Copy-Item ".env.example" ".env" }
    & $Python manage.py migrate
    & $Python manage.py collectstatic --noinput
    & $Python manage.py check
} finally { Pop-Location }
Write-Host "KaziNova update complete. Backup: $Backup"
Write-Host "Next: review .env, run sync_jobs, reinstall the two-hour scheduled task, then start the server."
