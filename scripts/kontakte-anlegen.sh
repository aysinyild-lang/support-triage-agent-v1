#!/usr/bin/env bash
# Legt die Tabelle "kontakte" (zweite Nachfrage, E19) in der bestehenden mapping-db an. Mehrfach ausführbar.
set -euo pipefail
REPO_DIR="$(cd "$(dirname "$0")/.." && pwd)"
docker compose --project-directory "${N8N_DIR:-/srv/automation}" exec -T mapping-db \
  psql -v ON_ERROR_STOP=1 -q -U mapping_admin -d kunden_mapping < "$REPO_DIR/infra/mapping-db/init/02-kontakte.sql"
echo "Tabelle kontakte ist angelegt."
