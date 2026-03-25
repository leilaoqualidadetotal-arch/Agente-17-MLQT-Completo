const { Client, LocalAuth } = require('whatsapp-web.js');
const express = require('express');
const QRCode = require('qrcode');
const fs = require('fs');

const app = express();
app.use(express.json());

const PORT = 8085;
const BACKEND_WEBHOOK = process.env.BACKEND_WEBHOOK || 'http://localhost:8001/api/webhook/whatsapp-incoming';
const SESSION_DIR = '/app/whatsapp-service/wwebjs_auth';

let currentQR = null;
let connectionStatus = 'initializing';
let connectedNumber = null;
let waClient = null;
let initInProgress = false;

// Dedup: messages already forwarded to webhook
const processedMessages = new Set();
// Track: messages sent by our API (to prevent echo)
const sentBySystem = new Set();
// Map: LID -> real phone number (populated when we send messages)
const lidToPhone = new Map();

function createClient() {
  return new Client({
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
}

function setupClientEvents(client) {
  client.on('qr', async (qr) => {
    try {
      currentQR = await QRCode.toDataURL(qr);
      connectionStatus = 'waiting_qr';
      console.log('[WA] QR Code gerado - pronto para escanear');
    } catch (e) {
      console.error('[WA] Erro ao gerar QR:', e.message);
    }
  });

  client.on('ready', async () => {
    currentQR = null;
    connectionStatus = 'connected';
    initInProgress = false;
    try { connectedNumber = client.info?.wid?.user || null; } catch (e) {}
    console.log(`[WA] CONECTADO! Numero: ${connectedNumber}`);
  });

  client.on('authenticated', () => {
    console.log('[WA] Autenticado com sucesso');
  });

  client.on('auth_failure', (msg) => {
    console.error('[WA] Falha autenticacao:', msg);
    connectionStatus = 'auth_failure';
    initInProgress = false;
  });

  client.on('disconnected', (reason) => {
    console.log(`[WA] Desconectado: ${reason}`);
    connectionStatus = 'disconnected';
    connectedNumber = null;
    currentQR = null;
    initInProgress = false;
  });

  // Forward incoming message to backend
  client.on('message', async (msg) => {
    if (msg.from.endsWith('@g.us') || msg.from === 'status@broadcast') return;
    if (!msg.body?.trim()) return;

    let phone = msg.from.replace('@c.us', '');
    const msgId = msg.id?._serialized || msg.id?.id || String(Date.now());
    const text = msg.body.trim();
    const pushName = msg._data?.notifyName || '';

    if (processedMessages.has(msgId)) return;
    processedMessages.add(msgId);
    setTimeout(() => processedMessages.delete(msgId), 300000);

    // Handle WhatsApp LID
    if (msg.from.includes('@lid')) {
      phone = phone.replace('@lid', '');
      console.log(`[WA] LID detectado: ${msg.from}`);
      try {
        const contact = await msg.getContact();
        if (contact && contact.number) {
          phone = contact.number.replace(/\D/g, '');
          console.log(`[WA] LID resolvido via getContact(): ${phone}`);
        } else if (contact && contact.id && contact.id.user) {
          const userId = contact.id.user;
          if (/^\d{10,15}$/.test(userId) && !msg.from.includes(userId)) {
            phone = userId;
            console.log(`[WA] LID resolvido via contact.id.user: ${phone}`);
          }
        }
      } catch (e) {
        console.log(`[WA] Erro resolver LID via contact: ${e.message}`);
      }

      if (phone === msg.from.replace('@lid', '')) {
        const lidNum = msg.from.replace('@lid', '');
        if (lidToPhone.has(lidNum)) {
          phone = lidToPhone.get(lidNum);
          console.log(`[WA] LID resolvido via mapeamento local: ${phone}`);
        }
      }

      if (phone === msg.from.replace('@lid', '')) {
        try {
          const chat = await msg.getChat();
          if (chat && chat.id && chat.id.user) {
            const chatUser = chat.id.user;
            if (/^\d{10,15}$/.test(chatUser)) {
              phone = chatUser;
              console.log(`[WA] LID resolvido via chat.id.user: ${phone}`);
            }
          }
        } catch (e) {
          console.log(`[WA] Erro resolver LID via chat: ${e.message}`);
        }
      }

      console.log(`[WA] Telefone final para LID: ${phone} (original: ${msg.from})`);
    }

    console.log(`[WA] RECEBIDA de +${phone} (${pushName}): "${text.substring(0, 100)}"`);

    try {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 50000);
      const resp = await fetch(BACKEND_WEBHOOK, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ from: phone, body: text, pushName, messageId: msgId }),
        signal: controller.signal
      });
      clearTimeout(timeout);
      const result = await resp.json();
      console.log(`[WA] WEBHOOK: ${resp.status} -> ${JSON.stringify(result)}`);
    } catch (err) {
      console.error(`[WA] WEBHOOK erro: ${err.message}`);
    }
  });

  // Log outgoing messages (for debugging only)
  client.on('message_create', async (msg) => {
    if (msg.fromMe) {
      const to = msg.to?.replace('@c.us', '').replace(/@.*/, '') || '?';
      console.log(`[WA] ENVIADA para +${to}: "${(msg.body || '').substring(0, 60)}..."`);
    }
  });
}

