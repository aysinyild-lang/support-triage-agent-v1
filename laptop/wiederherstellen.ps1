# Spielt die geholten Sicherungen in den Laptop-Aufbau ein und startet n8n.
# Aufruf in PowerShell im Ordner laptop:  .\wiederherstellen.ps1
# Vorhandene Daten auf dem Laptop werden dabei ersetzt.
$ErrorActionPreference = "Stop"
docker info *> $null
if ($LASTEXITCODE -ne 0) { throw "Docker läuft nicht. Docker Desktop starten und warten, bis 'Engine running' angezeigt wird." }
if (-not (Test-Path sicherung\n8n.dump) -or -not (Test-Path sicherung\mapping.sql.gz)) { throw "Erst .\holen.ps1 ausführen." }

docker compose up -d --wait postgres mapping-db
if ($LASTEXITCODE -ne 0) { throw "Datenbanken starten nicht (siehe Meldung oben)." }
docker compose stop n8n

# n8n-Datenbank ersetzen
docker compose cp sicherung\n8n.dump postgres:/tmp/n8n.dump
docker compose exec -T postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner /tmp/n8n.dump; rm /tmp/n8n.dump'

# Zuordnungs-DB ersetzen
docker compose cp sicherung\mapping.sql.gz mapping-db:/tmp/mapping.sql.gz
docker compose exec -T mapping-db sh -c 'psql -q -U mapping_admin -d kunden_mapping -f /docker-entrypoint-initdb.d/02-kontakte.sql && psql -q -U mapping_admin -d kunden_mapping -c "TRUNCATE kunden_mapping; TRUNCATE kontakte" && gunzip -c /tmp/mapping.sql.gz | psql -q -U mapping_admin -d kunden_mapping && rm /tmp/mapping.sql.gz'
docker compose exec -T mapping-db psql -U mapping_admin -d kunden_mapping -tc "SELECT count(*) || ' Einträge in kunden_mapping' FROM kunden_mapping"

docker compose up -d n8n
if ($LASTEXITCODE -ne 0) { throw "n8n startet nicht (siehe Meldung oben)." }
Write-Host "Fertig. Editor: http://localhost:5678 (Login wie auf dem NUC)"
