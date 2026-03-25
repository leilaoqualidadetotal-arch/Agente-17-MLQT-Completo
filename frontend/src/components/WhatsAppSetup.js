import React, { useState, useEffect, useCallback } from 'react';
import { Wifi, WifiOff, QrCode, RefreshCw, Loader2, CheckCircle2, Phone } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

export function WhatsAppSetup({ onClose }) {
  const [status, setStatus] = useState(null);
  const [qrData, setQrData] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchStatus = useCallback(async () => {
    try {
      const resp = await fetch(`${BACKEND_URL}/api/whatsapp/status`);
      const data = await resp.json();
      setStatus(data);
      if (data.status === 'waiting_qr' || (!data.connected && data.status !== 'connected')) {
        const qrResp = await fetch(`${BACKEND_URL}/api/whatsapp/qr`);
        const qrResult = await qrResp.json();
        setQrData(qrResult.qr);
      } else {
        setQrData(null);
      }
    } catch {
      setStatus({ status: 'service_offline', connected: false });
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 8000);
    return () => clearInterval(interval);
  }, [fetchStatus]);

  const handleReconnect = async () => {
    setLoading(true);
    try {
      await fetch(`${BACKEND_URL}/api/whatsapp/reconnect`, { method: 'POST' });
      setTimeout(fetchStatus, 2000);
    } catch { /* silent */ }
  };

  const isConnected = status?.connected || status?.status === 'connected';

  return (
    <div className="modal-overlay" onClick={onClose} data-testid="whatsapp-setup-modal">
      <div className="modal-card" onClick={e => e.stopPropagation()} style={{ width: 480, maxWidth: '95vw' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 16 }}>
          {isConnected ?
            <CheckCircle2 size={22} style={{ color: '#4caf50' }} /> :
            <QrCode size={22} style={{ color: '#c9a84c' }} />
          }
          <h3 className="modal-title" style={{ margin: 0 }}>
            {isConnected ? 'WhatsApp Conectado' : 'Conectar WhatsApp'}
          </h3>
        </div>

        {loading && (
          <div style={{ textAlign: 'center', padding: 30 }}>
            <Loader2 size={28} className="spin" style={{ color: '#c9a84c' }} />
            <p style={{ color: '#888', fontSize: 13, marginTop: 10 }}>Verificando conexao...</p>
          </div>
        )}

        {!loading && isConnected && (
          <div data-testid="wa-connected-info">
            <div style={{ background: 'rgba(76, 175, 80, 0.08)', border: '1px solid rgba(76, 175, 80, 0.25)', borderRadius: 8, padding: 16, marginBottom: 16 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 8 }}>
                <Wifi size={16} style={{ color: '#4caf50' }} />
                <span style={{ color: '#4caf50', fontSize: 14, fontWeight: 600 }}>Conectado</span>
              </div>
              {status.number && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 6, color: '#aaa', fontSize: 13 }}>
                  <Phone size={13} />
                  <span>Numero: +{status.number}</span>
                </div>
              )}
            </div>
            <p style={{ color: '#888', fontSize: 12, lineHeight: 1.6 }}>
              O WhatsApp esta pronto para enviar e receber mensagens dos convidados.
              As conversas sao automaticas - o Agente 17 responde e constroi o dossie.
            </p>
          </div>
        )}

        {!loading && !isConnected && qrData && (
          <div data-testid="wa-qr-display">
            <p className="modal-desc" style={{ marginBottom: 12 }}>
              Escaneie o QR Code abaixo com seu WhatsApp:
            </p>
            <ol style={{ color: '#aaa', fontSize: 12, lineHeight: 2, paddingLeft: 18, marginBottom: 14 }}>
              <li>Abra o WhatsApp no celular</li>
              <li>Toque em <strong style={{ color: '#c9a84c' }}>Dispositivos conectados</strong></li>
              <li>Toque em <strong style={{ color: '#c9a84c' }}>Conectar dispositivo</strong></li>
              <li>Aponte a camera para o QR Code abaixo</li>
            </ol>
            <div style={{ display: 'flex', justifyContent: 'center', padding: 12, background: '#fff', borderRadius: 10, marginBottom: 14 }}>
              <img src={qrData} alt="WhatsApp QR Code" style={{ width: 220, height: 220 }} data-testid="wa-qr-image" />
            </div>
            <p style={{ color: '#666', fontSize: 11, textAlign: 'center' }}>
              O QR Code atualiza automaticamente. Se expirar, clique em Reconectar.
            </p>
          </div>
        )}

        {!loading && !isConnected && !qrData && (
          <div style={{ textAlign: 'center', padding: 20 }}>
            <WifiOff size={32} style={{ color: '#f44336', marginBottom: 10 }} />
            <p style={{ color: '#aaa', fontSize: 13, marginBottom: 14 }}>WhatsApp desconectado</p>
            <button className="auth-submit" onClick={handleReconnect} data-testid="wa-reconnect-btn">
              <RefreshCw size={14} /> Reconectar
            </button>
          </div>
        )}

        <div className="modal-actions" style={{ marginTop: 16 }}>
          {!isConnected && !qrData && !loading && (
            <button className="auth-submit" onClick={handleReconnect} style={{ marginRight: 'auto' }}>
              <RefreshCw size={14} /> Gerar QR Code
            </button>
          )}
          <button className="modal-cancel" onClick={onClose}>Fechar</button>
        </div>
      </div>
    </div>
  );
}
