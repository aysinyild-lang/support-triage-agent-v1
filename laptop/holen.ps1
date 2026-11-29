# Holt die neuesten Sicherungen und die .env vom NUC (über Tailscale/SSH) in diesen Ordner.
# Aufruf in PowerShell im Ordner laptop:  .\holen.ps1
$ErrorActionPreference = "Stop"
$nuc = if ($env:NUC_SSH) { $env:NUC_SSH } else { "aysin@nuci" }
New-Item -ItemType Directory -Force -Path sicherung | Out-Null

$mapping = (ssh $nuc "ls -1t /srv/automation/backup/mapping-db/*.sql.gz | head -1").Trim()
$n8n     = (ssh $nuc "ls -1t /srv/automation/backup/n8n-db/*.dump | head -1").Trim()
scp "${nuc}:$mapping" sicherung\mapping.sql.gz
scp "${nuc}:$n8n"     sicherung\n8n.dump
if (-not (Test-Path .env)) { scp "${nuc}:/srv/automation/.env" .env }

Write-Host "Geholt: $mapping"
Write-Host "Geholt: $n8n"
Write-Host "Fehlt TUNNEL_TOKEN in .env? Dann von Hand ergänzen (nur für den Notfall nötig)."
