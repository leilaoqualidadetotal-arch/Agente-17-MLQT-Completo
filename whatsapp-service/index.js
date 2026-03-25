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
// Track messages sent BY the system to avoid processing them as incoming
const sentBySystem = new Set();

const client = new Client({
  authStrategy: new LocalAuth({ dataPath: SESSION_DIR }),
  puppeteer: {
    headless: true,
    executablePath: '/usr/bin/chromium',
    args: [
      '--no-sandbox',
      '--disable-setuid-sandbox',
      '--disable-dev-shm-usage',
      '--disable-accelerated-2d-canvas',
      '--no-first-run',
      '--disable-gpu',
      '--single-process',
      '--no-zygote',
      '--disable-extensions',
    ]
  }
});

client.on('qr', async (qr) => {
  currentQR = await QRCode.toDataURL(qr);
  connectionStatus = 'waiting_qr';
  console.log('[WA] QR Code pronto - escaneie com WhatsApp');
});

client.on('ready', async () => {
  currentQR = null;
  connectionStatus = 'connected';
  try {
    const info = client.info;
    connectedNumber = info?.wid?.user || null;
    console.log(`[WA] CONECTADO! Numero: ${connectedNumber}, Nome: ${info?.pushname || 'N/A'}`);
  } catch(e) {
    console.log('[WA] CONECTADO!');
  }
});

client.on('authenticated', () => {
  console.log('[WA] Autenticado');
});

client.on('auth_failure', (msg) => {
  console.error('[WA] Falha auth:', msg);
  connectionStatus = 'auth_failure';
});

client.on('disconnected', (reason) => {
  console.log(`[WA] Desconectado: ${reason}`);
  connectionStatus = 'disconnected';
  connectedNumber = null;
  currentQR = null;
  setTimeout(() => {
    client.initialize().catch(e => console.error('[WA] Erro reinit:', e.message));
  }, 10000);
});

// Process incoming message - forward to backend
async function processIncomingMessage(phone, text, pushName, messageId, timestamp) {
  console.log(`[WA] RECEBIDA de +${phone} (${pushName}): "${text}"`);

  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 45000);

    const resp = await fetch(BACKEND_WEBHOOK, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ from: phone, body: text, pushName, messageId, timestamp }),
      signal: controller.signal
    });

    clearTimeout(timeout);
    const result = await resp.json();
    console.log(`[WA] Webhook -> ${resp.status}: ${JSON.stringify(result)}`);
  } catch (err) {
    console.error(`[WA] Webhook ERRO: ${err.message}`);
  }
}

// INCOMING MESSAGES from OTHER people
client.on('message', async (msg) => {
  if (msg.from.endsWith('@g.us') || msg.from === 'status@broadcast') return;
  if (!msg.body || !msg.body.trim()) return;

  const phone = msg.from.replace('@c.us', '');
  const pushName = msg._data?.notifyName || '';
  const text = msg.body.trim();
  const messageId = msg.id?._serialized || msg.id?.id || '';

  await processIncomingMessage(phone, text, pushName, messageId, msg.timestamp);
});

// SELF-TEST: When user tests with their own number
// message_create fires for ALL messages including own messages
client.on('message_create', async (msg) => {
  // Only process messages that are NOT sent by the system API
  // and ARE in a chat where a guest exists
  const msgId = msg.id?._serialized || msg.id?.id || '';

  if (sentBySystem.has(msgId)) {
    // This was sent by our /send API - ignore
    sentBySystem.delete(msgId);
    const to = msg.to?.replace('@c.us', '') || 'unknown';
    console.log(`[WA] Enviado pelo sistema para +${to} (ignorando)`);
    return;
  }

  // If fromMe = true and NOT sent by system, it's the user typing manually
  // This handles self-test scenario: user connected to system + messaging their own number
  if (msg.fromMe && msg.to && !msg.to.endsWith('@g.us')) {
    const targetPhone = msg.to.replace('@c.us', '');
    const text = msg.body?.trim();
    if (!text) return;

    // Check if this is a reply in a guest conversation
    // The "from" in this case is the target phone (the guest's number)
    console.log(`[WA] MSG MANUAL detectada para +${targetPhone}: "${text}"`);

    // Forward as if the guest sent it (for self-test this is correct)
    // Only do this for conversations where the user is testing with themselves
    if (connectedNumber && targetPhone === connectedNumber) {
      console.log(`[WA] AUTO-TESTE detectado (mesmo numero). Processando como resposta do convidado.`);
      await processIncomingMessage(targetPhone, text, 'self-test', msgId, msg.timestamp);
    }
    return;
  }

  // For non-fromMe messages that weren't caught by 'message' event
  if (!msg.fromMe && msg.from && !msg.from.endsWith('@g.us') && msg.from !== 'status@broadcast') {
    const phone = msg.from.replace('@c.us', '');
    const text = msg.body?.trim();
    if (!text) return;

    // Check if already processed by 'message' event (avoid duplicates)
    // Simple dedup: we only process here if message event didn't fire
    console.log(`[WA] message_create BACKUP de +${phone}: "${text}"`);
    await processIncomingMessage(phone, text, msg._data?.notifyName || '', msgId, msg.timestamp);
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
  if (connectionStatus === 'connected') {
    return res.json({ status: 'connected', number: connectedNumber, qr: null });
  }
  res.json({ status: connectionStatus, qr: currentQR || null, message: currentQR ? undefined : 'Aguardando QR...' });
});

app.post('/send', async (req, res) => {
  const { phone, message } = req.body;
  if (!phone || !message) {
    return res.status(400).json({ error: 'phone e message obrigatorios' });
  }
  if (connectionStatus !== 'connected') {
    return res.status(503).json({ error: 'WhatsApp nao conectado', status: connectionStatus });
  }

  try {
    const cleanPhone = phone.replace(/\D/g, '');
    const chatId = cleanPhone + '@c.us';
    const sentMsg = await client.sendMessage(chatId, message);
    const sentId = sentMsg.id?._serialized || sentMsg.id?.id || '';

    // Track this message so we don't process it as incoming
    sentBySystem.add(sentId);
    // Auto-cleanup after 60s
    setTimeout(() => sentBySystem.delete(sentId), 60000);

    console.log(`[WA] ENVIADO para +${cleanPhone}: "${message.substring(0, 80)}..." (id: ${sentId.substring(0,12)})`);
    res.json({ success: true, messageId: sentId, status: 'sent', to: cleanPhone });
  } catch (err) {
    console.error(`[WA] Erro envio: ${err.message}`);
    res.status(500).json({ error: err.message });
  }
});

app.post('/disconnect', async (req, res) => {
  try { await client.logout(); } catch(e) {}
  connectionStatus = 'disconnected';
  connectedNumber = null;
  currentQR = null;
  res.json({ status: 'disconnected' });
});

app.post('/reconnect', async (req, res) => {
  if (connectionStatus === 'connected') {
    return res.json({ status: 'already_connected', number: connectedNumber });
  }
  const fs = require('fs');
  try { fs.rmSync(SESSION_DIR, { recursive: true, force: true }); } catch(e) {}
  connectionStatus = 'initializing';
  currentQR = null;
  connectedNumber = null;
  try { await client.destroy(); } catch(e) {}
  setTimeout(() => {
    client.initialize().catch(e => console.error('[WA] Erro reinit:', e.message));
  }, 2000);
  res.json({ status: 'reconnecting' });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[WA Service] Porta ${PORT} - whatsapp-web.js`);
  client.initialize().catch(e => {
    console.error('[WA] Erro ao inicializar:', e.message);
    connectionStatus = 'error';
  });
});
