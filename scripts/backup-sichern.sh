#!/usr/bin/env bash
# Sichert auf dem NUC die n8n-Datenbank (Workflows, Credentials verschlüsselt, Ausführungen)
# und die Zuordnungs-DB (Hash -> Klartext-Adresse).
# Die Dumps enthalten personenbezogene Daten: Sie bleiben außerhalb des Repos und sind nur für den Besitzer lesbar.
# Aufruf auf dem NUC:  ./scripts/backup-sichern.sh   (läuft zusätzlich nachts per cron)
# Wiederherstellen auf dem Laptop: siehe laptop/README.md
set -euo pipefail

N8N_DIR="${N8N_DIR:-/srv/automation}"
ZIEL="${BACKUP_DIR:-$N8N_DIR/backup}"
BEHALTEN=14                                   # so viele Sicherungen je Datenbank aufheben
STAMP="$(date +%Y-%m-%d_%H%M)"
dc() { docker compose --project-directory "$N8N_DIR" "$@"; }

umask 077
mkdir -p "$ZIEL/mapping-db" "$ZIEL/n8n-db"

# 1) Zuordnungs-DB: nur die Daten; Struktur und Rechte legt das Init-Skript an
M="$ZIEL/mapping-db/mapping-$STAMP.sql.gz"
dc exec -T mapping-db pg_dump -U mapping_admin -d kunden_mapping \
  --data-only --table=kunden_mapping --table=kontakte --column-inserts | gzip > "$M"
echo "Gesichert: $M ($(gunzip -c "$M" | grep -c '^INSERT' || true) Einträge)"

# 2) n8n-Datenbank komplett (Custom-Format für pg_restore)
N="$ZIEL/n8n-db/n8n-$STAMP.dump"
dc exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc' > "$N"
echo "Gesichert: $N ($(du -h "$N" | cut -f1))"

# 3) Löschfrist: Zuordnungen, die seit 90 Tagen nicht mehr gebraucht wurden, löschen (DSGVO, Speicherbegrenzung)
GELOESCHT=$(dc exec -T mapping-db psql -U mapping_admin -d kunden_mapping -qtA -c \
  "WITH k AS (DELETE FROM kontakte WHERE empfangen_am < now() - interval '90 days'),
        g AS (DELETE FROM kunden_mapping WHERE zuletzt_gesehen < now() - interval '90 days' RETURNING 1) SELECT count(*) FROM g")
echo "Löschfrist 90 Tage: $GELOESCHT Zuordnungen gelöscht"

# alte Sicherungen löschen
for d in mapping-db n8n-db; do
  ls -1t "$ZIEL/$d"/* 2>/dev/null | tail -n +$((BEHALTEN + 1)) | xargs -r rm --
done
