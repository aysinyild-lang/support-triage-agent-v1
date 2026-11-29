#!/usr/bin/env bash
# Liest die Laufzeiten der Ausführungen von "Mail-Eingang" aus der n8n-Datenbank (nur Zeiten, keine Inhalte).
# Ausgabe als CSV: ticket_id, ausfuehrung, status, start (Berlin), sekunden
# Aufruf auf dem NUC:
#   ./scripts/laufzeiten.sh "2026-11-23 09:30" "2026-11-23 10:30" > ~/laufzeiten-testlauf.csv
#   optional drittes Argument: Präfix der Ticket-IDs (Standard TEST-)
set -euo pipefail

VON="${1:?Startzeit fehlt, z. B. \"2026-11-23 09:30\"}"
BIS="${2:?Endzeit fehlt, z. B. \"2026-11-23 10:30\"}"
PRAEFIX="${3:-TEST-}"
WORKFLOW_ID="${WORKFLOW_ID:-DHfmE7v7PIxVTrYJ}"

SQL=$(cat <<EOF
COPY (
  SELECT substring(d.data from '${PRAEFIX//\'/}[0-9]+') AS ticket_id,
         e.id AS ausfuehrung,
         e.status,
         to_char(e."startedAt" AT TIME ZONE 'Europe/Berlin', 'YYYY-MM-DD HH24:MI:SS') AS start,
         round(EXTRACT(EPOCH FROM (e."stoppedAt" - e."startedAt"))::numeric, 1) AS sekunden
  FROM execution_entity e
  JOIN execution_data d ON d."executionId" = e.id
  WHERE e."workflowId" = '${WORKFLOW_ID}'
    AND e."startedAt" >= ('${VON//\'/}'::timestamp AT TIME ZONE 'Europe/Berlin')
    AND e."startedAt" <  ('${BIS//\'/}'::timestamp AT TIME ZONE 'Europe/Berlin')
  ORDER BY e.id
) TO STDOUT WITH CSV HEADER
EOF
)

docker compose --project-directory "${N8N_DIR:-/srv/automation}" exec -T postgres \
  sh -c 'psql -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<< "$SQL"
