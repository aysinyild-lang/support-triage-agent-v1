-- Kontakte je Kunde und Bestellnummer für die Erkennung "zweite Nachfrage" (E19).
-- Nur Hash, Bestellnummer, Zeitpunkt und Ticket-ID, keine Mailinhalte.
-- Läuft beim ersten Start automatisch; auf einer bestehenden DB einmalig per scripts/kontakte-anlegen.sh.
CREATE TABLE IF NOT EXISTS kontakte (
  id            BIGSERIAL PRIMARY KEY,
  kunden_hash   CHAR(64)    NOT NULL,
  bestellnummer TEXT        NOT NULL,
  empfangen_am  TIMESTAMPTZ NOT NULL,
  ticket_id     TEXT        NOT NULL
);
CREATE INDEX IF NOT EXISTS kontakte_suche ON kontakte (kunden_hash, bestellnummer, empfangen_am);
GRANT SELECT, INSERT ON kontakte TO mapping_app;
GRANT USAGE ON SEQUENCE kontakte_id_seq TO mapping_app;
