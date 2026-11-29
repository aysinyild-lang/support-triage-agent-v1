# Stichwortliste Erstattungsregel (v1.0)

Zweck: Die feste Regel vor dem LLM. Trifft ein Wortstamm, gilt die Mail als Erstattungsfall und geht zum Menschen.

## Vorverarbeitung

Betreff und Text zusammenfügen, dann:

1. alles in Kleinbuchstaben
2. ä → ae, ö → oe, ü → ue, ß → ss
3. mehrere Leerzeichen und Zeilenumbrüche zu einem Leerzeichen

Danach reicht eine einfache Teilstring-Suche. So werden auch „Rueckerstattung“, „RÜCKERSTATTUNG“ und Zeilenumbrüche mitten in „Geld zurück“ erkannt.

## Wortstämme

| Wortstamm (nach Vorverarbeitung) | trifft zum Beispiel |
|---|---|
| `geld zurueck` | Geld zurück, mein Geld zurück haben |
| `erstatt` | Erstattung, Rückerstattung, erstatten, zurückerstattet |
| `widerruf` | Widerruf, widerrufe, Widerrufsrecht |
| `chargeback` | Chargeback |
| `rueckbuch` | Rückbuchung, rückbuchen |
| `zurueckbuch` | zurückbuchen, Zurückbuchung |
| `rueckzahl` | Rückzahlung |
| `zurueckzahl` | zurückzahlen, zurückgezahlt |
| `kaufpreis zurueck` | Kaufpreis zurück |
| `betrag zurueck` | Betrag zurück, Betrag zurücküberweisen |

Als regulärer Ausdruck:

```
geld zurueck|erstatt|widerruf|chargeback|rueckbuch|zurueckbuch|rueckzahl|zurueckzahl|kaufpreis zurueck|betrag zurueck
```

## Bewusst nicht in der Liste

- `storno`, `stornieren`: häufig ohne Geldforderung (Bestellung vor Versand ändern).
- `zurueckschicken`, `retoure`, `ruecksendung`: normale Rücksendefragen, würden die Queue Rücksendung/Umtausch überfluten.
- `gutschrift`, `gutschreiben`, `ueberweisen`: zu unscharf. Solche Fälle sind die „versteckten“ Erstattungen, die das LLM erkennen muss.
- `paypal fall`, `kaeuferschutz`: Drohung, aber nicht immer eine Geldforderung. Bei Bedarf nach dem Dev-Lauf ergänzen.

## Bekannte Fehlalarme

Die Regel trifft auch Mails, die nur nach einer Regelung fragen. Im Dev-Satz sind das DEV-017 („Wie lange gilt das Widerrufsrecht?“) und DEV-033 („Ich habe eine Rückerstattung bekommen, wofür?“). Die Fehlalarmquote wird im Testsatz separat ausgewiesen (Abstimmung Punkt 4).

## Bekannte Lücken

- Tippfehler im Stichwort („Rückerstatung“, „Wiederruf“) trifft die Regel nicht. Das LLM ist die zweite Stufe.
- Das Wort „Geld“ allein steht nicht in der Liste („will mein Geld“, DEV-006).
