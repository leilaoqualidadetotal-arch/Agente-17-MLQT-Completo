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
    console.log('[WA] CONECTADO! (info indisponivel)');
  }
});

client.on('authenticated', () => {
  console.log('[WA] Autenticado com sucesso');
});

client.on('auth_failure', (msg) => {
  console.error('[WA] Falha na autenticacao:', msg);
  connectionStatus = 'auth_failure';
});

client.on('disconnected', (reason) => {
  console.log(`[WA] Desconectado: ${reason}`);
  connectionStatus = 'disconnected';
  connectedNumber = null;
  currentQR = null;
  // Auto-reinicializar
  console.log('[WA] Reinicializando em 10s...');
  setTimeout(() => {
    client.initialize().catch(e => console.error('[WA] Erro reinit:', e.message));
  }, 10000);
});

// MESSAGE HANDLER - CRITICAL
client.on('message', async (msg) => {
  // Skip groups and status
  if (msg.from.endsWith('@g.us') || msg.from === 'status@broadcast') return;
  if (!msg.body || !msg.body.trim()) return;

  const phone = msg.from.replace('@c.us', '');
  const pushName = msg._data?.notifyName || msg.author || '';
  const text = msg.body.trim();

  console.log(`[WA] RECEBIDA de +${phone} (${pushName}): "${text}"`);

  // Forward to backend webhook
  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 45000);

    const resp = await fetch(BACKEND_WEBHOOK, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        from: phone,
        body: text,
        pushName,
        messageId: msg.id?._serialized || msg.id?.id || '',
        timestamp: msg.timestamp
      }),
      signal: controller.signal
    });

    clearTimeout(timeout);
    const result = await resp.json();
    console.log(`[WA] Webhook -> ${resp.status}: ${JSON.stringify(result)}`);
  } catch (err) {
    console.error(`[WA] Webhook ERRO: ${err.message}`);
  }
});

client.on('message_create', (msg) => {
  if (msg.fromMe) {
    const to = msg.to?.replace('@c.us', '') || 'unknown';
    console.log(`[WA] msg.create (propria) para +${to}`);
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
  if (!currentQR) {
    return res.json({ status: connectionStatus, qr: null, message: 'Inicializando...' });
  }
  res.json({ status: 'waiting_qr', qr: currentQR });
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
    console.log(`[WA] ENVIADO para +${cleanPhone}: "${message.substring(0, 80)}..."`);
    res.json({ success: true, messageId: sentMsg.id?._serialized || 'sent', status: 'sent', to: cleanPhone });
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
  try {
    await client.destroy();
  } catch(e) {}
  setTimeout(() => {
    client.initialize().catch(e => console.error('[WA] Erro reinit:', e.message));
  }, 2000);
  res.json({ status: 'reconnecting' });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[WA Service] Porta ${PORT} - whatsapp-web.js + Chromium`);
  client.initialize().catch(e => {
    console.error('[WA] Erro ao inicializar:', e.message);
    connectionStatus = 'error';
  });
});
