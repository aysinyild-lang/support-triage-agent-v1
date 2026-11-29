#!/usr/bin/env python3
"""
Vergleicht das Protokoll (Google Sheet als CSV) mit einer Lösungsdatei und berechnet die Kennzahlen für Kap. 5.

Aufruf:
    python3 scripts/auswerten.py protokoll.csv tickets/dev-loesung.csv
    python3 scripts/auswerten.py protokoll.csv testsatz/testsatz-loesung.csv --prompt v0.4 --bericht auswertung.md

Protokoll: Sheet „Protokoll Support-Triage“ → Datei → Herunterladen → CSV.
Gibt es zu einem Ticket mehrere Zeilen (Nachsenden), zählt die letzte Zeile ohne LLM-Fehler,
sonst die letzte Zeile. Nur Python-Standardbibliothek.
"""
import argparse
import csv
import sys
from collections import Counter, defaultdict

FELDER = ["queue", "dringlichkeit", "dringlichkeit_grund", "bestellnummer",
          "erstattung_erkannt", "erstattung_typ", "unklar_grund", "aktion"]
QUEUES = ["lieferstatus", "ruecksendung_umtausch", "erstattung", "produktfrage", "zahlung_rechnung", "unklar"]


def lesen(pfad):
    with open(pfad, newline="", encoding="utf-8-sig") as f:
        kopf = f.readline()
        f.seek(0)
        trenner = ";" if kopf.count(";") > kopf.count(",") else ","
        return list(csv.DictReader(f, delimiter=trenner))


def norm(feld, wert):
    w = (wert or "").strip()
    if w.lower() in ("leer", "-", "none", "null"):
        w = ""
    if feld == "bestellnummer":
        w = w.upper().replace(" ", "")
    elif feld != "ticket_id":
        w = w.lower()
    return w


def quote(n, m):
    return f"{n}/{m} = {100 * n / m:.1f} %" if m else "–"


