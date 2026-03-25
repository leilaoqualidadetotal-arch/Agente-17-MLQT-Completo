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

// Track message IDs to avoid processing duplicates or system-sent messages
const sentBySystem = new Set();
const processedMessages = new Set();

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
  console.log('[WA] QR Code pronto');
});

client.on('ready', async () => {
  currentQR = null;
  connectionStatus = 'connected';
  try {
    connectedNumber = client.info?.wid?.user || null;
    console.log(`[WA] CONECTADO! Numero: ${connectedNumber}`);
  } catch(e) {
    console.log('[WA] CONECTADO!');
  }
});

client.on('authenticated', () => console.log('[WA] Autenticado'));
client.on('auth_failure', (msg) => { console.error('[WA] Falha auth:', msg); connectionStatus = 'auth_failure'; });
client.on('disconnected', (reason) => {
  console.log(`[WA] Desconectado: ${reason}`);
  connectionStatus = 'disconnected'; connectedNumber = null; currentQR = null;
  setTimeout(() => client.initialize().catch(e => console.error('[WA] Erro reinit:', e.message)), 10000);
});

// Forward message to backend webhook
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
    console.log(`[WA] << WEBHOOK resp: ${resp.status} -> ${JSON.stringify(result)}`);
  } catch (err) {
    console.error(`[WA] !! WEBHOOK erro: ${err.message}`);
  }
}

// ========== MESSAGE HANDLERS ==========

// Handler 1: Incoming messages from OTHER people
client.on('message', async (msg) => {
  if (msg.from.endsWith('@g.us') || msg.from === 'status@broadcast') return;
  if (!msg.body?.trim()) return;

  const phone = msg.from.replace('@c.us', '');
  const msgId = msg.id?._serialized || msg.id?.id || String(Date.now());

  console.log(`[WA] [message] de +${phone}: "${msg.body.trim().substring(0, 80)}"`);
  await forwardToBackend(phone, msg.body.trim(), msg._data?.notifyName || '', msgId);
});

// Handler 2: ALL messages (backup for incoming + self-test detection)
client.on('message_create', async (msg) => {
  const msgId = msg.id?._serialized || msg.id?.id || '';

  // Skip system-sent messages
  if (sentBySystem.has(msgId)) {
    sentBySystem.delete(msgId);
    return;
  }

  // Skip already processed
  if (processedMessages.has(msgId)) return;

  // Skip groups and broadcasts
  const chatId = msg.from || msg.to || '';
  if (chatId.endsWith('@g.us') || chatId === 'status@broadcast') return;

  const text = msg.body?.trim();
  if (!text) return;

  // Case A: Incoming from other person (backup if 'message' event didn't fire)
  if (!msg.fromMe) {
    const phone = msg.from.replace('@c.us', '').replace('@lid', '');
    console.log(`[WA] [create-backup] de +${phone}: "${text.substring(0, 80)}"`);
    await forwardToBackend(phone, text, msg._data?.notifyName || '', msgId);
    return;
  }

  // Case B: fromMe = true -> This is either:
  //   a) The user manually typing a reply in a guest conversation (self-test)
  //   b) A message sent by the user from their phone (not via our API)
  // In BOTH cases, if the message is in a 1:1 chat, we should check
  // if the OTHER party is a guest and forward the message as their reply.
  // 
  // WHY: When testing with own number, the reply shows as fromMe with
  // msg.to being a LID (internal WhatsApp ID), not a phone number.
  // We can't match by msg.to. Instead, we ask the backend to match.
  
  // Get the chat to find the real phone number of the other person
  try {
    const chat = await msg.getChat();
    if (chat.isGroup) return;
    
    // chat.id.user gives us the real phone number of the other person
    const otherPhone = chat.id?.user || '';
    if (!otherPhone || otherPhone.includes('lid')) {
      // LID chat - this is likely a self-message or unresolvable
      // Forward to backend with connected number as phone (self-test)
      if (connectedNumber) {
        console.log(`[WA] [self-test] "${text.substring(0, 80)}"`);
        await forwardToBackend(connectedNumber, text, 'self-test', msgId);
      }
      return;
    }

    console.log(`[WA] [manual-msg] chat com +${otherPhone}: "${text.substring(0, 80)}"`);
    await forwardToBackend(otherPhone, text, '', msgId);
  } catch(e) {
    // Fallback: try with connected number for self-test
    if (connectedNumber) {
      console.log(`[WA] [fallback-self] "${text.substring(0, 80)}"`);
      await forwardToBackend(connectedNumber, text, 'self-test', msgId);
    }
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
  if (connectionStatus !== 'connected') return res.status(503).json({ error: 'WhatsApp nao conectado', status: connectionStatus });

  try {
    let cleanPhone = phone.replace(/\D/g, '');

    // For BR numbers, try both formats (with and without 9th digit)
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
        const chatId = tryPhone + '@c.us';
        sentMsg = await client.sendMessage(chatId, message);
        cleanPhone = tryPhone;
        break;
      } catch(e) {
        lastError = e;
        console.log(`[WA] Falha com ${tryPhone}: ${e.message}. Tentando proximo...`);
      }
    }

    if (!sentMsg) {
      throw lastError || new Error('Falha ao enviar para todos os formatos');
    }

    const sentId = sentMsg.id?._serialized || sentMsg.id?.id || '';
    sentBySystem.add(sentId);
    setTimeout(() => sentBySystem.delete(sentId), 120000);

    console.log(`[WA] ENVIADO para +${cleanPhone}: "${message.substring(0, 80)}..."`);
    res.json({ success: true, messageId: sentId, status: 'sent', to: cleanPhone });
  } catch (err) {
    console.error(`[WA] ERRO envio para ${phone}: ${err.message}`);
    res.status(500).json({ error: `Erro ao enviar para ${phone}: ${err.message}` });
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
