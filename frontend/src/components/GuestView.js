import React, { useState } from 'react';
import { ArrowLeft, Globe, Send, Loader2, Phone, Target, MessageCircle, UserPlus } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

export function AddGuestModal({ onSubmit, onClose }) {
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    const err = await onSubmit(name.trim(), phone.trim());
    if (err) setError(err);
    setLoading(false);
  };

  return (
    <div className="modal-overlay" onClick={onClose} data-testid="add-guest-modal">
      <div className="modal-card" onClick={e => e.stopPropagation()}>
        <h3 className="modal-title"><UserPlus size={18} /> Novo Convidado</h3>
        <p className="modal-desc">Insira o nome e WhatsApp do convidado. O Agente 17 enviara uma mensagem personalizada de convite.</p>
        <form onSubmit={handleSubmit} className="modal-form">
          <label className="modal-label">Nome completo</label>
          <input value={name} onChange={e => setName(e.target.value)} placeholder="Ex: Joao da Silva"
            className="auth-input" required data-testid="guest-name-input" />
          <label className="modal-label">WhatsApp (com DDD)</label>
          <input value={phone} onChange={e => setPhone(e.target.value)} placeholder="Ex: 38999991234"
            className="auth-input" required data-testid="guest-phone-input" />
          {error && <div className="auth-error" data-testid="guest-error">{error}</div>}
          <div className="modal-actions">
            <button type="button" className="modal-cancel" onClick={onClose}>Cancelar</button>
            <button type="submit" className="auth-submit" disabled={loading || !name.trim() || !phone.trim()} data-testid="guest-submit">
              {loading ? <Loader2 size={14} className="spin" /> : <><Send size={14} /> Convidar via WhatsApp</>}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}


