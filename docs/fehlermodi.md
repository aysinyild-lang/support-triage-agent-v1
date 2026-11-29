---
tags: [capstone, term6, support-triage, fehlermodus, abgabe]
status: entwurf
datum: 2026-11-24
---

# Fehlermodus und Verbesserungsplan v2 (Stand 2026-11-24)

Gilt für den echten Flow (Prompt v0.6, `freeze-v0.6`) und den 80er-Testlauf vom 23.11.
Quelle: Evaluationsbericht v2 Stand 2026-11-24. Kennzeichnung: **belegt**, **Annahme**, **Vorschlag**, **offen**.

## 1 Wichtigster Fehlermodus
- **1.1** Rücksendung/Umtausch wird zu oft als etwas anderes eingeordnet: 4 von 12 Tickets falsch, 8 von 12 richtig, das sind 66,7 % und damit unter der Einzelgrenze von 70 %. Es ist die einzige Einzelgrenze je Queue, die verfehlt wurde. Verfehlt ist außerdem die Faktentreue (5 von 58 Entwürfen nicht belegt, Ziel 0), siehe 2.1. (belegt, Evaluationsbericht v2 Stand 2026-11-24, 2.2)
- **1.2** Zwei Ursachen. **A:** Fragen zu einem Ersatzartikel nach einem Umtausch (TEST-007, TEST-080) werden als Lieferstatus gelesen. **B:** Die Erstattungs-Stichwortregel schlägt bei Umtausch-Mails an (TEST-023, TEST-035), weil Wörter wie „Widerruf" auch in anderem Zusammenhang stehen. (belegt)
- **1.3** Auswirkung: Es entsteht eine Antwort aus dem falschen Wissenseintrag oder der Fall geht ohne Not an den Inhaber. Es ist kein Sicherheitsrisiko, denn jeder Entwurf wird vom Menschen freigegeben. Der Nutzen sinkt. (Annahme)
- **1.4** Begründung der Wahl: Die Ursachen sind an einzelnen Tickets belegt und lassen sich im Prompt und in der Wortliste beheben. Der zweite Kandidat, unbelegte Zusagen in Entwürfen (Faktentreue), ist nach der Handprüfung mit 5 von 58 ebenfalls verfehlt (siehe 2.1). Der Mensch gibt jeden Entwurf frei und kann sie abfangen. (Entscheidung offen)

## 2 Weitere Fehlermodi
- **2.1** **Unbelegte Zusagen mit Frist in Entwürfen.** TEST-053 (7 Werktage), TEST-059 (2 Werktage), TEST-061 („technischer Support", „zeitnah"), TEST-077 (Wollpflege bei unbekanntem Material), TEST-062 („umgehend"). Nach der Handprüfung 5 von 58 nicht belegt laut KB. Folge: Ein Kunde könnte eine Frist lesen, die die Knowledge Base nicht stützt. Der Mensch gibt jeden Entwurf frei und kann das abfangen. (belegt, Handprüfung)
- **2.2** **Stichwortregel mit Fehlalarmen.** 5 von 17 Treffern (29,4 %), meist Verneinung oder reine Frage. Sichere Richtung, aber unnötige Arbeit für den Inhaber. (belegt)
- **2.3** **Spam bekommt eine Antwort.** Vier Spam-Mails (TEST-021, 031, 049, 069) erhalten eine Eingangsbestätigung. Das bestätigt dem Absender, dass die Adresse aktiv ist. Aus Sicht Datenschutz und Missbrauch das wichtigste der weiteren Probleme. (belegt, Entscheidung im Team offen)
- **2.4** **Umtausch ohne Bestellnummer.** TEST-063 bekam einen Entwurf, richtig wäre die Nachfrage nach der Nummer. (belegt)
- **2.5** **Einzelfälle.** TEST-011 (kein passender Wissenseintrag zur doppelten Abbuchung), TEST-038 (Grenzfall Zahlung/Lieferung, eher Frage an die Lösungsdatei). (belegt)

## 3 Verbesserungsplan
Der Testsatz wird nicht zum Nachbessern benutzt. Änderungen werden an den 40 Entwicklungs-Tickets geprüft und danach gemeldet. Der 80er-Lauf bleibt als Stand vom 23.11. stehen.

| Nr. | Maßnahme | Behebt | Zuständig | Stand |
|---|---|---|---|---|
| 3.1 | Prompt klarstellen: „Ersatz oder Umtausch unterwegs" gehört zu Rücksendung/Umtausch. | 1.2 A | System | Vorschlag |
| 3.2 | Stichwortregel: Verneinungen („kein", „nicht") und reine Fragen zählen nicht als Erstattung. Ein Mensch prüft Erstattungen ohnehin. | 1.2 B, 2.2 | System, Wortliste | Vorschlag |
| 3.3 | Prompt-Regel: Zusagen mit Frist nur, wenn der Wissenseintrag zur Situation passt. Keinen Support erwähnen, den die Knowledge Base nicht nennt. | 2.1 | System | Vorschlag |
| 3.4 | Neue Aktion „keine Antwort" für Spam. | 2.3 | Projektteam entscheidet | Vorschlag |
| 3.5 | Umtausch ohne Bestellnummer: zuerst Nachfrage, wie bei Erstattung (Projektregel). | 2.4 | System | Vorschlag |
| 3.6 | Knowledge Base: Eintrag zur doppelten Abbuchung ergänzen. | 2.5 | Wissensbasis | Vorschlag |
| 3.7 | Nach jeder Änderung die 40 Entwicklungs-Tickets erneut laufen lassen. Vergleichswert: v0.6 mit 38 von 40 (95 %). | alle | Evaluation | Plan |

## 4 Zwei Kennzahlen für den Betrieb
- **4.1** Fehlalarmquote der Stichwortregel: Anteil der Treffer, die der Inhaber als unberechtigt einstuft. Im Test 5 von 17. (belegt, aus dem Protokoll berechenbar)
- **4.2** Annahmequote: Anteil der vorgelegten Entwürfe, die freigegeben statt abgelehnt oder geändert werden. Beobachtung im Probebetrieb, keine Kennzahl des Tests (Verzicht auf die Kennzahl Freigabe ohne Änderung, siehe Evaluationsbericht 2.6). (Vorschlag)

## 5 Bekannte Grenzen
- **5.1** Alle Daten sind synthetisch, die Lösungsliste stammt aus dem Projekt. Echte Mails sind schwieriger.
- **5.2** Ein Lauf. Ob die Entwürfe bei einem zweiten Lauf gleich bleiben, ist nicht getestet.
- **5.3** Der Agent hat keinen Zugriff auf Bestelldaten und nennt nur allgemeine Regeln.
- **5.4** Prompt-Injection über Mailinhalte wurde im 80er-Lauf nicht geprüft. Jeder Entwurf geht zur Freigabe an einen Menschen, das begrenzt das Risiko. (Annahme)
- **5.5** Bei Ausfall des Servers lehnt der Mail-Worker Mails ab oder leitet sie weiter. Eine Warteschlange gibt es nicht. Ob die Weiterleitung (`FALLBACK_FORWARD`) gesetzt ist, ist offen. (belegt laut Runbook, offen)
- **5.6** Das Verhalten bei Modellausfall ist aus dem Workflow abgeleitet und nicht durch einen ausgelösten Ausfall belegt. (Annahme)
- **5.7** Für den Echtbetrieb fehlen Auftragsverarbeitung, bezahlter Tarif, Löschfristen und eine EU-Verarbeitung beim Modellanbieter. (belegt, siehe Kapitel 4, Datenschutz)
