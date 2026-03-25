import React from 'react';
import { MessageSquare, Users, Megaphone, RefreshCw, Clock, Trash2, ChevronLeft, ChevronRight, Phone, UserPlus, Wifi, WifiOff, Settings } from 'lucide-react';

export function Sidebar({ activeTab, setActiveTab, conversations, profiles, guests, onSelectConversation, onDeleteConversation, onNewChat, isOpen, setIsOpen, activeConvId, onSelectBuyer, onSelectGuest, onAddGuest, whatsappStatus, onOpenWhatsAppSetup }) {
  const formatDate = (iso) => {
    const d = new Date(iso);
    const now = new Date();
    const diff = now - d;
    if (diff < 3600000) return `${Math.max(1, Math.floor(diff / 60000))}min`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h`;
    return d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' });
  };

  const formatCurrency = (v) => {
    if (v >= 1000000) return `R$ ${(v / 1000000).toFixed(1)}M`;
    if (v >= 1000) return `R$ ${(v / 1000).toFixed(0)}K`;
    return `R$ ${v}`;
  };

  return (
    <>
      <button className="sidebar-toggle" onClick={() => setIsOpen(!isOpen)} data-testid="sidebar-toggle">
        {isOpen ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
      </button>
      <aside className={`sidebar ${isOpen ? 'open' : ''}`} data-testid="sidebar">
        <div className="sidebar-tabs">
          <button className={`sidebar-tab ${activeTab === 'conversations' ? 'active' : ''}`}
            onClick={() => setActiveTab('conversations')} data-testid="tab-conversations">
            <MessageSquare size={14} /><span>Conversas</span>
          </button>
          <button className={`sidebar-tab ${activeTab === 'buyers' ? 'active' : ''}`}
            onClick={() => setActiveTab('buyers')} data-testid="tab-buyers">
            <Users size={14} /><span>Compradores</span>
          </button>
          <button className={`sidebar-tab ${activeTab === 'marketing' ? 'active' : ''}`}
            onClick={() => setActiveTab('marketing')} data-testid="tab-marketing">
            <Megaphone size={14} /><span>Marketing</span>
          </button>
        </div>

        {activeTab === 'conversations' && (
          <div className="sidebar-content">
            <button className="sidebar-new-btn" onClick={onNewChat} data-testid="sidebar-new-chat">
              <RefreshCw size={13} /> Nova Conversa
            </button>
            <div className="sidebar-list" data-testid="conversations-list">
              {conversations.length === 0 && <div className="sidebar-empty">Nenhuma conversa salva</div>}
              {conversations.map(c => (
                <div key={c.id} className={`sidebar-item ${activeConvId === c.id ? 'active' : ''}`}
                  onClick={() => onSelectConversation(c.id)} data-testid={`conversation-${c.id}`}>
                  <div className="sidebar-item-content">
                    <span className="sidebar-item-title">{c.title}</span>
                    <span className="sidebar-item-date"><Clock size={10} /> {formatDate(c.updated_at)}</span>
                  </div>
                  <button className="sidebar-item-delete"
                    onClick={(e) => { e.stopPropagation(); onDeleteConversation(c.id); }}
                    data-testid={`delete-conv-${c.id}`}><Trash2 size={12} /></button>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'buyers' && (
          <div className="sidebar-content">
            <div className="sidebar-summary" data-testid="buyers-summary">
              <span>{profiles.length} compradores</span>
            </div>
            <div className="sidebar-list" data-testid="buyers-list">
              {profiles.length === 0 && <div className="sidebar-empty">Nenhum comprador cadastrado.</div>}
              {profiles.map(p => {
                const btype = p.dossier_data?.identity?.buyer_type;
                return (
                <div key={p.id} className="sidebar-item buyer-item" onClick={() => onSelectBuyer(p)}
                  data-testid={`buyer-${p.id}`}>
                  <div className={`buyer-avatar ${btype === 'fazenda' ? 'buyer-avatar-farm' : btype === 'empresa' ? 'buyer-avatar-company' : ''}`}>
                    {p.full_name.split(' ').map(w => w[0]).filter(Boolean).slice(0, 2).join('').toUpperCase()}
                  </div>
                  <div className="sidebar-item-content">
                    <span className="sidebar-item-title">{p.full_name}</span>
                    <div style={{display:'flex',gap:6,alignItems:'center'}}>
                      <span className="sidebar-item-invested">{formatCurrency(p.total_invested || 0)}</span>
                      {p.editions_participated?.length > 0 && <span className="sidebar-editions">{p.editions_participated.map(e => `${e}a`).join(', ')}</span>}
                    </div>
                  </div>
                </div>
                );
              })}
            </div>
          </div>
        )}

        {activeTab === 'marketing' && (
          <div className="sidebar-content">
            <div style={{ display: 'flex', gap: 6, marginBottom: 8 }}>
              <button className="sidebar-new-btn" onClick={onAddGuest} data-testid="add-guest-btn" style={{ flex: 1 }}>
                <UserPlus size={13} /> Novo Convidado
              </button>
              <button className="sidebar-new-btn" onClick={onOpenWhatsAppSetup} data-testid="whatsapp-setup-btn"
                style={{ flex: 'none', padding: '0 10px', background: whatsappStatus?.connected ? 'rgba(76,175,80,0.12)' : 'rgba(244,67,54,0.12)' }}
                title={whatsappStatus?.connected ? `WhatsApp conectado: +${whatsappStatus.number}` : 'WhatsApp desconectado - clique para configurar'}>
                {whatsappStatus?.connected ? <Wifi size={14} style={{ color: '#4caf50' }} /> : <WifiOff size={14} style={{ color: '#f44336' }} />}
              </button>
            </div>
            <div className="sidebar-summary" data-testid="guests-summary">
              <span>{(guests || []).length} convidados</span>
            </div>
            <div className="sidebar-list" data-testid="guests-list">
              {(!guests || guests.length === 0) && <div className="sidebar-empty">Nenhum convidado cadastrado</div>}
              {(guests || []).map(g => {
                const statusColors = { novo: '#888', convidado: '#c9a84c', em_conversa: '#4a90d9', engajado: '#4caf50', qualificado: '#ff9800', erro_envio: '#f44336' };
                return (
                  <div key={g.id} className="sidebar-item buyer-item" onClick={() => onSelectGuest(g)}
                    data-testid={`guest-${g.id}`}>
                    <div className="buyer-avatar" style={{ background: `linear-gradient(135deg, ${statusColors[g.status] || '#888'}, ${statusColors[g.status] || '#888'}cc)` }}>
                      {g.name.split(' ').map(w => w[0]).filter(Boolean).slice(0, 2).join('').toUpperCase()}
                    </div>
                    <div className="sidebar-item-content">
                      <span className="sidebar-item-title">{g.name}</span>
                      <div style={{ display: 'flex', gap: 6, alignItems: 'center' }}>
                        <span className="sidebar-item-date"><Phone size={10} /> {g.phone}</span>
                        <span className="sidebar-editions">{g.message_count || 0} msgs</span>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}
      </aside>
    </>
  );
}
