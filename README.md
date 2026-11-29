# support-triage-agent

**Was es macht:** Ein n8n-Workflow sortiert Kundenmails eines kleinen Online-Modehändlers, erkennt Erstattungen und dringende Fälle und schreibt Antwortentwürfe nur aus der Wissensbasis des Shops. Der Inhaber gibt jede inhaltliche Antwort und jede Erstattung per Telegram frei; ohne Freigabe gehen nur feste Texte ohne Zusagen raus.

**Für wen:** kleine Online-Händler, deren Support noch per Mail vom Inhaber oder 1–2 Mitarbeitenden erledigt wird.

**Ergebnis im Testlauf** (80 verdeckte, synthetische Testmails, Prompt v0.6, 23.11.2026):

| Kennzahl | Ziel | Ergebnis |
|---|---|---|
| Richtige Queue | ≥ 85 % | 88,8 % |
| Erstattungen erkannt | 20/20 | 20/20 |
| Dringende Mails erkannt | ≥ 90 % | 23/23 |
| Unnötige Nachfragen | 0 | 0 |
| Queue Rücksendung/Umtausch | ≥ 70 % | **66,7 % (verfehlt)** |
| Entwürfe ohne unbelegte Aussage | 58/58 | **53/58 (verfehlt)** |
| Laufzeit je Mail | – | Median 2,6 s |
| Modellkosten je Mail | – | ca. 0,001 $ |

**Grenzen:** Alle Mails, Kunden und das Unternehmen „Lindenhof Mode & Textil“ sind erfunden. Es gab einen Testlauf und eine Testperson für die Zeitmessung. Ohne Shopsystem kann das System Bestellstatus und Bestellnummern nicht prüfen. Die unbelegten Aussagen in 5 Entwürfen zeigen, dass die Freigabe durch den Menschen nötig bleibt.

**Governance:** Kunden-Adressen werden vor jedem externen Dienst durch einen Hash ersetzt, Namen maskiert; die Zuordnung liegt nur in einer eigenen Datenbank. Nach Einschätzung des Teams kein Hochrisiko-System nach EU AI Act; jede Mail trägt einen Hinweis auf automatische Erstellung bzw. KI-Unterstützung.

**Was hier liegt und was läuft:** Dieses Repository enthält den eingefrorenen Stand v1.0 (Workflow-Exporte, Skripte, Wissensbasis, Dev-Tickets, Infrastruktur). Der Workflow läuft in einer eigenen n8n-Instanz; zum Ansehen die JSON-Dateien in `workflows/` in n8n importieren (siehe Einrichtung). Platzhalter wie `TELEGRAM_CHAT_ID`, `GOOGLE_SHEET_ID` und `absender@example.com` nach dem Import durch eigene Werte ersetzen.

---


MSIT Capstone (Term 6): n8n-Support-Triage-Agent für kleine Online-Händler, am Beispiel des fiktiven Shops
„Lindenhof Mode & Textil“.
Team: Aysin (System), Khanh (Daten & Knowledge Base), Florian (Evaluation & Governance).

Planung, Entscheidungen (E1–E28), Risiken und Beitragslog liegen in Notion. Dieses Repo enthält alles, was läuft:
Workflows, Infrastruktur, Worker, Knowledge Base, Dev-Tickets und Skripte.

Eingefrorener Stand für den Testlauf: Git-Markierung `freeze-v0.6` (Prompt v0.6). Abgabestand: `v1.0`.

## Ablauf

1. Kunde schreibt an `support@aydede.de`.
2. Cloudflare Email Routing → Email Worker `mail-eingang` (`worker/`) parst die Mail → POST als JSON an den
   n8n-Webhook (Header `X-Webhook-Secret`). Testtickets kommen im selben Format über `scripts/tickets-senden.py`.
3. Cloudflare Tunnel → n8n auf dem NUC.
4. Duplikate verwerfen (message_id) → Kunden-Hash (HMAC-SHA256) und Namensmaskierung, zitierten Verlauf
   abschneiden, Längenlimit, Prüfung auf Auto-Antworten und Prompt-Injection → Zuordnung Hash → Adresse in einer
   eigenen Postgres-DB (`mapping-db`, nur im internen Docker-Netz).
