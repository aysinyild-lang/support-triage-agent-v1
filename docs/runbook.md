---
tags: [capstone, term6, support-triage, runbook]
status: entwurf
datum: 2026-11-24
---

# Runbook v2 (Stand 2026-11-24)

Gilt für den echten Flow auf dem NUC (Workflow "Mail-Eingang", Stand `freeze-v0.6`, Gemini 3.5 Flash-Lite, Telegram, Google Sheets, Postgres).

Aufbau je Störung: Wie es aussieht, Was der Workflow selbst tut, Was der Mensch tut, Danach prüfen.
Quellen: Workflow `mail-eingang.json` (Repo, `freeze-v0.6`), README, `docs/infrastruktur.md`, 80er-Protokoll vom 23.11. Wo etwas nicht von uns ausgelöst und geprüft wurde, steht "nicht geprüft".

## Kurzantwort auf die Frage "Was, wenn Gemini ausfällt oder das Token-Limit erreicht ist?"
- Der Workflow versucht es bis zu 5 Mal im Abstand von 5 Sekunden.
- Klappt es danach nicht, bekommt der Kunde sofort eine feste Eingangsbestätigung. Es geht keine Mail verloren und es wird nichts erfunden.
- Der Inhaber bekommt per Telegram die maskierte Mail und den Grund und antwortet selbst.
- Im Protokoll steht in der Spalte `fehler` der Grund, zum Beispiel `llm_fehler`.

## 1 Gemini nicht erreichbar oder Fehler
- **1.1 Wie es aussieht:** Telegram-Meldung an den Inhaber mit der maskierten Mail und dem Grund. Im Protokoll steht in `fehler` ein Text mit `llm_fehler:` (Klassifikation) oder `entwurf_fehler:` (Entwurf). Aktion ist `eingangsbestaetigung`, Queue `unklar`.
- **1.2 Was der Workflow selbst tut:** Zeitlimit 30 Sekunden je Aufruf, bis zu 5 Versuche, 5 Sekunden Pause. Danach läuft er mit dem Fehler weiter (kein Abbruch). Der Kunde bekommt die feste Eingangsbestätigung ohne Zusage (Projektentscheidung). Der Inhaber wird informiert.
- **1.3 Was der Mensch tut:** Den Fall des Kunden selbst beantworten (der Inhaber). Ursache prüfen (Technik): Google-Status, API-Schlüssel gültig, Konto freigeschaltet. Ungültiger Schlüssel: in n8n bei der Zugangsdaten-Art "Google Gemini (PaLM) API" erneuern.
- **1.4 Danach prüfen:** Eine Testmail schicken und kontrollieren, dass die Zeile im Protokoll leer bei `fehler` ist.

## 2 Limit erreicht (Rate Limit oder Tageskontingent)
- **2.1 Wie es aussieht:** Wie bei 1, in `fehler` steht ein Hinweis auf 429 oder Quota. Mehrere Mails kurz nacheinander betroffen, spätere gelingen wieder.
- **2.2 Was der Workflow selbst tut:** Dasselbe wie bei 1 (5 Versuche, dann Eingangsbestätigung und Meldung). Für Testläufe gibt es eine Pause von 12 Sekunden zwischen den Tickets (Skript `tickets-senden.py`), damit das Limit des kostenlosen Tarifs nicht erreicht wird. Am echten Eingang gibt es keine Bremse.
- **2.3 Was der Mensch tut:** Im Google-AI-Studio-Konto den Verbrauch und die Grenzen ansehen (Zahlen des Tarifs nicht geprüft). Abwarten, bis das Limit zurückgesetzt ist, oder auf einen bezahlten Schlüssel wechseln. Für den Echtbetrieb ist ein Business-Schlüssel vorgesehen. Betroffene Mails stehen im Protokoll mit `llm_fehler` und müssen vom Inhaber beantwortet werden.
- **2.4 Größenordnung zum Einschätzen:** Im 80er-Lauf waren es im Mittel 2.238 Tokens Eingabe und 142 Tokens Ausgabe je Mail (190.360 Tokens für 80 Mails, rund 0,001 USD je Mail).
- **2.5 Danach prüfen:** Eine Testmail schicken, Zeile im Protokoll ohne `fehler`.

## 3 Antwort von Gemini abgeschnitten oder kein gültiges Format
- **3.1 Wie es aussieht:** In `fehler` steht `format: keine gueltige JSON-Antwort` oder `entwurf_format: ...`. Queue `unklar`, Aktion `eingangsbestaetigung`.
- **3.2 Was der Workflow selbst tut:** Der Code prüft jede Antwort. Unbekannte Werte werden zu `unklar`. Die Ausgabe ist auf 300 Tokens (Klassifikation) und 800 Tokens (Entwurf) begrenzt, eine zu lange Antwort wird abgeschnitten und dadurch ungültig. Folge wie bei 1.
- **3.3 Was der Mensch tut:** Fall selbst beantworten. Wenn es oft passiert: Ausführung in n8n öffnen und die Antwort am Gemini-Knoten ansehen, Prompt oder Grenze prüfen (Technik). Der Prompt-Stand `v0.6` ist eingefroren, Änderungen nur nach Projektentscheidung.

