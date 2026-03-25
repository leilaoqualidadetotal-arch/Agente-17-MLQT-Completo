const { default: makeWASocket, DisconnectReason, useMultiFileAuthState, fetchLatestBaileysVersion } = require('@whiskeysockets/baileys');
const express = require('express');
const QRCode = require('qrcode');
const pino = require('pino');

const app = express();
app.use(express.json());

const PORT = 8085;
const BACKEND_WEBHOOK = process.env.BACKEND_WEBHOOK || 'http://localhost:8001/api/webhook/whatsapp-incoming';
const AUTH_DIR = '/app/whatsapp-service/auth_store';

const logger = pino({ level: 'error' });

let sock = null;
let currentQR = null;
let connectionStatus = 'disconnected';
let connectedNumber = null;
let reconnectAttempts = 0;
let isConnecting = false;

async function connectWhatsApp() {
  if (isConnecting) {
    console.log('[WA] Ja conectando, ignorando...');
    return;
  }
  isConnecting = true;

  try {
    const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
    const { version } = await fetchLatestBaileysVersion();

    sock = makeWASocket({
      version,
      auth: state,
      logger,
      browser: ['Agente17', 'Desktop', '4.0.0'],
      connectTimeoutMs: 60000,
      defaultQueryTimeoutMs: 30000,
      retryRequestDelayMs: 2000,
      keepAliveIntervalMs: 25000,
      emitOwnEvents: false,
      syncFullHistory: false,
    });

    sock.ev.on('connection.update', async (update) => {
      const { connection, lastDisconnect, qr } = update;

      if (qr) {
        currentQR = await QRCode.toDataURL(qr);
        connectionStatus = 'waiting_qr';
        reconnectAttempts = 0;
        console.log('[WA] QR Code pronto para escanear');
      }

      if (connection === 'open') {
        currentQR = null;
        connectionStatus = 'connected';
        reconnectAttempts = 0;
        isConnecting = false;
        const me = sock.user;
        connectedNumber = me?.id?.split(':')[0] || me?.id?.split('@')[0] || null;
        console.log(`[WA] CONECTADO! Numero: ${connectedNumber}`);
      }

      if (connection === 'close') {
        isConnecting = false;
        const statusCode = lastDisconnect?.error?.output?.statusCode;
        const isLoggedOut = statusCode === DisconnectReason.loggedOut;

        console.log(`[WA] Desconectado. Code: ${statusCode}, LoggedOut: ${isLoggedOut}`);

        if (isLoggedOut) {
          connectionStatus = 'logged_out';
          connectedNumber = null;
          currentQR = null;
          sock = null;
          console.log('[WA] Deslogado. Limpar auth e reconectar para novo QR.');
          const fs = require('fs');
          try { fs.rmSync(AUTH_DIR, { recursive: true, force: true }); } catch(e) {}
          setTimeout(connectWhatsApp, 3000);
        } else {
          connectionStatus = 'reconnecting';
          connectedNumber = null;
          reconnectAttempts++;
          const delay = Math.min(reconnectAttempts * 3000, 30000);
          console.log(`[WA] Reconectando em ${delay/1000}s (tentativa ${reconnectAttempts})`);
          sock = null;
          setTimeout(connectWhatsApp, delay);
        }
      }
    });

    sock.ev.on('creds.update', saveCreds);

    sock.ev.on('messages.upsert', async (event) => {
      if (event.type !== 'notify') return;

      for (const msg of event.messages) {
        if (msg.key.fromMe) continue;
        if (!msg.message) continue;

        const from = msg.key.remoteJid;
        if (!from || from.endsWith('@g.us') || from === 'status@broadcast') continue;

        const phone = from.split('@')[0];
        const text = msg.message?.conversation
          || msg.message?.extendedTextMessage?.text
          || msg.message?.imageMessage?.caption
          || msg.message?.videoMessage?.caption
          || msg.message?.buttonsResponseMessage?.selectedDisplayText
          || msg.message?.listResponseMessage?.singleSelectReply?.selectedRowId
          || '';

        if (!text) continue;

        const pushName = msg.pushName || '';
        console.log(`[WA] MSG RECEBIDA de ${phone} (${pushName}): ${text.substring(0, 100)}`);

        // Mark as read
        try {
          await sock.readMessages([msg.key]);
        } catch(e) {}

        // Forward to backend webhook
        try {
          const resp = await fetch(BACKEND_WEBHOOK, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              from: phone,
              body: text,
              pushName,
              messageId: msg.key.id,
              timestamp: msg.messageTimestamp
            })
          });
          const result = await resp.json();
          console.log(`[WA] Webhook -> ${resp.status}: ${JSON.stringify(result)}`);
        } catch (err) {
          console.error(`[WA] Webhook ERRO: ${err.message}`);
        }
      }
    });

  } catch (err) {
    console.error(`[WA] Erro ao conectar: ${err.message}`);
    isConnecting = false;
    reconnectAttempts++;
    const delay = Math.min(reconnectAttempts * 5000, 30000);
    setTimeout(connectWhatsApp, delay);
  }
}

// ===== API ENDPOINTS =====

app.get('/status', (req, res) => {
  res.json({
    status: connectionStatus,
    connected: connectionStatus === 'connected',
    number: connectedNumber,
    hasQR: !!currentQR,
    reconnectAttempts
  });
});

app.get('/qr', (req, res) => {
  if (connectionStatus === 'connected') {
    return res.json({ status: 'connected', number: connectedNumber, qr: null });
  }
  if (!currentQR) {
    return res.json({ status: connectionStatus, qr: null, message: 'QR nao disponivel. Clique em Reconectar.' });
  }
  res.json({ status: 'waiting_qr', qr: currentQR });
});

app.post('/send', async (req, res) => {
  const { phone, message } = req.body;
  if (!phone || !message) {
    return res.status(400).json({ error: 'phone e message obrigatorios' });
  }
  if (connectionStatus !== 'connected' || !sock) {
    return res.status(503).json({ error: 'WhatsApp nao conectado', status: connectionStatus });
  }

  try {
    const cleanPhone = phone.replace(/\D/g, '');
    const jid = cleanPhone + '@s.whatsapp.net';
    const result = await sock.sendMessage(jid, { text: message });
    console.log(`[WA] ENVIADO para ${cleanPhone}: ${message.substring(0, 80)}...`);
    res.json({
      success: true,
      messageId: result.key.id,
      status: 'sent',
      to: cleanPhone
    });
  } catch (err) {
    console.error(`[WA] ERRO envio para ${phone}: ${err.message}`);
    res.status(500).json({ error: err.message });
  }
});

app.post('/disconnect', async (req, res) => {
  try {
    if (sock) {
      await sock.logout();
    }
  } catch(e) {}
  connectionStatus = 'disconnected';
  connectedNumber = null;
  currentQR = null;
  sock = null;
  res.json({ status: 'disconnected' });
});

app.post('/reconnect', async (req, res) => {
  if (connectionStatus === 'connected') {
    return res.json({ status: 'already_connected', number: connectedNumber });
  }
  // Clean auth for fresh QR
  const fs = require('fs');
  try { fs.rmSync(AUTH_DIR, { recursive: true, force: true }); } catch(e) {}
  reconnectAttempts = 0;
  isConnecting = false;
  sock = null;
  connectionStatus = 'disconnected';
  currentQR = null;
  setTimeout(connectWhatsApp, 1000);
  res.json({ status: 'reconnecting' });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[WA Service] Porta ${PORT} - Iniciando conexao...`);
  connectWhatsApp();
});