5. Erstattungs-Stichwortregel (Khanh v1.0) → Klassifikation mit Gemini 3.5 Flash-Lite (Gemini API, JSON) →
   Prüfung der Antwort und Wahl der Aktion.
6. Zweite Nachfrage erkennen (gleicher Kunde + Bestellnummer in 14 Tagen, Tabelle `kontakte`) → Dringlichkeit.
7. Je nach Aktion:
   - `auto_nachfrage_bestellnummer` / `eingangsbestaetigung`: feste Textvorlage, Versand ohne Freigabe (E9, E25),
     Inhaber wird bei Unklar/Fehler per Telegram informiert
   - Erstattung: Inhaber entscheidet per Telegram ja/nein (E8)
   - `entwurf`: Antwortentwurf nur aus der Knowledge Base → Freigabe per Telegram (Freigeben, Bearbeiten,
     Ablehnen; 24 h mit Erinnerung nach 20 h). Nicht versendete Fälle werden dem Inhaber gemeldet (E27).
8. Versand per SMTP (Prototyp: Gmail) → Protokollzeile in Google Sheets (nur Kunden-Hash, keine Adresse).

Fehler in einem Workflow lösen den Workflow „Fehlermeldung“ aus (Telegram). „Tageszusammenfassung“ schickt
täglich um 18 Uhr die Zahlen des Tages per Telegram.

## Ordner

| Ordner | Inhalt |
|---|---|
| `workflows/` | n8n-Exporte (`mail-eingang.json`, `fehlermeldung.json`, `tageszusammenfassung.json`) und Test-Workflows aus der Aufbauphase (`test-*.json`, `webhook-test.json`) |
| `workflows/bausteine/` | einzelne Workflow-Teile zum Einfügen per Strg+V in n8n |
| `infra/` | Docker-Compose-Vorlage (NUC) und Init-Skripte der Zuordnungs-DB (`01-init.sh`, `02-kontakte.sql`) |
| `laptop/` | Notfall-Aufbau auf dem Laptop (Windows, Docker Desktop), siehe `laptop/README.md` |
| `worker/` | Cloudflare Email Worker (Quelle in `src/`, gebündelte Datei in `dist/`) |
| `kb/` | Knowledge Base v1.0 (`kb.md`, `kb.csv`, 20 Einträge) und Stichwortliste Erstattung |
| `tickets/` | 40 Dev-Tickets mit Lösungen, 6 Sicherheitsfälle (`dev-sicherheit.*`) |
| `scripts/` | Hilfsskripte, siehe unten |
| `docs/` | technische Notizen (`infrastruktur.md`, Eingangsformat) |

## Abhängigkeiten

- Linux-Server mit Docker und Docker Compose (Prototyp: Intel NUC, Ubuntu Server)
- n8n 2.47.4, Postgres 17 (beide als Container, siehe `infra/docker-compose.example.yml`)
- Cloudflare-Konto mit eigener Domain (Email Routing, Email Worker, Tunnel); Node.js/Wrangler nur zum Bauen des Workers
- Gemini-API-Key (Google AI Studio)
- Telegram-Bot (@BotFather) und die Chat-ID des Inhabers
- Google-Cloud-Dienstkonto mit Bearbeiterrechten auf dem Protokoll-Sheet
- SMTP-Zugang zum Versand (Prototyp: Gmail mit App-Passwort)
- Python 3 für die Skripte (nur Standardbibliothek)

## Einrichtung

1. `.env.example` nach `.env` kopieren und alle Werte setzen (Werte niemals committen).
2. `infra/docker-compose.example.yml` als `docker-compose.yml` neben die `.env` legen, `infra/mapping-db/init/`
   mitkopieren, dann `docker compose up -d`. Bei einer bestehenden Zuordnungs-DB ohne Tabelle `kontakte`:
   `./scripts/kontakte-anlegen.sh`.