## 4 Inhaber antwortet nicht auf die Freigabe
- **4.1 Wie es aussieht:** Entwurf bleibt in Telegram offen, im Protokoll kein Versand.
- **4.2 Was der Workflow selbst tut:** Nach 20 Stunden eine Erinnerung, danach noch 4 Stunden. Dann Status `timeout`, es wird nichts versendet. Der Inhaber bekommt die Meldung "Nicht versendet – Ticket ist offen, bitte selbst antworten" mit der maskierten Mail (Projektentscheidung).
- **4.3 Was der Mensch tut:** Den Kunden selbst beantworten.

## 5 Telegram nicht erreichbar
- **5.1 Wie es aussieht:** Keine Freigabe- und keine Fehlermeldungen kommen an.
- **5.2 Was der Workflow selbst tut:** Telegram-Knoten versuchen es 3 Mal mit 5 Sekunden Pause. Danach bricht der Lauf ab und der Fehler steht in der Ausführungsliste von n8n.
- **5.3 Was der Mensch tut:** Bot-Token und Chat-ID in n8n prüfen (Technik). Ohne Telegram sind Freigabe und Fehlermeldung nicht möglich: In n8n die Liste der fehlgeschlagenen Ausführungen öffnen und die Fälle von Hand bearbeiten. Tageszusammenfassung (täglich 18 Uhr) bleibt aus.

## 6 Protokoll wird nicht geschrieben (Google Sheets)
- **6.1 Wie es aussieht:** Telegram-Meldung "Protokollzeile konnte nicht geschrieben werden" mit der Zeile zum Nachtragen.
- **6.2 Was der Workflow selbst tut:** 3 Versuche mit 3 Sekunden Pause, dann die Meldung per Telegram. Die Antwort an den Kunden ist davon unabhängig.
- **6.3 Was der Mensch tut:** Die Zeile von Hand ins Sheet eintragen. Ursache prüfen: Dienstkonto hat Bearbeiterrechte auf dem Sheet, Sheet-ID stimmt, Spalten vollständig (23 Spalten).

## 7 Versand der Antwort scheitert (SMTP)
- **7.1 Wie es aussieht:** Im Protokoll steht `versand = fehler` und in `fehler` ein Text mit `versand:`.
- **7.2 Was der Workflow selbst tut:** 3 Versuche mit 5 Sekunden Pause. Der Text der Antwort bleibt im Protokoll erhalten.
- **7.3 Was der Mensch tut:** Zugangsdaten für den SMTP-Versand prüfen (im MVP Gmail mit App-Passwort), danach den Kunden von Hand beantworten.

## 8 Mail kommt nicht im Workflow an (Webhook, n8n oder NUC aus)
- **8.1 Wie es aussieht:** Keine neuen Zeilen im Protokoll, keine Telegram-Meldungen, obwohl Mails ankommen. Der Webhook antwortet mit 403, wenn das Header-Secret fehlt oder falsch ist.
- **8.2 Was der Workflow selbst tut:** Ist n8n nicht erreichbar, leitet der Cloudflare Worker die Mail an das Postfach des Inhabers weiter. Die Variable `FALLBACK_FORWARD` war am 17.11. in `docs/infrastruktur.md` noch als offen vermerkt (nicht geprüft, ob sie gesetzt ist).
- **8.3 Was der Mensch tut:** Die Technik prüft, ob der NUC läuft und n8n und Tunnel erreichbar sind. Das Secret im Worker und in n8n abgleichen. Notfall: Aufbau auf dem Laptop (`laptop/README.md`), Datenstand aus der nächtlichen Sicherung (Skript `backup-sichern.sh`, 3:15 Uhr, 14 Stände).

## 9 Irgendein anderer Schritt bricht ab
- **9.1 Wie es aussieht:** Telegram-Meldung vom Workflow "Fehlermeldung" mit Workflow, Schritt, Fehler und Link zur Ausführung.
- **9.2 Was der Workflow selbst tut:** Der Fehler-Workflow ist als Error Workflow gesetzt und löst automatisch aus.
- **9.3 Was der Mensch tut:** Link öffnen, den roten Schritt ansehen und Eingabe und Ausgabe des Schrittes vergleichen. Die betroffene Mail steht in der Ausführung und kann von Hand beantwortet werden.

## 10 Zuordnungs-Datenbank nicht erreichbar
- **10.1 Wie es aussieht:** Lauf bricht an "Zuordnung speichern" oder "Adresse holen" ab, Fehlermeldung per Telegram (siehe 9).
- **10.2 Was der Workflow selbst tut:** 3 Versuche mit 3 Sekunden Pause. Ohne Adresse wird nichts versendet.
- **10.3 Was der Mensch tut:** Container `mapping-db` auf dem NUC prüfen (Technik). Zuordnungen älter als 90 Tage ohne neuen Kontakt werden bewusst gelöscht.

## 11 Stand der Prüfung
- **11.1 (belegt)** 80er-Lauf am 23.11.: In der Spalte `fehler` steht bei allen 80 Mails nichts. Kein Fall in 1 bis 10 ist dabei real aufgetreten.
- **11.2 (Annahme)** Das Verhalten bei 1 bis 10 stammt aus der Workflow-Definition (`freeze-v0.6`) und dem Code der Knoten, nicht aus einem ausgelösten Ausfall. Offen: Wurde ein Gemini-Ausfall oder ein Limit einmal real ausgelöst (gesperrter Schlüssel, erschöpftes Kontingent)? Wenn ja, die Lauf-Nummern hier eintragen.
- **11.3 (offen)** `FALLBACK_FORWARD` im Worker (siehe 8.2).