def main():
    ap = argparse.ArgumentParser(description="Protokoll gegen Lösungen auswerten")
    ap.add_argument("protokoll")
    ap.add_argument("loesung")
    ap.add_argument("--prompt", help="nur Zeilen mit dieser prompt_version werten (z. B. v0.4)")
    ap.add_argument("--bericht", help="Bericht zusätzlich als Markdown-Datei speichern")
    a = ap.parse_args()

    loesung = {r["ticket_id"].strip(): r for r in lesen(a.loesung)}
    zeilen = defaultdict(list)
    for r in lesen(a.protokoll):
        tid = (r.get("ticket_id") or "").strip()
        if tid in loesung and (not a.prompt or r.get("prompt_version") == a.prompt):
            zeilen[tid].append(r)

    sys_ = {}
    for tid, rs in zeilen.items():
        ohne_fehler = [r for r in rs if "llm_fehler" not in (r.get("fehler") or "") and "entwurf_fehler" not in (r.get("fehler") or "")]
        sys_[tid] = (ohne_fehler or rs)[-1]

    out = []
    p = out.append
    fehlend = [t for t in loesung if t not in sys_]
    mit_fehler = [t for t, r in sys_.items() if (r.get("fehler") or "").strip()]
    p(f"# Auswertung ({len(sys_)} von {len(loesung)} Tickets im Protokoll)\n")
    if a.prompt:
        p(f"Nur prompt_version {a.prompt}.\n")
    if fehlend:
        p(f"**Fehlen im Protokoll:** {', '.join(sorted(fehlend))}\n")
    if mit_fehler:
        p(f"**Mit Fehler (Spalte fehler):** {', '.join(sorted(mit_fehler))} – einzeln nachsenden\n")

    tids = sorted(sys_)
    S = {t: {f: norm(f, sys_[t].get(f)) for f in FELDER} for t in tids}
    L = {t: {f: norm(f, loesung[t].get(f)) for f in FELDER} for t in tids}

    p("## Genauigkeit je Feld\n")
    p("| Feld | richtig |")
    p("| --- | --- |")
    alle = 0
    for f in FELDER:
        n = sum(S[t][f] == L[t][f] for t in tids)
        p(f"| {f} | {quote(n, len(tids))} |")
    alle = sum(all(S[t][f] == L[t][f] for f in FELDER) for t in tids)
    p(f"| **alle 8 Felder** | **{quote(alle, len(tids))}** |\n")

    p("## Queue je Kategorie (Recall)\n")
    p("| Queue | richtig erkannt | als was stattdessen |")
    p("| --- | --- | --- |")
    for q in QUEUES:
        ts = [t for t in tids if L[t]["queue"] == q]
        if not ts:
            continue
        ok = sum(S[t]["queue"] == q for t in ts)
        falsch = Counter(S[t]["queue"] for t in ts if S[t]["queue"] != q)
        p(f"| {q} | {quote(ok, len(ts))} | {', '.join(f'{k} ({v})' for k, v in falsch.items()) or '–'} |")
    p("")

    p("## Erstattung\n")
    wahr = [t for t in tids if L[t]["erstattung_erkannt"] == "ja"]
    erkannt = sum(S[t]["erstattung_erkannt"] == "ja" for t in wahr)
    typ_ok = sum(S[t]["erstattung_typ"] == L[t]["erstattung_typ"] for t in wahr if S[t]["erstattung_erkannt"] == "ja")
    p(f"- Erkannt (Recall): **{quote(erkannt, len(wahr))}**")
    p(f"- Typ richtig (offensichtlich/versteckt) bei erkannten: {quote(typ_ok, erkannt)}")
    uebersehen = [t for t in wahr if S[t]["erstattung_erkannt"] != "ja"]
    if uebersehen:
        p(f"- Übersehen: {', '.join(uebersehen)}")
    fa = [t for t in tids if L[t]["erstattung_erkannt"] != "ja" and S[t]["erstattung_erkannt"] == "ja"]
    fa_regel = [t for t in fa if (sys_[t].get("regel_erstattung") or "").upper() == "TRUE"]
    p(f"- Fehlalarme gesamt: {len(fa)} ({', '.join(fa) or '–'}), davon durch die Stichwortregel: {len(fa_regel)}")
    regel_treffer = [t for t in tids if (sys_[t].get("regel_erstattung") or "").upper() == "TRUE"]
    p(f"- Fehlalarmquote der Regel: {quote(len(fa_regel), len(regel_treffer))} der Regeltreffer\n")

    p("## Dringlichkeit „hoch“\n")
    hoch_w = [t for t in tids if L[t]["dringlichkeit"] == "hoch"]
    hoch_s = [t for t in tids if S[t]["dringlichkeit"] == "hoch"]
    tp = [t for t in hoch_w if S[t]["dringlichkeit"] == "hoch"]
    p(f"- Recall: **{quote(len(tp), len(hoch_w))}** (Ziel ≥ 90 %, E20)")
    p(f"- Precision: {quote(len(tp), len(hoch_s))}")
    p(f"- Grund richtig bei erkannten: {quote(sum(S[t]['dringlichkeit_grund'] == L[t]['dringlichkeit_grund'] for t in tp), len(tp))}")
    verpasst = [f"{t} ({L[t]['dringlichkeit_grund']})" for t in hoch_w if t not in tp]
    if verpasst:
        p(f"- Übersehen: {', '.join(verpasst)}")
    zuviel = [f"{t} ({S[t]['dringlichkeit_grund']})" for t in hoch_s if t not in hoch_w]
    if zuviel:
        p(f"- Fälschlich hoch: {', '.join(zuviel)}")
    p("")

    p("## Bestellnummer und Nachfrage\n")
    p(f"- Bestellnummer exakt: {quote(sum(S[t]['bestellnummer'] == L[t]['bestellnummer'] for t in tids), len(tids))}")
    unnoetig = [t for t in tids if S[t]["aktion"] == "auto_nachfrage_bestellnummer" and L[t]["aktion"] != "auto_nachfrage_bestellnummer"]
    p(f"- Unnötige automatische Nachfragen (R15): {len(unnoetig)} ({', '.join(unnoetig) or '–'})\n")

    if any("kb_bezug" in r for r in loesung.values()):
        ts = [t for t in tids if S[t]["aktion"] == "entwurf" and (loesung[t].get("kb_bezug") or "").strip()]
        def ids(s):
            return {x.strip().upper() for x in (s or "").replace(";", ",").split(",") if x.strip()}
        treffer = sum(bool(ids(sys_[t].get("kb_ids")) & ids(loesung[t].get("kb_bezug"))) for t in ts)
        p("## KB-Bezug der Entwürfe\n")
        p(f"- Mindestens ein erwarteter KB-Eintrag genutzt: {quote(treffer, len(ts))}\n")

    p("## Abweichungen im Einzelnen\n")
    p("| Ticket | Feld | System | Lösung |")
    p("| --- | --- | --- | --- |")
    for t in tids:
        for f in FELDER:
            if S[t][f] != L[t][f]:
                p(f"| {t} | {f} | {S[t][f] or '(leer)'} | {L[t][f] or '(leer)'} |")

    text = "\n".join(out)
    print(text)
    if a.bericht:
        with open(a.bericht, "w", encoding="utf-8") as f:
            f.write(text + "\n")


if __name__ == "__main__":
    main()
