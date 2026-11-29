# Laptop-Backup (Notfall, falls der NUC ausfällt)

Gleicher Aufbau wie auf dem NUC (n8n 2.47.4, Postgres, mapping-db), Daten aus den nächtlichen Sicherungen
(`scripts/backup-sichern.sh` auf dem NUC). Editor lokal unter http://localhost:5678.

## Einmalig / regelmäßig aktualisieren (PowerShell, Ordner `laptop`)

```
.\holen.ps1            # neueste Sicherungen + .env vom NUC holen
.\wiederherstellen.ps1 # einspielen und n8n starten
```

`.env` und `sicherung\` enthalten Geheimnisse bzw. Kundenadressen und sind per `.gitignore` ausgeschlossen.

## Notfall: NUC ist aus

1. Sicherstellen, dass der NUC wirklich aus ist (sonst teilen sich NUC und Laptop die Webhooks).
2. `TUNNEL_TOKEN` in `.env` eingetragen? Dann: `docker compose --profile notfall up -d`
3. Testmail an support@aydede.de → Telegram-Freigabe kommt vom Laptop.
4. Wenn der NUC wieder läuft: `docker compose stop cloudflared`.
