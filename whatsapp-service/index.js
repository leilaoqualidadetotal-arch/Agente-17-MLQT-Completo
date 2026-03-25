const { default: makeWASocket, DisconnectReason, useMultiFileAuthState, fetchLatestBaileysVersion } = require('@whiskeysockets/baileys');
const express = require('express');
const QRCode = require('qrcode');
const pino = require('pino');

const app = express();
app.use(express.json());

const PORT = 8085;
const BACKEND_WEBHOOK = process.env.BACKEND_WEBHOOK || 'http://localhost:8001/api/webhook/whatsapp-incoming';
const AUTH_DIR = '/app/whatsapp-service/auth_store';

const logger = pino({ level: 'warn' });

let sock = null;
let currentQR = null;
let connectionStatus = 'disconnected';
let connectedNumber = null;

async function connectWhatsApp() {
  const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);
  const { version } = await fetchLatestBaileysVersion();

  sock = makeWASocket({
    version,
    auth: state,
    logger,
    printQRInTerminal: true,
    browser: ['Agente17', 'Chrome', '22.0'],
    connectTimeoutMs: 60000,
    qrTimeout: 60000,
  });

  sock.ev.on('connection.update', async (update) => {
    const { connection, lastDisconnect, qr } = update;

    if (qr) {
      currentQR = await QRCode.toDataURL(qr);
      connectionStatus = 'waiting_qr';
      console.log('[WhatsApp] QR Code gerado - escaneie pelo app');
    }

    if (connection === 'open') {
      currentQR = null;
      connectionStatus = 'connected';
      const me = sock.user;
      connectedNumber = me?.id?.split(':')[0] || me?.id?.split('@')[0] || null;
      console.log(`[WhatsApp] Conectado! Numero: ${connectedNumber}`);
    }

    if (connection === 'close') {
      connectionStatus = 'disconnected';
      connectedNumber = null;
      const statusCode = lastDisconnect?.error?.output?.statusCode;
      const shouldReconnect = statusCode !== DisconnectReason.loggedOut;
      console.log(`[WhatsApp] Desconectado. StatusCode: ${statusCode}. Reconectar: ${shouldReconnect}`);
      if (shouldReconnect) {
        setTimeout(connectWhatsApp, 3000);
      } else {
        currentQR = null;
        console.log('[WhatsApp] Deslogado. Necessario novo QR scan.');
      }
    }
  });

  sock.ev.on('creds.update', saveCreds);

  sock.ev.on('messages.upsert', async (event) => {
    if (event.type !== 'notify') return;

    for (const msg of event.messages) {
      if (msg.key.fromMe) continue;

      const from = msg.key.remoteJid;
      if (!from || from.endsWith('@g.us')) continue;

      const phone = from.split('@')[0];
      const text = msg.message?.conversation
        || msg.message?.extendedTextMessage?.text
        || msg.message?.imageMessage?.caption
        || '';

      if (!text) continue;

      const pushName = msg.pushName || '';
      console.log(`[WhatsApp] Mensagem de ${phone} (${pushName}): ${text.substring(0, 80)}`);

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
        console.log(`[WhatsApp] Webhook response: ${resp.status}`);
      } catch (err) {
        console.error(`[WhatsApp] Webhook error: ${err.message}`);
      }
    }
  });
}

// ===== API ENDPOINTS =====

app.get('/status', (req, res) => {
  res.json({
    status: connectionStatus,
    connected: connectionStatus === 'connected',
    number: connectedNumber,
    hasQR: !!currentQR
  });
});

app.get('/qr', (req, res) => {
  if (connectionStatus === 'connected') {
    return res.json({ status: 'connected', number: connectedNumber, qr: null });
  }
  if (!currentQR) {
    return res.json({ status: connectionStatus, qr: null, message: 'QR nao disponivel. Aguarde ou reinicie.' });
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
    const jid = phone.replace(/\D/g, '') + '@s.whatsapp.net';
    const result = await sock.sendMessage(jid, { text: message });
    console.log(`[WhatsApp] Enviado para ${phone}: ${message.substring(0, 60)}...`);
    res.json({
      success: true,
      messageId: result.key.id,
      status: 'sent',
      to: phone
    });
  } catch (err) {
    console.error(`[WhatsApp] Erro ao enviar para ${phone}: ${err.message}`);
    res.status(500).json({ error: err.message });
  }
});

app.post('/disconnect', async (req, res) => {
  if (sock) {
    await sock.logout();
    connectionStatus = 'disconnected';
    connectedNumber = null;
    currentQR = null;
  }
  res.json({ status: 'disconnected' });
});

app.post('/reconnect', async (req, res) => {
  if (connectionStatus === 'connected') {
    return res.json({ status: 'already_connected', number: connectedNumber });
  }
  connectWhatsApp();
  res.json({ status: 'reconnecting' });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[WhatsApp Service] Rodando na porta ${PORT}`);
  connectWhatsApp();
});