async function initializeWhatsApp() {
  if (initInProgress) {
    console.log('[WA] Inicializacao ja em andamento, ignorando...');
    return;
  }
  initInProgress = true;
  connectionStatus = 'initializing';
  currentQR = null;
  connectedNumber = null;

  // Destroy old client if exists
  if (waClient) {
    try {
      await waClient.destroy();
      console.log('[WA] Cliente anterior destruido');
    } catch (e) {
      console.log(`[WA] Erro ao destruir cliente anterior: ${e.message}`);
    }
    waClient = null;
  }

  // Small delay to let Chromium fully close
  await new Promise(r => setTimeout(r, 1000));

  try {
    console.log('[WA] Criando novo cliente...');
    waClient = createClient();
    setupClientEvents(waClient);
    console.log('[WA] Inicializando cliente (aguardando Chromium + WhatsApp Web)...');
    await waClient.initialize();
    console.log('[WA] Inicializacao concluida');
  } catch (e) {
    console.error(`[WA] ERRO na inicializacao: ${e.message}`);
    connectionStatus = 'error';
    initInProgress = false;
    waClient = null;
  }
}

// ===== API ENDPOINTS =====

app.get('/status', (req, res) => {
  res.json({
    status: connectionStatus,
    connected: connectionStatus === 'connected',
    number: connectedNumber,
    hasQR: !!currentQR,
    initializing: initInProgress,
  });
});

app.get('/qr', (req, res) => {
  if (connectionStatus === 'connected') {
    return res.json({ status: 'connected', number: connectedNumber, qr: null });
  }
  res.json({ status: connectionStatus, qr: currentQR || null, initializing: initInProgress });
});

app.post('/send', async (req, res) => {
  const { phone, message } = req.body;
  if (!phone || !message) return res.status(400).json({ error: 'phone e message obrigatorios' });
  if (connectionStatus !== 'connected' || !waClient) {
    return res.status(503).json({ error: 'WhatsApp nao conectado' });
  }

  try {
    let cleanPhone = phone.replace(/\D/g, '');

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
        sentMsg = await waClient.sendMessage(tryPhone + '@c.us', message);
        cleanPhone = tryPhone;
        break;
      } catch (e) {
        lastError = e;
        console.log(`[WA] Falha ${tryPhone}: ${e.message}`);
      }
    }

    if (!sentMsg) throw lastError || new Error('Falha ao enviar');

    const sentId = sentMsg.id?._serialized || '';
    sentBySystem.add(sentId);
    setTimeout(() => sentBySystem.delete(sentId), 120000);

    const recipientId = sentMsg.to || '';
    if (recipientId.includes('@lid')) {
      const lid = recipientId.replace('@lid', '');
      lidToPhone.set(lid, cleanPhone);
      console.log(`[WA] Mapeamento LID salvo: ${lid} -> ${cleanPhone}`);
    }

    console.log(`[WA] API ENVIOU para +${cleanPhone}`);
    res.json({ success: true, messageId: sentId, status: 'sent', to: cleanPhone });
  } catch (err) {
    console.error(`[WA] ERRO envio: ${err.message}`);
    res.status(500).json({ error: `Erro: ${err.message}` });
  }
});

app.post('/disconnect', async (req, res) => {
  try {
    if (waClient) await waClient.logout();
  } catch (e) {}
  connectionStatus = 'disconnected';
  connectedNumber = null;
  currentQR = null;
  res.json({ status: 'disconnected' });
});

app.post('/reconnect', async (req, res) => {
  if (connectionStatus === 'connected') {
    return res.json({ status: 'already_connected', number: connectedNumber });
  }
  if (initInProgress) {
    return res.json({ status: 'already_initializing' });
  }

  console.log('[WA] Reconexao solicitada - limpando sessao...');
  try { fs.rmSync(SESSION_DIR, { recursive: true, force: true }); } catch (e) {}

  // Respond immediately, initialize in background
  res.json({ status: 'reconnecting' });

  // Initialize in background
  initializeWhatsApp();
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[WA Service] Porta ${PORT} - iniciando WhatsApp...`);
  initializeWhatsApp();
});
