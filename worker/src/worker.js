// Cloudflare Email Worker: nimmt Mails an support@aydede.de an,
// zerlegt sie und schickt sie als JSON an den n8n-Webhook.
//
// Benötigte Einstellungen im Worker (Settings → Variables and Secrets):
//   WEBHOOK_URL       (Text)    z. B. https://hooks.aydede.de/webhook/mail-eingang
//   WEBHOOK_SECRET    (Secret)  gleicher Wert wie im n8n-Webhook (Header Auth)
//   FALLBACK_FORWARD  (Text, optional) verifizierte Adresse, an die eine Mail
//                     weitergeleitet wird, wenn n8n nicht erreichbar ist

import PostalMime from "postal-mime";

const MAX_TEXT = 20000; // Zeichen; längere Mails werden gekürzt

function htmlToText(html) {
  return html
    .replace(/<(script|style)[\s\S]*?<\/\1>/gi, "")
    .replace(/<br\s*\/?>/gi, "\n")
    .replace(/<\/(p|div|li|tr|h[1-6])>/gi, "\n")
    .replace(/<[^>]+>/g, "")
    .replace(/&nbsp;/g, " ")
    .replace(/&amp;/g, "&")
    .replace(/&lt;/g, "<")
    .replace(/&gt;/g, ">")
    .replace(/&quot;/g, '"')
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

export default {
  async email(message, env, ctx) {
    const raw = await new Response(message.raw).arrayBuffer();
    const mail = await PostalMime.parse(raw);

    let text = (mail.text || "").trim();
    if (!text && mail.html) text = htmlToText(mail.html);
    const gekuerzt = text.length > MAX_TEXT;
    if (gekuerzt) text = text.slice(0, MAX_TEXT);

    // Einheitliches Format: dasselbe JSON schickt auch das Testskript
    const payload = {
      quelle: "email",
      message_id: mail.messageId || null,
      in_reply_to: mail.inReplyTo || null,
      empfangen_am: new Date().toISOString(),
      absender: {
        adresse: (mail.from && mail.from.address) || message.from,
        name: (mail.from && mail.from.name) || null,
      },
      an: message.to,
      betreff: mail.subject || "",
      text,
      text_gekuerzt: gekuerzt,
      anhaenge: (mail.attachments || []).map((a) => ({
        dateiname: a.filename || null,
        typ: a.mimeType || null,
      })),
    };

    let ok = false;
    let fehler = "";
    try {
      const res = await fetch(env.WEBHOOK_URL, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Webhook-Secret": env.WEBHOOK_SECRET,
        },
        body: JSON.stringify(payload),
      });
      ok = res.ok;
      if (!ok) fehler = `HTTP ${res.status}`;
    } catch (e) {
      fehler = String(e);
    }

    if (ok) return;

    console.error("Webhook fehlgeschlagen:", fehler);
    if (env.FALLBACK_FORWARD) {
      // Mail geht nicht verloren, sondern landet im Fallback-Postfach
      await message.forward(env.FALLBACK_FORWARD);
      return;
    }
    // Ohne Fallback: Cloudflare lehnt die Mail endgültig ab (kein automatischer Wiederholversuch).
    // Der Absender bekommt eine Fehlermeldung und muss die Mail selbst erneut senden.
    message.setReject("Ihre Nachricht konnte gerade nicht verarbeitet werden. Bitte senden Sie sie später erneut.");
  },
};
