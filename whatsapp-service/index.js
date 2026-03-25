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

// Track IDs: messages sent by the system API
const sentBySystem = new Set();
// Track IDs: messages already forwarded to webhook (dedup)
const processedMessages = new Set();

// Normalize BR phone: strip +, ensure consistent format
function normalizePhone(phone) {
  let n = String(phone).replace(/\D/g, '');
  // Remove leading + if present
  // For BR: could be 5531999394759 (13) or 553199394759 (12)
  // Normalize to the SHORTER form (without 9th digit) for comparison
  if (n.startsWith('55') && n.length === 13) {
    const ddd = n.substring(2, 4);
    const rest = n.substring(5); // skip the 9th digit
    return `55${ddd}${rest}`;
  }
  return n;
}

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
    console.log(`[WA] CONECTADO! Numero: ${connectedNumber}`);
  } catch(e) {
    console.log('[WA] CONECTADO!');
  }
});

client.on('authenticated', () => console.log('[WA] Autenticado'));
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

// Forward message to backend
async function forwardToBackend(phone, text, pushName, messageId) {
  // Dedup check
  if (processedMessages.has(messageId)) return;
  processedMessages.add(messageId);
  setTimeout(() => processedMessages.delete(messageId), 120000);

  console.log(`[WA] >> ENCAMINHANDO ao backend: +${phone}: "${text}"`);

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
    console.log(`[WA] << Webhook resposta: ${resp.status} -> ${JSON.stringify(result)}`);
  } catch (err) {
    console.error(`[WA] !! Webhook ERRO: ${err.message}`);
  }
}

// ========== MESSAGE HANDLERS ==========

// Handler 1: 'message' event - fires for incoming messages from OTHER people
client.on('message', async (msg) => {
  if (msg.from.endsWith('@g.us') || msg.from === 'status@broadcast') return;
  if (!msg.body?.trim()) return;

  const phone = msg.from.replace('@c.us', '');
  const msgId = msg.id?._serialized || msg.id?.id || String(Date.now());

  console.log(`[WA] [message] de +${phone}: "${msg.body.trim()}"`);
  await forwardToBackend(phone, msg.body.trim(), msg._data?.notifyName || '', msgId);
});

// Handler 2: 'message_create' - fires for ALL messages (backup + self-test)
client.on('message_create', async (msg) => {
  const msgId = msg.id?._serialized || msg.id?.id || '';

  // Skip messages sent by our API
  if (sentBySystem.has(msgId)) {
    sentBySystem.delete(msgId);
    return;
  }

  // Already processed by 'message' handler?
  if (processedMessages.has(msgId)) return;

  // Case A: Message FROM another person (backup if 'message' didn't fire)
  if (!msg.fromMe && msg.from && !msg.from.endsWith('@g.us') && msg.from !== 'status@broadcast') {
    const phone = msg.from.replace('@c.us', '');
    const text = msg.body?.trim();
    if (!text) return;

    console.log(`[WA] [message_create BACKUP] de +${phone}: "${text}"`);
    await forwardToBackend(phone, text, msg._data?.notifyName || '', msgId);
    return;
  }

  // Case B: Self-test or user manually typing in a guest conversation
  if (msg.fromMe && msg.to && !msg.to.endsWith('@g.us')) {
    const targetPhone = msg.to.replace('@c.us', '').replace('@lid', '');
    const text = msg.body?.trim();
    if (!text) return;

    // Check if the target is the connected number (self-test)
    // Use normalized comparison to handle 9th digit differences
    const normalizedTarget = normalizePhone(targetPhone);
    const normalizedConnected = connectedNumber ? normalizePhone(connectedNumber) : '';

    if (normalizedConnected && normalizedTarget === normalizedConnected) {
      console.log(`[WA] [AUTO-TESTE] Mensagem para si mesmo: "${text}"`);
      // In self-test, the user IS the guest. Forward their reply.
      await forwardToBackend(targetPhone, text, 'self-test', msgId);
      return;
    }

    // Not self-test, but user typing manually in a guest chat
    // This could be the user testing - we should NOT forward this
    // (the agent sends messages via the API, not manually)
    console.log(`[WA] [MANUAL] para +${targetPhone}: "${text}" (ignorando - nao e auto-teste)`);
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
  res.json({ status: connectionStatus, qr: currentQR || null });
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
    let cleanPhone = phone.replace(/\D/g, '');

    // Try to find the correct WhatsApp ID for the number
    const chatId = cleanPhone + '@c.us';
    let finalPhone = cleanPhone;
    let verified = false;

    // Skip verification for own number (self-test)
    const normalizedClean = normalizePhone(cleanPhone);
    const normalizedOwn = connectedNumber ? normalizePhone(connectedNumber) : '';
    const isSelfMessage = normalizedOwn && normalizedClean === normalizedOwn;

    if (isSelfMessage) {
      // Sending to self - use connected number format directly
      finalPhone = connectedNumber;
      verified = true;
    } else {
      // Try to verify number on WhatsApp
      const phonesToTry = [cleanPhone];
      // For BR: try with/without 9th digit
      if (cleanPhone.startsWith('55') && cleanPhone.length === 13) {
        phonesToTry.push('55' + cleanPhone.substring(2, 4) + cleanPhone.substring(5));
      } else if (cleanPhone.startsWith('55') && cleanPhone.length === 12) {
        phonesToTry.push('55' + cleanPhone.substring(2, 4) + '9' + cleanPhone.substring(4));
      }

      for (const tryPhone of phonesToTry) {
        try {
          const numId = await client.getNumberId(tryPhone);
          if (numId) {
            finalPhone = numId.user;
            verified = true;
            break;
          }
        } catch(e) {}
      }

      if (!verified) {
        console.log(`[WA] AVISO: +${cleanPhone} nao verificado. Tentando enviar...`);
      }
    }

    const finalChatId = finalPhone + '@c.us';
    const sentMsg = await client.sendMessage(finalChatId, message);
    const sentId = sentMsg.id?._serialized || sentMsg.id?.id || '';

    sentBySystem.add(sentId);
    setTimeout(() => sentBySystem.delete(sentId), 120000);

    console.log(`[WA] ENVIADO para +${cleanPhone}: "${message.substring(0, 80)}..."`);
    res.json({ success: true, messageId: sentId, status: 'sent', to: cleanPhone });
  } catch (err) {
    console.error(`[WA] ERRO envio para ${phone}: ${err.message}`);

    // Provide helpful error message
    let userMsg = err.message;
    if (err.message.includes('LID') || err.message.includes('not found')) {
      userMsg = `Numero ${phone} nao encontrado no WhatsApp. Verifique se o numero esta correto e tem WhatsApp ativo.`;
    }
    res.status(500).json({ error: userMsg });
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
  console.log(`[WA Service] Porta ${PORT}`);
  client.initialize().catch(e => {
    console.error('[WA] Erro ao inicializar:', e.message);
    connectionStatus = 'error';
  });
});
