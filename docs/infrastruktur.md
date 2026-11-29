# Infrastruktur (Stand 17.11.2026)

## NUC (Prototyp)

- Intel NUC8i5BEK, Ubuntu Server, Docker
- `/srv/automation`: n8n, Postgres (n8n-intern), `mapping-db` (Zuordnung Hash → Adresse)
- `mapping-db` hängt nur im internen Netz `mapping` (kein Internet, kein Port nach außen); nur n8n erreicht sie
- App-User `mapping_app`: SELECT, INSERT, UPDATE; DELETE wird verweigert (getestet)
- n8n-Editor nur über Tailscale erreichbar, Webhooks öffentlich über den Cloudflare Tunnel

## Cloudflare

- Domain `aydede.de`, Nameserver bei Cloudflare
- Tunnel `nuc` (cloudflared im Host-Netz), Route `hooks.aydede.de`, Pfad
  `^/(webhook|webhook-test|webhook-waiting|form-waiting)/` → `http://localhost:5678`
- Email Routing: `support@aydede.de` → Worker `mail-eingang`, alle anderen Adressen: Drop
- Worker-Variablen: `WEBHOOK_URL` (Text), `WEBHOOK_SECRET` (Secret), `FALLBACK_FORWARD` (noch offen)

## n8n

- Webhook `POST /webhook/mail-eingang`, abgesichert per Header Auth `X-Webhook-Secret` (ohne Secret: 403)
- Umgebung: `HASH_SECRET`, `NODE_FUNCTION_ALLOW_BUILTIN=crypto`, `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`
- Credentials (Namen): Kunden-Mapping (Postgres), Telegram API, Mail-Eingang Secret (Header Auth)

## Telegram

- Bot über @BotFather, Freigabe per „Send Message and Wait for Response“ (Approve/Disapprove), getestet 17.11.

## Einheitliches Eingangsformat (Worker und Testskript)

```json
{
  "quelle": "email",
  "ticket_id": null,
  "message_id": "<...>",
  "in_reply_to": null,
  "empfangen_am": "2026-11-17T10:57:30Z",
  "absender": { "adresse": "kunde@example.com", "name": "Max Muster" },
  "an": "support@aydede.de",
  "betreff": "Paket beschädigt",
  "text": "…",
  "text_gekuerzt": false,
  "anhaenge": []
}
```

Das Testskript schickt dasselbe Format und füllt zusätzlich `ticket_id` (z. B. `TEST-001`).
