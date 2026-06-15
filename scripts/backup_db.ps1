$ErrorActionPreference = "Stop"

$dbName = "CityPulse"
$hostName = "127.0.0.1"
$port = "3306"
$user = "root"
$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$backupDir = Join-Path (Get-Location) "backups"
$backupFile = Join-Path $backupDir "$($dbName)_$timestamp.sql"

if (-not (Test-Path $backupDir)) {
    New-Item -ItemType Directory -Path $backupDir | Out-Null
}

Write-Host "Backing up $dbName from $hostName`:$port to $backupFile"
Write-Host "You will be prompted for the MySQL password."

mysqldump `
    -h $hostName `
    -P $port `
    -u $user `
    -p `
    --default-character-set=utf8mb4 `
    --databases $dbName `
    --routines `
    --events `
    --triggers `
    --single-transaction `
    --result-file=$backupFile

Write-Host "Backup complete: $backupFile"
