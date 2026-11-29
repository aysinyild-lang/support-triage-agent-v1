#!/usr/bin/env bash
# Löscht gespeicherte Kontakte von Testtickets (Standard: DEV- und SD-), damit ein erneuter Dev-Lauf
# nicht fälschlich "zweite Nachfrage" erkennt. Vor dem Testlauf zusätzlich: ./scripts/testkontakte-loeschen.sh TEST-
set -euo pipefail
PRAEFIXE=("${@:-DEV- SD-}")
for p in ${PRAEFIXE[@]}; do
  n=$(docker compose --project-directory "${N8N_DIR:-/srv/automation}" exec -T mapping-db \
    psql -qtA -U mapping_admin -d kunden_mapping \
    -c "WITH g AS (DELETE FROM kontakte WHERE ticket_id LIKE '${p//\'/}%' RETURNING 1) SELECT count(*) FROM g")
  echo "$p: $n Kontakte gelöscht"
done
