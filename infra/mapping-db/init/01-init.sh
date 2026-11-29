#!/bin/bash
# Legt beim ersten Start der mapping-db die Tabelle und den eingeschränkten App-User an.
# mapping_app darf nur lesen, anlegen und aktualisieren (kein DELETE, keine Strukturänderung).
set -e
psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
  CREATE TABLE kunden_mapping (
    kunden_hash     CHAR(64) PRIMARY KEY,
    email           TEXT NOT NULL,
    erstellt_am     TIMESTAMPTZ NOT NULL DEFAULT now(),
    zuletzt_gesehen TIMESTAMPTZ NOT NULL DEFAULT now()
  );
  CREATE ROLE mapping_app LOGIN PASSWORD '${MAPPING_APP_PASSWORD}';
  REVOKE ALL ON DATABASE ${POSTGRES_DB} FROM PUBLIC;
  GRANT CONNECT ON DATABASE ${POSTGRES_DB} TO mapping_app;
  GRANT USAGE ON SCHEMA public TO mapping_app;
  GRANT SELECT, INSERT, UPDATE ON kunden_mapping TO mapping_app;
EOSQL
