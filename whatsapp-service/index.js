const { default: makeWASocket, DisconnectReason, useMultiFileAuthState, fetchLatestWaWebVersion } = require('@whiskeysockets/baileys');
const express = require('express');
const QRCode = require('qrcode');
const pino = require('pino');
const fs = require('fs');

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
let reconnectTimer = null;
let startLock = false;

async function startSock() {
  // Prevent concurrent starts
  if (startLock) {
    console.log('[WA] startSock bloqueado (ja iniciando)');
    return;
  }
  startLock = true;

  // Clear any pending reconnect
  if (reconnectTimer) {
    clearTimeout(reconnectTimer);
    reconnectTimer = null;
  }

  try {
    const { state, saveCreds } = await useMultiFileAuthState(AUTH_DIR);

    let version;
    try {
      const result = await fetchLatestWaWebVersion({});
      version = result.version;
      console.log(`[WA] WA Web version: ${version}`);
    } catch (e) {
      version = [2, 3000, 1015901307];
      console.log(`[WA] Usando version fallback: ${version}`);
    }

    sock = makeWASocket({
      version,
      auth: state,
      logger,
      browser: ['Agente17', 'Desktop', '4.0.0'],
      connectTimeoutMs: 60000,
      defaultQueryTimeoutMs: 60000,
      retryRequestDelayMs: 3000,
      keepAliveIntervalMs: 30000,
      emitOwnEvents: false,
      syncFullHistory: false,
      markOnlineOnConnect: false,
      generateHighQualityLinkPreview: false,
    });

    sock.ev.on('connection.update', async (update) => {
      const { connection, lastDisconnect, qr } = update;

      if (qr) {
        currentQR = await QRCode.toDataURL(qr);
        connectionStatus = 'waiting_qr';
        console.log('[WA] QR Code pronto - escaneie com WhatsApp');
      }

      if (connection === 'open') {
        currentQR = null;
        connectionStatus = 'connected';
        const me = sock.user;
        connectedNumber = me?.id?.split(':')[0] || me?.id?.split('@')[0] || null;
        console.log(`[WA] ✅ CONECTADO! Numero: ${connectedNumber}`);
      }

      if (connection === 'close') {
        const statusCode = lastDisconnect?.error?.output?.statusCode;
        const isLoggedOut = statusCode === DisconnectReason.loggedOut;
        console.log(`[WA] ❌ Desconectado. Code: ${statusCode}, LoggedOut: ${isLoggedOut}`);

        // Release socket
        sock = null;
        startLock = false;

        if (isLoggedOut) {
          connectionStatus = 'logged_out';
          connectedNumber = null;
          currentQR = null;
          try { fs.rmSync(AUTH_DIR, { recursive: true, force: true }); } catch(e) {}
          console.log('[WA] Auth limpo. Reconectando em 5s para novo QR...');
          reconnectTimer = setTimeout(startSock, 5000);
        } else if (statusCode === 440 || statusCode === 515) {
          // CRITICAL: Error 440 = conflict/replaced, 515 = stream error
          // Must wait a LONG time before retrying to avoid loop
          connectionStatus = 'reconnecting';
          connectedNumber = null;
          console.log('[WA] Erro 440/515 - aguardando 30s antes de reconectar...');
          reconnectTimer = setTimeout(startSock, 30000);
        } else {
          connectionStatus = 'reconnecting';
          connectedNumber = null;
          console.log('[WA] Reconectando em 10s...');
          reconnectTimer = setTimeout(startSock, 10000);
        }
      }
    });

    sock.ev.on('creds.update', saveCreds);

    // MESSAGE HANDLER - This is the critical part for receiving replies
    sock.ev.on('messages.upsert', async (event) => {
      if (event.type !== 'notify') return;

      for (const msg of event.messages) {
        // Skip own messages
        if (msg.key.fromMe) continue;
        // Skip if no message content
        if (!msg.message) continue;

        const from = msg.key.remoteJid;
        // Skip groups and status broadcasts
        if (!from || from.endsWith('@g.us') || from === 'status@broadcast') continue;

        const phone = from.split('@')[0];

        // Extract text from any message type
        const text = msg.message?.conversation
          || msg.message?.extendedTextMessage?.text
          || msg.message?.imageMessage?.caption
          || msg.message?.videoMessage?.caption
          || msg.message?.buttonsResponseMessage?.selectedDisplayText
          || msg.message?.listResponseMessage?.singleSelectReply?.selectedRowId
          || msg.message?.templateButtonReplyMessage?.selectedDisplayText
          || '';

        if (!text.trim()) continue;

        const pushName = msg.pushName || '';
        console.log(`[WA] 📩 RECEBIDA de +${phone} (${pushName}): "${text}"`);

        // Mark as read
        try {
          await sock.readMessages([msg.key]);
        } catch(e) {
          console.log('[WA] Erro ao marcar como lida (nao critico)');
        }

        // Forward to backend webhook
        try {
          const controller = new AbortController();
          const timeout = setTimeout(() => controller.abort(), 30000);

          const resp = await fetch(BACKEND_WEBHOOK, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              from: phone,
              body: text.trim(),
              pushName,
              messageId: msg.key.id,
              timestamp: msg.messageTimestamp
            }),
            signal: controller.signal
          });

          clearTimeout(timeout);
          const result = await resp.json();
          console.log(`[WA] 📤 Webhook resposta: ${resp.status} -> ${JSON.stringify(result)}`);
        } catch (err) {
          console.error(`[WA] ⚠️ Webhook ERRO: ${err.message}`);
        }
      }
    });

  } catch (err) {
    console.error(`[WA] Erro fatal ao iniciar: ${err.message}`);
    sock = null;
    reconnectTimer = setTimeout(startSock, 15000);
  } finally {
    startLock = false;
  }
}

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
    return res.json({ status: connectionStatus, qr: null, message: 'Aguardando QR...' });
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
    console.log(`[WA] ✉️ ENVIADO para +${cleanPhone}: "${message.substring(0, 80)}..."`);
    res.json({ success: true, messageId: result.key.id, status: 'sent', to: cleanPhone });
  } catch (err) {
    console.error(`[WA] ⚠️ Erro envio para ${phone}: ${err.message}`);
    res.status(500).json({ error: err.message });
  }
});

app.post('/disconnect', async (req, res) => {
  try { if (sock) await sock.logout(); } catch(e) {}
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
  try { fs.rmSync(AUTH_DIR, { recursive: true, force: true }); } catch(e) {}
  if (reconnectTimer) { clearTimeout(reconnectTimer); reconnectTimer = null; }
  startLock = false;
  sock = null;
  connectionStatus = 'disconnected';
  currentQR = null;
  connectedNumber = null;
  setTimeout(startSock, 1000);
  res.json({ status: 'reconnecting' });
});

app.listen(PORT, '0.0.0.0', () => {
  console.log(`[WA Service] Porta ${PORT}`);
  startSock();
});
