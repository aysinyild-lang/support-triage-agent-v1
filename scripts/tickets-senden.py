#!/usr/bin/env python3
"""
Schickt Tickets im einheitlichen Eingangsformat an den n8n-Webhook.

Eingabe: CSV-Datei (UTF-8) mit den Spalten
    ticket_id, betreff, text, absender_name, absender_adresse
Optional: empfangen_am (z. B. 2026-11-20 09:15 oder 20.11.2026 09:15, ohne Zone = Berlin),
message_id (für den Duplikat-Test). Ticket-Paare (zweite Nachfrage) brauchen empfangen_am. Weitere Spalten werden ignoriert,
Lösungsspalten gehören NICHT in diese Datei.

Aufruf:
    export WEBHOOK_SECRET=...            # derselbe Wert wie in n8n (Header Auth)
    python3 scripts/tickets-senden.py tickets.csv
    python3 scripts/tickets-senden.py tickets.csv --nur DEV-003   # ein einzelnes Ticket
    python3 scripts/tickets-senden.py tickets.csv --pause 12      # Sekunden zwischen Tickets (Standard 12)
    python3 scripts/tickets-senden.py tickets.csv --trocken       # nur anzeigen, nichts senden
    python3 scripts/tickets-senden.py tickets.csv --ab DEV-026    # nach Abbruch ab diesem Ticket weiter

Ohne zusätzliche Pakete lauffähig (nur Python-Standardbibliothek).
"""
import argparse
import csv
import json
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

STANDARD_URL = "https://hooks.aydede.de/webhook/mail-eingang"
PFLICHT = ["ticket_id", "betreff", "text", "absender_name", "absender_adresse"]


BERLIN = ZoneInfo("Europe/Berlin")
FORMATE = ["%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M",
           "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y", "%Y-%m-%d"]


def zeitpunkt(wert) -> str:
    """Eingangszeit als ISO-Zeit mit Zeitzone. Ohne Angabe: jetzt. Ohne Zeitzone: Europe/Berlin."""
    wert = (wert or "").strip()
    if not wert:
        return datetime.now(timezone.utc).isoformat()
    try:
        t = datetime.fromisoformat(wert.replace("Z", "+00:00"))
    except ValueError:
        for f in FORMATE:
            try:
                t = datetime.strptime(wert, f)
                break
            except ValueError:
                continue
        else:
            raise SystemExit(f"Eingangszeit nicht lesbar: {wert!r} (z. B. 2026-11-20 09:15 oder 20.11.2026 09:15)")
    if t.tzinfo is None:
        t = t.replace(tzinfo=BERLIN)
    return t.isoformat()


def payload(zeile: dict) -> dict:
    return {
        "quelle": "testskript",
        "ticket_id": zeile["ticket_id"].strip(),
        "message_id": (zeile.get("message_id") or "").strip() or None,
        "in_reply_to": None,
        "empfangen_am": zeitpunkt(zeile.get("empfangen_am")),
        "absender": {
            "adresse": zeile["absender_adresse"].strip(),
            "name": zeile["absender_name"].strip() or None,
        },
        "an": "support@aydede.de",
        "betreff": zeile["betreff"],
        "text": zeile["text"],
        "text_gekuerzt": False,
        "anhaenge": [],
    }


def senden(url: str, secret: str, daten: dict) -> tuple[int, str]:
    req = urllib.request.Request(
        url,
        data=json.dumps(daten, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-Webhook-Secret": secret,
            # eigene Kennung: Cloudflare blockt die Standardkennung "Python-urllib" (Fehler 1010)
            "User-Agent": "support-triage-testskript/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, r.read().decode("utf-8", "replace")[:200]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:200]
    except urllib.error.URLError as e:
        return 0, str(e.reason)


def main() -> int:
    ap = argparse.ArgumentParser(description="Tickets an den n8n-Webhook senden")
    ap.add_argument("csv_datei")
    ap.add_argument("--url", default=os.environ.get("WEBHOOK_URL_MAIL", STANDARD_URL))
    ap.add_argument("--nur", help="nur dieses ticket_id senden")
    ap.add_argument("--ab", help="erst ab diesem ticket_id senden (z. B. nach einem Abbruch)")
    ap.add_argument("--pause", type=float, default=12.0, help="Sekunden zwischen zwei Tickets (2 Gemini-Aufrufe je Ticket, Ratenlimit im kostenlosen Tarif)")
    ap.add_argument("--trocken", action="store_true", help="nichts senden, nur anzeigen")
    args = ap.parse_args()

    secret = os.environ.get("WEBHOOK_SECRET", "").strip()  # Leerzeichen/Zeilenumbrüche vom Einfügen entfernen
    if not secret and not args.trocken:
        print("WEBHOOK_SECRET ist nicht gesetzt (export WEBHOOK_SECRET=...).", file=sys.stderr)
        return 2

    with open(args.csv_datei, newline="", encoding="utf-8-sig") as f:
        # Komma oder Semikolon (deutsches Excel speichert CSV mit Semikolon)
        kopf = f.readline()
        f.seek(0)
        trenner = ";" if kopf.count(";") > kopf.count(",") else ","
        leser = csv.DictReader(f, delimiter=trenner)
        fehlend = [s for s in PFLICHT if s not in (leser.fieldnames or [])]
        if fehlend:
            print(f"Spalten fehlen in der CSV: {', '.join(fehlend)}", file=sys.stderr)
            return 2
        zeilen = [z for z in leser if not args.nur or z["ticket_id"].strip() == args.nur]
    if args.ab:
        ids = [z["ticket_id"].strip() for z in zeilen]
        if args.ab not in ids:
            print(f"--ab {args.ab}: ticket_id nicht in der CSV.", file=sys.stderr)
            return 1
        zeilen = zeilen[ids.index(args.ab):]

    if not zeilen:
        print("Keine passenden Tickets gefunden.", file=sys.stderr)
        return 1

    ok = 0
    for i, z in enumerate(zeilen, 1):
        daten = payload(z)
        if args.trocken:
            print(json.dumps(daten, ensure_ascii=False))
            continue
        status, antwort = senden(args.url, secret, daten)
        erfolg = 200 <= status < 300
        ok += erfolg
        print(f"[{i}/{len(zeilen)}] {daten['ticket_id']}: HTTP {status}" + ("" if erfolg else f"  {antwort}"))
        if i < len(zeilen):
            time.sleep(args.pause)

    if not args.trocken:
        print(f"Fertig: {ok} von {len(zeilen)} erfolgreich gesendet.")
    return 0 if args.trocken or ok == len(zeilen) else 1


if __name__ == "__main__":
    sys.exit(main())
