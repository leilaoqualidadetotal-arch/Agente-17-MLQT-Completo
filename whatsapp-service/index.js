const { Client, LocalAuth } = require('whatsapp-web.js');
const express = require('express');
const QRCode = require('qrcode');

const app = express();
app.use(express.json());

const PORT = 8085;
const BACKEND_WEBHOOK = process.env.BACKEND_WEBHOOK || 'http://localhost:8001/api/webhook/whatsapp-incoming';
const SESSION_DIR = '/app/whatsapp-service/wwebjs_auth';

let currentQR = null;
let connectionStatus = 'initializing';
let connectedNumber = null;

// Dedup: messages already forwarded to webhook
const processedMessages = new Set();
// Track: messages sent by our API (to prevent echo)
const sentBySystem = new Set();

const client = new Client({
  authStrategy: new LocalAuth({ dataPath: SESSION_DIR }),
  puppeteer: {
    headless: true,
    executablePath: '/usr/bin/chromium',
    args: [
      '--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage',
      '--disable-accelerated-2d-canvas', '--no-first-run', '--disable-gpu',
      '--single-process', '--no-zygote', '--disable-extensions',
    ]
  }
});

client.on('qr', async (qr) => {
  currentQR = await QRCode.toDataURL(qr);
  connectionStatus = 'waiting_qr';
  console.log('[WA] QR Code pronto');
});

client.on('ready', async () => {
  currentQR = null;
  connectionStatus = 'connected';
  try { connectedNumber = client.info?.wid?.user || null; } catch(e) {}
  console.log(`[WA] CONECTADO! Numero: ${connectedNumber}`);
});

client.on('authenticated', () => console.log('[WA] Autenticado'));
client.on('auth_failure', (msg) => { console.error('[WA] Falha auth:', msg); connectionStatus = 'auth_failure'; });
client.on('disconnected', (reason) => {
  console.log(`[WA] Desconectado: ${reason}`);
  connectionStatus = 'disconnected'; connectedNumber = null; currentQR = null;
  setTimeout(() => client.initialize().catch(e => console.error('[WA] Erro reinit:', e.message)), 10000);
});

// Forward incoming message to backend
async function forwardToBackend(phone, text, pushName, messageId) {
  if (processedMessages.has(messageId)) return;
  processedMessages.add(messageId);
  setTimeout(() => processedMessages.delete(messageId), 300000);

  console.log(`[WA] >> WEBHOOK: +${phone}: "${text.substring(0, 80)}"`);
  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 50000);
    const resp = await fetch(BACKEND_WEBHOOK, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ from: phone, body: text, pushName, messageId }),
      signal: controller.signal
    });
    clearTimeout(timeout);
    const result = await resp.json();
    console.log(`[WA] << WEBHOOK: ${resp.status} -> ${JSON.stringify(result)}`);
  } catch (err) {
    console.error(`[WA] !! WEBHOOK erro: ${err.message}`);
  }
}

// ========== SINGLE MESSAGE HANDLER ==========
// ONLY process messages that are NOT from the connected account.
// This prevents the infinite loop: system sends msg -> message_create fires
// -> handler forwards to backend -> backend replies -> sends msg -> LOOP.

client.on('message', async (msg) => {
  // 'message' event fires ONLY for incoming messages from other people.
  // It does NOT fire for messages sent by the connected account.
  // This is the ONLY handler that forwards to the backend.

  // Skip groups, broadcasts, empty
  if (msg.from.endsWith('@g.us') || msg.from === 'status@broadcast') return;
  if (!msg.body?.trim()) return;

  const phone = msg.from.replace('@c.us', '');
  const msgId = msg.id?._serialized || msg.id?.id || String(Date.now());
  const text = msg.body.trim();
  const pushName = msg._data?.notifyName || '';

  console.log(`[WA] RECEBIDA de +${phone} (${pushName}): "${text.substring(0, 100)}"`);
  await forwardToBackend(phone, text, pushName, msgId);
});

// Log outgoing messages (for debugging only - NO forwarding to webhook)
client.on('message_create', async (msg) => {
  if (msg.fromMe) {
    const to = msg.to?.replace('@c.us', '').replace(/@.*/, '') || '?';
    console.log(`[WA] ENVIADA para +${to}: "${(msg.body || '').substring(0, 60)}..."`);
  }
});

// ===== API ENDPOINTS =====

app.get('/status', (req, res) => {
  res.json({
    status: connectionStatus,
    connected: connectionStatus === 'connected',
    number: connectedNumber,
    hasQR: !!currentQR,
  });
});

app.get('/qr', (req, res) => {
  if (connectionStatus === 'connected') return res.json({ status: 'connected', number: connectedNumber, qr: null });
  res.json({ status: connectionStatus, qr: currentQR || null });
});

app.post('/send', async (req, res) => {
  const { phone, message } = req.body;
  if (!phone || !message) return res.status(400).json({ error: 'phone e message obrigatorios' });
  if (connectionStatus !== 'connected') return res.status(503).json({ error: 'WhatsApp nao conectado' });

  try {
    let cleanPhone = phone.replace(/\D/g, '');

    // For BR numbers, try both formats (with/without 9th digit)
    const phonesToTry = [cleanPhone];
    if (cleanPhone.startsWith('55') && cleanPhone.length === 13) {
      phonesToTry.push('55' + cleanPhone.substring(2, 4) + cleanPhone.substring(5));
    } else if (cleanPhone.startsWith('55') && cleanPhone.length === 12) {
      phonesToTry.push('55' + cleanPhone.substring(2, 4) + '9' + cleanPhone.substring(4));
    }

    let sentMsg = null;
    let lastError = null;
    for (const tryPhone of phonesToTry) {
      try {
        sentMsg = await client.sendMessage(tryPhone + '@c.us', message);
        cleanPhone = tryPhone;
        break;
      } catch(e) {
        lastError = e;
        console.log(`[WA] Falha ${tryPhone}: ${e.message}`);
      }
    }

    if (!sentMsg) throw lastError || new Error('Falha ao enviar');

    const sentId = sentMsg.id?._serialized || '';
    sentBySystem.add(sentId);
    setTimeout(() => sentBySystem.delete(sentId), 120000);

    console.log(`[WA] API ENVIOU para +${cleanPhone}`);
    res.json({ success: true, messageId: sentId, status: 'sent', to: cleanPhone });
  } catch (err) {
    console.error(`[WA] ERRO envio: ${err.message}`);
    res.status(500).json({ error: `Erro: ${err.message}` });
  }
});

app.post('/disconnect', async (req, res) => {
  try { await client.logout(); } catch(e) {}
  connectionStatus = 'disconnected'; connectedNumber = null; currentQR = null;
  res.json({ status: 'disconnected' });
});

app.post('/reconnect', async (req, res) => {
  if (connectionStatus === 'connected') return res.json({ status: 'already_connected', number: connectedNumber });
  const fs = require('fs');
  try { fs.rmSync(SESSION_DIR, { recursive: true, force: true }); } catch(e) {}
  connectionStatus = 'initializing'; currentQR = null; connectedNumber = null;
  try { await client.destroy(); } catch(e) {}
  setTimeout(() => client.initialize().catch(e => console.error('[WA] Erro reinit:', e.message)), 2000);
  res.json({ status: 'reconnecting' });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[WA Service] Porta ${PORT}`);
  client.initialize().catch(e => { console.error('[WA] Erro init:', e.message); connectionStatus = 'error'; });
});