3. In n8n die drei Workflows aus `workflows/` importieren und diese Credentials anlegen und zuordnen:

   | Typ | wofür |
   |---|---|
   | Header Auth (`X-Webhook-Secret`) | Webhook Mail-Eingang |
   | Postgres (Host `mapping-db`, User `mapping_app`) | Zuordnung und Kontakte |
   | Google Gemini (PaLM) API | Klassifikation und Entwurf |
   | Telegram API | Freigaben, Meldungen, Fehlermeldung, Tageszusammenfassung |
   | Google Service Account | Protokoll anhängen, Tageszusammenfassung |
   | SMTP | Versand der Antworten (nach dem Import in beiden Sende-Nodes neu auswählen) |

4. Im Workflow Mail-Eingang die Telegram-Chat-ID und die Sheet-ID prüfen, unter Einstellungen „Fehlermeldung“ als
   Error Workflow setzen, Workflows aktivieren.
5. Cloudflare: Tunnel-Route `hooks.<domain>` mit Pfaden `^/(webhook|webhook-test|webhook-waiting|form-waiting)/`
   auf `http://localhost:5678`; Email Routing `support@` → Worker `mail-eingang` (Variablen `WEBHOOK_URL`,
   `WEBHOOK_SECRET`, optional `FALLBACK_FORWARD`).
6. Probe: Mail an `support@<domain>` schicken → Telegram-Freigabe kommt → neue Zeile im Sheet.

## Skripte

Auf dem NUC im Repo-Ordner ausführen. `N8N_DIR` zeigt auf den Ordner mit der `docker-compose.yml`
(Standard `/srv/automation`).

| Skript | Zweck |
|---|---|
| `tickets-senden.py` | Tickets aus einer CSV an den Webhook schicken (`--nur`, `--ab`, `--pause`, `--trocken`); braucht `WEBHOOK_SECRET` als Umgebungsvariable |
| `auswerten.py` | Protokoll (CSV-Export des Sheets) gegen eine Lösungsdatei auswerten: Genauigkeit je Feld und Queue, Erstattung, Dringlichkeit, Nachfragen, KB-Bezug (`--prompt`, `--bericht`) |
| `testkontakte-loeschen.sh` | gespeicherte Kontakte von Testtickets löschen (Standard `DEV-` und `SD-`, für den Testlauf `TEST-`) |
| `kontakte-anlegen.sh` | Tabelle `kontakte` in einer bestehenden Zuordnungs-DB anlegen |
| `backup-sichern.sh` | n8n-DB und Zuordnungs-DB sichern (14 Stände, Löschfrist 90 Tage), nachts per cron |
| `export-workflows.sh` | alle Workflows aus n8n exportieren und committen |
| `laufzeiten.sh` | Laufzeiten der Ausführungen aus der n8n-Datenbank als CSV (nur Zeiten, keine Inhalte), z. B. für den Testlauf |

Dev-Lauf:

```bash
read -rs WEBHOOK_SECRET && export WEBHOOK_SECRET
./scripts/testkontakte-loeschen.sh
python3 scripts/tickets-senden.py tickets/dev-eingabe.csv
# Sheet als CSV herunterladen, dann:
python3 scripts/auswerten.py protokoll.csv tickets/dev-loesung.csv --prompt v0.6
```

Die Pause von 12 s zwischen Tickets hält das Ratenlimit des kostenlosen Gemini-Tarifs ein. Tickets vom Skript
überspringen die Telegram-Freigabe und werden nie versendet (E13, E14).

## Regeln

- Keine Zugangsdaten, Tokens oder `.env` ins Repo. n8n-Exporte enthalten nur Credential-Namen, keine Geheimnisse.
- Testsatz (Eingabe und Lösung) bleibt bis nach dem Testlauf außerhalb des Repos (`.gitignore`).
- Änderungen an Workflows: in n8n bauen, dann exportieren und committen. Commit-Nachricht sagt, was sich geändert hat.