export function GuestView({ guest, onBack, onRefresh }) {
  const [sending, setSending] = useState(false);
  const [manualMsg, setManualMsg] = useState('');

  const dossier = guest?.dossier_data || {};
  const conv = guest?.conversation_history || [];
  const guestMsgs = conv.filter(m => m.from === 'guest').length;

  const handleSend = async (customMsg) => {
    setSending(true);
    try {
      const body = customMsg ? { message: customMsg } : {};
      await fetch(`${BACKEND_URL}/api/marketing/guests/${guest.id}/send`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body)
      });
      setManualMsg('');
      onRefresh();
    } catch (e) { /* silent */ }
    setSending(false);
  };

  const handleEnrich = async () => {
    try {
      await fetch(`${BACKEND_URL}/api/marketing/guests/${guest.id}/enrich`, { method: 'POST' });
      onRefresh();
    } catch (e) { /* silent */ }
  };

  const statusColors = { novo: '#888', convidado: '#c9a84c', em_conversa: '#4a90d9', engajado: '#4caf50', qualificado: '#ff9800', erro_envio: '#f44336' };
  const statusLabels = { novo: 'Novo', convidado: 'Convidado', em_conversa: 'Em Conversa', engajado: 'Engajado', qualificado: 'Qualificado', erro_envio: 'Erro de Envio' };

  return (
    <div className="dossier-view" data-testid="guest-view">
      <div style={{ marginBottom: 20 }}>
        <button className="dossier-back" onClick={onBack} data-testid="guest-back" style={{ marginBottom: 12 }}><ArrowLeft size={16} /> Voltar</button>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 8 }}>
          <h2 className="dossier-name">{guest.name}</h2>
          <span className="status-badge" style={{ background: `${statusColors[guest.status] || '#888'}22`, color: statusColors[guest.status] || '#888' }}>
            {statusLabels[guest.status] || guest.status}
          </span>
        </div>
        <div className="dossier-meta" style={{ marginBottom: 12 }}>
          <span><Phone size={12} /> {guest.phone}</span>
          <span><MessageCircle size={12} /> {conv.length} msgs ({guestMsgs} recebidas)</span>
        </div>
        <div className="dossier-actions">
          <button className="action-btn" onClick={() => handleSend()} disabled={sending} data-testid="guest-send-ai">
            {sending ? <Loader2 size={14} className="spin" /> : <Send size={14} />} Enviar Mensagem IA
          </button>
          <button className="action-btn" onClick={handleEnrich} data-testid="guest-enrich">
            <Globe size={14} /> Pesquisar Web
          </button>
        </div>
      </div>

      <div className="dossier-body" style={{ display: 'flex', gap: '16px', flexWrap: 'wrap' }}>
        <div style={{ flex: '1 1 320px', minWidth: 280 }}>
          <div className="dossier-card" data-testid="guest-dossier">
            <div className="card-header"><Target size={15} /> Dossie do Convidado</div>
            <div className="card-body">
              {dossier.perfil_resumo && <div className="card-row"><span className="card-label">Perfil</span><span>{dossier.perfil_resumo}</span></div>}
              {dossier.atividade_principal && <div className="card-row"><span className="card-label">Atividade</span><span>{dossier.atividade_principal}</span></div>}
              {dossier.regiao && <div className="card-row"><span className="card-label">Regiao</span><span>{dossier.regiao}</span></div>}
              {dossier.rebanho_estimado && <div className="card-row"><span className="card-label">Rebanho</span><span>{dossier.rebanho_estimado}</span></div>}
              {dossier.racas_interesse?.length > 0 && <div className="card-row"><span className="card-label">Racas</span><span>{dossier.racas_interesse.join(', ')}</span></div>}
              {dossier.propriedades?.length > 0 && <div className="card-row"><span className="card-label">Propriedades</span><span>{dossier.propriedades.join(', ')}</span></div>}
              {dossier.interesse_compra && <div className="card-row"><span className="card-label">Interesse</span><span>{dossier.interesse_compra}</span></div>}
              {dossier.capacidade_investimento && <div className="card-row"><span className="card-label">Capacidade</span><span>{dossier.capacidade_investimento}</span></div>}
              {dossier.participacao_leiloes_anteriores && <div className="card-row"><span className="card-label">Leiloes</span><span>{dossier.participacao_leiloes_anteriores}</span></div>}
              {dossier.nivel_interesse && <div className="card-row"><span className="card-label">Nivel</span>
                <span className={`interest-badge interest-${dossier.nivel_interesse}`}>{dossier.nivel_interesse}</span>
              </div>}
              {dossier.informacoes_adicionais && <div className="card-row"><span className="card-label">Notas</span><span>{dossier.informacoes_adicionais}</span></div>}
              {!dossier.perfil_resumo && !dossier.atividade_principal && <span className="card-empty">Aguardando respostas do convidado para preencher o dossie</span>}
            </div>
          </div>

          {dossier.web_profile?.results?.length > 0 && (
            <div className="dossier-card" data-testid="guest-web">
              <div className="card-header"><Globe size={15} /> Presenca Digital</div>
              <div className="card-body">
                {dossier.web_profile.results.slice(0, 5).map((r, i) => (
                  <div key={i} className="web-result">
                    <a href={r.url} target="_blank" rel="noopener noreferrer" className="web-link">{r.title}</a>
                    <p className="web-snippet">{r.content}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div style={{ flex: '1 1 360px', minWidth: 300 }}>
          <div className="dossier-card" data-testid="guest-conversation">
            <div className="card-header"><MessageCircle size={15} /> Conversa WhatsApp</div>
            <div className="card-body guest-chat-body">
              {conv.length === 0 && <span className="card-empty">Nenhuma mensagem ainda</span>}
              {conv.map((msg, i) => (
                <div key={i} className={`wa-msg ${msg.from === 'agent' ? 'wa-msg-agent' : 'wa-msg-guest'}`} data-testid={`wa-msg-${i}`}>
                  <div className="wa-msg-text">{msg.text}</div>
                  <div className="wa-msg-time">
                    {msg.timestamp ? new Date(msg.timestamp).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }) : ''}
                    {msg.from === 'agent' && msg.twilio_status && <span className="wa-status"> {msg.twilio_status}</span>}
                  </div>
                </div>
              ))}
            </div>
            <div className="wa-send-bar">
              <input value={manualMsg} onChange={e => setManualMsg(e.target.value)}
                placeholder="Digitar mensagem manual..." className="wa-send-input"
                onKeyDown={e => { if (e.key === 'Enter' && manualMsg.trim()) handleSend(manualMsg); }}
                data-testid="guest-manual-input" />
              <button onClick={() => manualMsg.trim() && handleSend(manualMsg)} disabled={!manualMsg.trim() || sending}
                className="wa-send-btn" data-testid="guest-manual-send">
                <Send size={14} />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
