import React, { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Search, TrendingUp, FileText, Brain, Send, RefreshCw, Loader2, MessageSquare, Users, ChevronLeft, ChevronRight, Trash2, Clock, ArrowLeft, Globe, MapPin, ShoppingCart, Target, Award, StickyNote, Paperclip, Download, Upload, Phone, UserPlus, MessageCircle, Megaphone } from 'lucide-react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

const TOOL_INFO = {
  searchWeb: { label: 'Pesquisando na web', Icon: Search },
  updateBuyerDossier: { label: 'Atualizando dossie', Icon: FileText },
  getMarketTrends: { label: 'Analisando mercado', Icon: TrendingUp },
  generateBuyerDossier: { label: 'Gerando dossie de comprador', Icon: FileText },
  saveMemory: { label: 'Salvando na memoria', Icon: Brain },
  recallMemory: { label: 'Consultando memoria', Icon: Brain },
};

const SUGGESTIONS = [
  "Como esta o mercado do boi gordo hoje em MG?",
  "O que torna o 17o Mega Leilao especial?",
  "Quem foi o maior comprador do 16o leilao?",
  "Me fale sobre a RC Agropecuaria",
];

/* ===== STREAM CHAT HOOK ===== */
function useStreamChat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [uploadingFile, setUploadingFile] = useState(false);
  const abortRef = useRef(null);
  const saveTimeoutRef = useRef(null);

  const saveConversation = useCallback(async (msgs, convId) => {
    if (msgs.length === 0) return;
    try {
      const payload = { messages: msgs.map(m => ({ role: m.role, content: m.content, tools: m.tools })) };
      if (convId) payload.id = convId;
      const res = await fetch(`${BACKEND_URL}/api/conversations`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (data.id && !convId) setConversationId(data.id);
      return data.id || convId;
    } catch (e) { /* silent */ }
  }, []);

  const debouncedSave = useCallback((msgs, convId) => {
    if (saveTimeoutRef.current) clearTimeout(saveTimeoutRef.current);
    saveTimeoutRef.current = setTimeout(() => saveConversation(msgs, convId), 1500);
  }, [saveConversation]);

  const sendMessage = useCallback(async (text) => {
    const messageText = text || input;
    if (!messageText.trim() || isStreaming) return;

    const userMsg = { role: 'user', content: messageText, id: Date.now() };
    const assistantMsg = { role: 'assistant', content: '', tools: [], id: Date.now() + 1 };
    setMessages(prev => [...prev, userMsg, assistantMsg]);
    setInput('');
    setIsStreaming(true);

    const allMessages = [...messages, userMsg].map(m => ({ role: m.role, content: m.content }));

    try {
      abortRef.current = new AbortController();
      const response = await fetch(`${BACKEND_URL}/api/chat`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: allMessages }), signal: abortRef.current.signal,
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          try {
            const data = JSON.parse(line.slice(6));
            if (data.type === 'text') {
              setMessages(prev => { const u = [...prev]; u[u.length-1] = {...u[u.length-1], content: u[u.length-1].content + data.content}; return u; });
            }
            if (data.type === 'tool_start') {
              setMessages(prev => { const u = [...prev]; const l = u[u.length-1]; u[u.length-1] = {...l, tools: [...(l.tools||[]), {name:data.tool, args:data.args, status:'running'}]}; return u; });
            }
            if (data.type === 'tool_end') {
              setMessages(prev => { const u = [...prev]; const l = u[u.length-1]; u[u.length-1] = {...l, tools: (l.tools||[]).map(t => t.name===data.tool && t.status==='running' ? {...t,status:'done'} : t)}; return u; });
            }
            if (data.type === 'error') {
              setMessages(prev => { const u = [...prev]; u[u.length-1] = {...u[u.length-1], content: u[u.length-1].content || `Erro: ${data.message}`, error: true}; return u; });
            }
          } catch (e) { /* ignore */ }
        }
      }
      setMessages(prev => { debouncedSave(prev, conversationId); return prev; });
    } catch (e) {
      if (e.name !== 'AbortError') {
        setMessages(prev => { const u = [...prev]; if (u.length>0 && u[u.length-1]?.role==='assistant') { u[u.length-1] = {...u[u.length-1], content:'Erro de conexao. Tente novamente.', error:true}; } return u; });
      }
    } finally { setIsStreaming(false); }
  }, [input, isStreaming, messages, conversationId, debouncedSave]);

  const resetChat = useCallback(() => {
    if (abortRef.current) abortRef.current.abort();
    setMessages([]); setInput(''); setIsStreaming(false); setConversationId(null);
  }, []);

  const loadConversation = useCallback(async (convId) => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/conversations/${convId}`);
      const data = await res.json();
      if (data.messages) {
        setMessages(data.messages.map((m, i) => ({ ...m, id: Date.now() + i })));
        setConversationId(convId);
      }
    } catch (e) { /* silent */ }
  }, []);

  const uploadFile = useCallback(async (file) => {
    setUploadingFile(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      const res = await fetch(`${BACKEND_URL}/api/upload`, { method: 'POST', body: formData });
      const data = await res.json();

      if (data.error) {
        setMessages(prev => [...prev, { role: 'assistant', content: `Erro ao processar arquivo: ${data.error}`, error: true, id: Date.now() }]);
        return;
      }

      const fileContext = `[Arquivo enviado: ${data.filename} (${data.chars} caracteres)]\n\nConteudo extraido:\n${data.text}`;
      const truncatedDisplay = data.text.length > 300 ? data.text.slice(0, 300) + '...' : data.text;
      const userMsg = { role: 'user', content: `Analise este arquivo que enviei: **${file.name}**\n\n\`\`\`\n${truncatedDisplay}\n\`\`\``, id: Date.now() };
      setMessages(prev => [...prev, userMsg]);

      // Send full extracted text to chat
      await sendMessage(`Eu acabei de enviar o arquivo "${file.name}". Aqui esta o conteudo completo extraido do arquivo. Analise todas as informacoes, salve dados relevantes na memoria e atualize os dossies dos compradores mencionados:\n\n${fileContext}`);
    } catch (e) {
      setMessages(prev => [...prev, { role: 'assistant', content: 'Erro ao fazer upload do arquivo.', error: true, id: Date.now() }]);
    } finally {
      setUploadingFile(false);
    }
  }, [sendMessage]);

  return { messages, input, setInput, sendMessage, isStreaming, resetChat, conversationId, loadConversation, uploadFile, uploadingFile };
}

/* ===== TOOL STATUS ===== */
function ToolStatus({ tools }) {
  if (!tools || tools.length === 0) return null;
  return (
    <div className="tool-indicators">
      {tools.map((tool, idx) => {
        const info = TOOL_INFO[tool.name] || { label: tool.name, Icon: Search };
        const { Icon } = info;
        return (
          <div key={idx} className={`tool-pill ${tool.status}`} data-testid={`tool-${tool.name}-${tool.status}`}>
            {tool.status === 'running' ? <Loader2 size={13} className="tool-spinner" /> : <Icon size={13} />}
            <span>{info.label}</span>
            {tool.args?.query && <span className="tool-query">"{tool.args.query}"</span>}
            {tool.args?.buyerName && <span className="tool-query">"{tool.args.buyerName}"</span>}
            {tool.args?.region && <span className="tool-query">{tool.args.region}</span>}
            {tool.status === 'done' && <span className="tool-check">done</span>}
          </div>
        );
      })}
    </div>
  );
}

/* ===== MESSAGE BUBBLE ===== */
function MessageBubble({ message }) {
  const isUser = message.role === 'user';
  return (
    <div className={`message-row ${isUser ? 'user' : 'assistant'}`} data-testid={`message-${message.role}`}>
      {!isUser && <div className="avatar">17</div>}
      <div className={`message-bubble ${isUser ? 'user-bubble' : 'assistant-bubble'} ${message.error ? 'error-bubble' : ''}`}>
        {!isUser && <ToolStatus tools={message.tools} />}
        {isUser ? <p>{message.content}</p> : (
          <div className="markdown-content">
            {message.content ? <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown> : (
              message.tools?.length === 0 && <div className="typing-indicator" style={{margin:0,padding:0}}><div className="typing-dot"/><div className="typing-dot"/><div className="typing-dot"/></div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

/* ===== DOSSIER VIEW ===== */
function DossierView({ profile, onBack, onEnrich }) {
  const [enriching, setEnriching] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [activeEdition, setActiveEdition] = useState(null);
  const d = profile.dossier_data || {};
  const identity = d.identity || d.identification || {};
  const oh = d.overall_history || {};
  const editions = d.editions || {};
  const comp = d.comparative_analysis || {};
  const wp = d.web_profile;
  const sa = d.strategic_analysis || {};
  const changelog = d.changelog || [];
  const status = d.dossier_status || 'incompleto';

  const editionKeys = Object.keys(editions).sort((a, b) => parseInt(a) - parseInt(b));

  useEffect(() => {
    if (editionKeys.length > 0 && !activeEdition) setActiveEdition(editionKeys[editionKeys.length - 1]);
  }, [editionKeys, activeEdition]);

  const handleEnrich = async () => { setEnriching(true); await onEnrich(profile.id); setEnriching(false); };
  const handleDownloadPdf = async () => {
    setDownloading(true);
    try {
      const res = await fetch(`${BACKEND_URL}/api/profiles/${profile.id}/pdf`);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a'); a.href = url;
      a.download = `Dossie_${profile.full_name.replace(/ /g, '_')}.pdf`;
      document.body.appendChild(a); a.click(); a.remove();
      window.URL.revokeObjectURL(url);
    } catch (e) {}
    setDownloading(false);
  };

  const fmt = (v) => `R$ ${(v || 0).toLocaleString('pt-BR')}`;
  const statusColors = { incompleto: '#ef5350', parcial: '#ffa726', enriquecido: '#66bb6a', consolidado: '#42a5f5', pronto: '#26c6da' };
  const currentEd = activeEdition ? editions[activeEdition] : null;

  return (
    <div className="dossier-view" data-testid="dossier-view">
      <div className="dossier-header">
        <button className="dossier-back" onClick={onBack} data-testid="dossier-back">
          <ArrowLeft size={16} /> Voltar
        </button>
        <div className="dossier-title-area">
          <div className="dossier-avatar">
            {profile.full_name.split(' ').map(w => w[0]).filter(Boolean).slice(0, 2).join('').toUpperCase()}
          </div>
          <div>
            <h2 className="dossier-name" data-testid="dossier-name">{profile.full_name}</h2>
            <div style={{display:'flex',gap:8,alignItems:'center',flexWrap:'wrap'}}>
              <span className="dossier-role">{identity.segment || identity.role || 'Comprador'}</span>
              <span className="status-badge" style={{background: statusColors[status] || '#666', color: '#fff'}} data-testid="dossier-status">{status.toUpperCase()}</span>
              {oh.recurrence_level && oh.recurrence_level !== 'novo' && (
                <span className="recurrence-badge">{oh.recurrence_level.toUpperCase()}</span>
              )}
            </div>
          </div>
        </div>
        <div style={{display:'flex',gap:8,flexWrap:'wrap'}}>
          <button className="enrich-btn" onClick={handleEnrich} disabled={enriching} data-testid="enrich-btn">
            {enriching ? <Loader2 size={14} className="spin" /> : <Globe size={14} />}
            {enriching ? 'Pesquisando...' : 'Enriquecer Web'}
          </button>
          <button className="enrich-btn pdf-btn" onClick={handleDownloadPdf} disabled={downloading} data-testid="download-pdf-btn">
            {downloading ? <Loader2 size={14} className="spin" /> : <Download size={14} />}
            {downloading ? 'Gerando...' : 'PDF'}
          </button>
        </div>
      </div>

      <div className="dossier-grid">
        {/* IDENTITY */}
        <div className="dossier-card" data-testid="card-identity">
          <div className="card-header"><MapPin size={15} /> Identidade Consolidada</div>
          <div className="card-body">
            {identity.buyer_type && identity.buyer_type !== 'pessoa' && (
              <div className="card-row"><span className="card-label">Tipo</span><span className="buyer-type-badge">{identity.buyer_type === 'fazenda' ? 'Fazenda/Propriedade' : 'Empresa Agropecuaria'}</span></div>
            )}
            {identity.aliases?.length > 0 && <div className="card-row"><span className="card-label">Aliases</span><span>{identity.aliases.join(', ')}</span></div>}
            {identity.city && <div className="card-row"><span className="card-label">Cidade</span><span>{identity.city}{identity.state ? ` - ${identity.state}` : ''}</span></div>}
            {identity.companies?.length > 0 && <div className="card-row"><span className="card-label">Empresas</span><span>{identity.companies.join(', ')}</span></div>}
            {identity.farms?.length > 0 && <div className="card-row"><span className="card-label">Fazendas</span><span>{identity.farms.join(', ')}</span></div>}
            {identity.destination_farms?.length > 0 && <div className="card-row"><span className="card-label">Fazendas Destino</span><span>{identity.destination_farms.join(', ')}</span></div>}
            {identity.economic_group && <div className="card-row"><span className="card-label">Grupo</span><span>{identity.economic_group}</span></div>}
            {identity.owner_name && <div className="card-row"><span className="card-label">Proprietario</span><span>{identity.owner_name}</span></div>}
            {!identity.city && !identity.companies?.length && !identity.farms?.length && !identity.destination_farms?.length && <span className="card-empty">Dados pendentes de enriquecimento</span>}
          </div>
        </div>

        {/* OVERALL HISTORY */}
        <div className="dossier-card" data-testid="card-history">
          <div className="card-header"><TrendingUp size={15} /> Historico Geral</div>
          <div className="card-body">
            <div className="stats-row">
              <div className="stat-box"><span className="stat-value">{fmt(oh.total_invested_all_time)}</span><span className="stat-label">Total Historico</span></div>
              <div className="stat-box"><span className="stat-value">{oh.total_lots_all_time || 0}</span><span className="stat-label">Lotes Total</span></div>
              <div className="stat-box"><span className="stat-value">{oh.total_animals_all_time || 0}</span><span className="stat-label">Animais Total</span></div>
              <div className="stat-box"><span className="stat-value">{(oh.editions_participated || []).length}</span><span className="stat-label">Edicoes</span></div>
            </div>
            {oh.editions_participated?.length > 0 && (
              <div className="card-row" style={{marginTop:10}}><span className="card-label">Participou</span>
                <div className="breed-tags">{oh.editions_participated.map(e => <span key={e} className="breed-tag">{e}a Ed.</span>)}</div>
              </div>
            )}
          </div>
        </div>

        {/* EDITION TABS */}
        {editionKeys.length > 0 && (
          <div className="dossier-card wide" data-testid="card-editions">
            <div className="card-header"><ShoppingCart size={15} /> Compras por Edicao</div>
            <div className="edition-tabs">
              {editionKeys.map(ek => (
                <button key={ek} className={`edition-tab ${activeEdition === ek ? 'active' : ''}`}
                  onClick={() => setActiveEdition(ek)} data-testid={`edition-tab-${ek}`}>
                  {ek}a Edicao
                </button>
              ))}
            </div>
            {currentEd && (
              <div className="card-body">
                <div className="stats-row" style={{marginBottom:10}}>
                  <div className="stat-box"><span className="stat-value">{fmt(currentEd.total_invested)}</span><span className="stat-label">Investido</span></div>
                  <div className="stat-box"><span className="stat-value">{currentEd.total_lots || 0}</span><span className="stat-label">Lotes</span></div>
                  <div className="stat-box"><span className="stat-value">{currentEd.total_animals || 0}</span><span className="stat-label">Animais</span></div>
                  <div className="stat-box"><span className="stat-value">{fmt(currentEd.avg_price_per_animal)}</span><span className="stat-label">Media/Animal</span></div>
                </div>
                {currentEd.preferred_breeds?.length > 0 && (
                  <div className="card-row"><span className="card-label">Racas</span>
                    <div className="breed-tags">{currentEd.preferred_breeds.map((b, i) => <span key={i} className="breed-tag">{b}</span>)}</div>
                  </div>
                )}
                {currentEd.lots?.length > 0 && (
                  <div className="lots-table-wrap">
                    <table className="lots-table">
                      <thead><tr><th>Lote</th><th>Qtd</th><th>Raca</th><th>Sexo</th><th>Peso</th><th>R$/cab</th><th>Total</th><th>Origem</th></tr></thead>
                      <tbody>
                        {currentEd.lots.map((lot, i) => {
                          const qty = lot.quantity || lot.qty || 0;
                          const total = lot.total_value || lot.total || 0;
                          const perAnimal = lot.price_per_animal || (qty > 0 ? Math.round(total / qty) : 0);
                          const peso = lot.weight_at ? `${lot.weight_at}@` : lot.weight_kg ? `${lot.weight_kg}kg` : '-';
                          return (
                            <tr key={i}>
                              <td className="lot-num">{lot.lot_number || lot.lot}</td>
                              <td>{qty}</td>
                              <td>{lot.breed}</td>
                              <td>{lot.sex || '-'}</td>
                              <td>{peso}</td>
                              <td>{fmt(perAnimal)}</td>
                              <td className="lot-total">{fmt(total)}</td>
                              <td className="lot-origin">{lot.origin_farm || '-'}</td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                )}
                {currentEd.notes && <p className="card-notes" style={{marginTop:8}}>{currentEd.notes}</p>}
                {currentEd.awards?.length > 0 && (
                  <div style={{marginTop:8}}>{currentEd.awards.map((a, i) => <div key={i} className="award-item">{a}</div>)}</div>
                )}
              </div>
            )}
          </div>
        )}

        {/* COMPARATIVE ANALYSIS */}
        {editionKeys.length >= 2 && (
          <div className="dossier-card wide" data-testid="card-comparative">
            <div className="card-header"><TrendingUp size={15} /> Comparativo entre Edicoes</div>
            <div className="card-body">
              {comp.investment_trend && <div className="card-row"><span className="card-label">Investimento</span><span>{comp.investment_trend}</span></div>}
              {comp.volume_trend && <div className="card-row"><span className="card-label">Volume</span><span>{comp.volume_trend}</span></div>}
              {comp.breed_preference_changes && <div className="card-row"><span className="card-label">Racas</span><span>{comp.breed_preference_changes}</span></div>}
              {comp.behavior_changes && <div className="card-row"><span className="card-label">Comportamento</span><span>{comp.behavior_changes}</span></div>}
              {!comp.investment_trend && !comp.volume_trend && <span className="card-empty">Analise comparativa sera gerada com mais edicoes</span>}
            </div>
          </div>
        )}

        {/* STRATEGIC ANALYSIS */}
        <div className="dossier-card" data-testid="card-strategic">
          <div className="card-header"><Target size={15} /> Analise Estrategica</div>
          <div className="card-body">
            {sa.commercial_potential && <div className="card-row"><span className="card-label">Potencial</span><span>{sa.commercial_potential}</span></div>}
            {sa.relevance && <div className="card-row"><span className="card-label">Relevancia</span><span>{sa.relevance}</span></div>}
            {sa.approach_opportunities && <div className="card-row"><span className="card-label">Oportunidades</span><span>{sa.approach_opportunities}</span></div>}
            {sa.information_gaps?.length > 0 && (
              <div style={{marginTop:8}}>
                <span className="card-label" style={{display:'block',marginBottom:4}}>Lacunas</span>
                {sa.information_gaps.map((g, i) => <div key={i} className="gap-item">{g}</div>)}
              </div>
            )}
          </div>
        </div>

        {/* WEB PROFILE */}
        <div className="dossier-card" data-testid="card-web">
          <div className="card-header"><Globe size={15} /> Presenca Digital {wp && <span className="enriched-badge">{wp.total_sources} fontes</span>}</div>
          <div className="card-body">
            {!wp ? (
              <div className="card-empty">Clique em "Enriquecer Web" para buscar informacoes online.</div>
            ) : (
              <>
                {wp.web_results?.slice(0, 8).map((r, i) => (
                  <div key={i} className="web-result">
                    <a href={r.url} target="_blank" rel="noreferrer" className="web-result-title">{r.title}</a>
                    <p className="web-result-content">{r.content}</p>
                  </div>
                ))}
                <div className="enriched-at">Ultimo enriquecimento: {new Date(wp.last_enriched).toLocaleString('pt-BR')}</div>
              </>
            )}
          </div>
        </div>

        {/* CHANGELOG */}
        {changelog.length > 0 && (
          <div className="dossier-card wide" data-testid="card-changelog">
            <div className="card-header"><Clock size={15} /> Historico de Alteracoes</div>
            <div className="card-body">
              {changelog.slice(-10).reverse().map((c, i) => (
                <div key={i} className="changelog-item">
                  <span className="changelog-date">{c.date}</span>
                  <span className="changelog-action">{c.action}</span>
                  <span className="changelog-details">{c.details}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

/* ===== SIDEBAR ===== */
function Sidebar({ activeTab, setActiveTab, conversations, profiles, guests, onSelectConversation, onDeleteConversation, onNewChat, isOpen, setIsOpen, activeConvId, onSelectBuyer, onSelectGuest, onAddGuest }) {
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
            <button className="sidebar-new-btn" onClick={onAddGuest} data-testid="add-guest-btn">
              <UserPlus size={13} /> Novo Convidado
            </button>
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

/* ===== ADD GUEST MODAL ===== */
function AddGuestModal({ onSubmit, onClose }) {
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


/* ===== GUEST VIEW (Marketing) ===== */
function GuestView({ guest, onBack, onRefresh }) {
  const [sending, setSending] = useState(false);
  const [manualMsg, setManualMsg] = useState('');

  const dossier = guest?.dossier_data || {};
  const conv = guest?.conversation_history || [];
  const guestMsgs = conv.filter(m => m.from === 'guest').length;
  const agentMsgs = conv.filter(m => m.from === 'agent').length;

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
      <div className="dossier-header">
        <button className="dossier-back" onClick={onBack} data-testid="guest-back"><ArrowLeft size={16} /> Voltar</button>
        <div className="dossier-name-row">
          <h2 className="dossier-name">{guest.name}</h2>
          <span className="status-badge" style={{ background: `${statusColors[guest.status] || '#888'}22`, color: statusColors[guest.status] || '#888' }}>
            {statusLabels[guest.status] || guest.status}
          </span>
        </div>
        <div className="dossier-meta">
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
        {/* Left: Dossier Info */}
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

        {/* Right: Conversation */}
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


/* ===== AUTH SCREEN ===== */
function AuthScreen({ onAuth }) {
  const [mode, setMode] = useState('login');
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    const endpoint = mode === 'login' ? '/api/auth/login' : '/api/auth/register';
    const payload = mode === 'login' ? { email, password } : { name, email, password };

    try {
      const res = await fetch(`${BACKEND_URL}${endpoint}`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (data.error) { setError(data.error); }
      else if (data.token) {
        localStorage.setItem('agente17_token', data.token);
        localStorage.setItem('agente17_user', JSON.stringify(data.user));
        onAuth(data.user, data.token);
      }
    } catch (e) { setError('Erro de conexao'); }
    setLoading(false);
  };

  return (
    <div className="auth-screen" data-testid="auth-screen">
      <div className="auth-card">
        <div className="auth-header">
          <div className="auth-brand">RC Agropecuaria</div>
          <div className="auth-title">17o Mega Leilao</div>
          <div className="auth-subtitle">Qualidade Total</div>
        </div>
        <div className="auth-tabs">
          <button className={`auth-tab ${mode === 'login' ? 'active' : ''}`} onClick={() => { setMode('login'); setError(''); }} data-testid="auth-tab-login">Entrar</button>
          <button className={`auth-tab ${mode === 'register' ? 'active' : ''}`} onClick={() => { setMode('register'); setError(''); }} data-testid="auth-tab-register">Cadastrar</button>
        </div>
        <form onSubmit={handleSubmit} className="auth-form" data-testid="auth-form">
          {mode === 'register' && (
            <input value={name} onChange={e => setName(e.target.value)} placeholder="Seu nome"
              className="auth-input" required data-testid="auth-name" />
          )}
          <input value={email} onChange={e => setEmail(e.target.value)} placeholder="Email"
            type="email" className="auth-input" required data-testid="auth-email" />
          <input value={password} onChange={e => setPassword(e.target.value)} placeholder="Senha"
            type="password" className="auth-input" required data-testid="auth-password" />
          {error && <div className="auth-error" data-testid="auth-error">{error}</div>}
          <button type="submit" className="auth-submit" disabled={loading} data-testid="auth-submit">
            {loading ? <Loader2 size={16} className="spin" /> : (mode === 'login' ? 'Entrar' : 'Cadastrar')}
          </button>
        </form>
      </div>
    </div>
  );
}

/* ===== APP ===== */
export default function App() {
  const { messages, input, setInput, sendMessage, isStreaming, resetChat, conversationId, loadConversation, uploadFile, uploadingFile } = useStreamChat();
  const messagesEndRef = useRef(null);
  const fileInputRef = useRef(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarTab, setSidebarTab] = useState('conversations');
  const [conversations, setConversations] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [guests, setGuests] = useState([]);
  const [activeDossier, setActiveDossier] = useState(null);
  const [activeGuest, setActiveGuest] = useState(null);
  const [showAddGuest, setShowAddGuest] = useState(false);
  const [user, setUser] = useState(null);
  const [authChecked, setAuthChecked] = useState(false);

  const fetchConversations = useCallback(async () => {
    try { const res = await fetch(`${BACKEND_URL}/api/conversations`); const d = await res.json(); setConversations(d.conversations || []); } catch (e) {}
  }, []);

  const fetchProfiles = useCallback(async () => {
    try { const res = await fetch(`${BACKEND_URL}/api/profiles`); const d = await res.json(); setProfiles(d.profiles || []); } catch (e) {}
  }, []);

  const fetchGuests = useCallback(async () => {
    try { const res = await fetch(`${BACKEND_URL}/api/marketing/guests`); const d = await res.json(); setGuests(d.guests || []); } catch (e) {}
  }, []);

  useEffect(() => {
    const token = localStorage.getItem('agente17_token');
    const savedUser = localStorage.getItem('agente17_user');
    if (token && savedUser) {
      try { setUser(JSON.parse(savedUser)); } catch (e) { /* invalid */ }
    }
    setAuthChecked(true);
  }, []);

  useEffect(() => { if (user) { fetchConversations(); fetchProfiles(); fetchGuests(); } }, [user, fetchConversations, fetchProfiles, fetchGuests]);

  useEffect(() => {
    if (messages.length > 0 && !isStreaming && user) {
      const t = setTimeout(() => { fetchConversations(); fetchProfiles(); fetchGuests(); }, 2500);
      return () => clearTimeout(t);
    }
  }, [messages.length, isStreaming, fetchConversations, fetchProfiles, fetchGuests, user]);

  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const handleAuth = (userData) => { setUser(userData); };
  const handleLogout = () => {
    localStorage.removeItem('agente17_token');
    localStorage.removeItem('agente17_user');
    setUser(null);
  };

  if (!authChecked) return null;
  if (!user) return <AuthScreen onAuth={handleAuth} />;

  const handleSelectConversation = (convId) => {
    setActiveDossier(null);
    loadConversation(convId);
    if (window.innerWidth < 900) setSidebarOpen(false);
  };

  const handleDeleteConversation = async (convId) => {
    try { await fetch(`${BACKEND_URL}/api/conversations/${convId}`, { method: 'DELETE' }); setConversations(prev => prev.filter(c => c.id !== convId)); if (conversationId === convId) resetChat(); } catch (e) {}
  };

  const handleNewChat = () => { setActiveDossier(null); resetChat(); if (window.innerWidth < 900) setSidebarOpen(false); };

  const handleSelectBuyer = async (profile) => {
    // Fetch full profile data
    try {
      const res = await fetch(`${BACKEND_URL}/api/profiles/${profile.id}`);
      const full = await res.json();
      setActiveDossier(full);
    } catch (e) {
      setActiveDossier(profile);
    }
    if (window.innerWidth < 900) setSidebarOpen(false);
  };

  const handleEnrich = async (profileId) => {
    try {
      await fetch(`${BACKEND_URL}/api/profiles/${profileId}/enrich`, { method: 'POST' });
      const res = await fetch(`${BACKEND_URL}/api/profiles/${profileId}`);
      const updated = await res.json();
      setActiveDossier(updated);
      fetchProfiles();
    } catch (e) { /* silent */ }
  };

  const handleSelectGuest = async (guest) => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/marketing/guests/${guest.id}`);
      const full = await res.json();
      setActiveGuest(full);
      setActiveDossier(null);
    } catch (e) {
      setActiveGuest(guest);
    }
    if (window.innerWidth < 900) setSidebarOpen(false);
  };

  const handleRefreshGuest = async () => {
    if (!activeGuest) return;
    try {
      const res = await fetch(`${BACKEND_URL}/api/marketing/guests/${activeGuest.id}`);
      const full = await res.json();
      setActiveGuest(full);
      fetchGuests();
    } catch (e) { /* silent */ }
  };

  const handleAddGuest = async (name, phone) => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/marketing/guests`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, phone })
      });
      const data = await res.json();
      if (data.error) { return data.error; }
      fetchGuests();
      setShowAddGuest(false);
      return null;
    } catch (e) { return 'Erro de conexao'; }
  };

  return (
    <div className="app-layout" data-testid="app-layout">
      <Sidebar
        activeTab={sidebarTab} setActiveTab={setSidebarTab}
        conversations={conversations} profiles={profiles} guests={guests}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={handleDeleteConversation}
        onNewChat={handleNewChat} isOpen={sidebarOpen} setIsOpen={setSidebarOpen}
        activeConvId={conversationId} onSelectBuyer={handleSelectBuyer}
        onSelectGuest={handleSelectGuest} onAddGuest={() => setShowAddGuest(true)}
      />

      <div className={`app-container ${sidebarOpen ? 'sidebar-active' : ''}`}>
        <header className="app-header" data-testid="app-header">
          <div className="header-line" />
          <div className="header-subtitle">RC Agropecuaria</div>
          <div className="header-subtext">Rodrigo Canabrava e Convidados</div>
          <h1 className="header-title">17o Mega Leilao</h1>
          <div className="header-highlight">Qualidade Total</div>
          <div className="header-divider" />
          <div className="header-info">
            <span>20 Jun 2025 - Sabado</span>
            <span>Bocaiuva - MG</span>
            <span>5.000 Animais</span>
          </div>
          <button className="new-chat-btn" onClick={handleNewChat} data-testid="new-chat-btn">
            <RefreshCw size={13} /><span>Nova Conversa</span>
          </button>
          <div className="header-user">
            <span className="user-name">{user?.name}</span>
            <button className="logout-btn" onClick={handleLogout} data-testid="logout-btn">Sair</button>
          </div>
        </header>

        {showAddGuest && <AddGuestModal onSubmit={handleAddGuest} onClose={() => setShowAddGuest(false)} />}

        {activeGuest ? (
          <GuestView guest={activeGuest} onBack={() => setActiveGuest(null)} onRefresh={handleRefreshGuest} />
        ) : activeDossier ? (
          <DossierView
            profile={activeDossier}
            onBack={() => setActiveDossier(null)}
            onEnrich={handleEnrich}
          />
        ) : (
          <>
            <main className="chat-area" data-testid="chat-area">
              {messages.length === 0 ? (
                <div className="welcome-screen" data-testid="welcome-screen">
                  <div className="welcome-icon">17</div>
                  <h2 className="welcome-title">Agente 17 - Inteligencia de Mercado</h2>
                  <p className="welcome-text">
                    Sou seu analista de inteligencia para o 17o Mega Leilao Qualidade Total.
                    Posso pesquisar perfis de compradores, analisar o mercado e muito mais.
                  </p>
                  <div className="suggestion-chips" data-testid="suggestion-chips">
                    {SUGGESTIONS.map((s, i) => (
                      <button key={i} className="chip" onClick={() => sendMessage(s)} data-testid={`suggestion-${i}`}>{s}</button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="messages-list" data-testid="messages-list">
                  {messages.map((m) => <MessageBubble key={m.id} message={m} />)}
                  <div ref={messagesEndRef} />
                </div>
              )}
            </main>

            <div className="input-area" data-testid="input-area">
              <form onSubmit={(e) => { e.preventDefault(); sendMessage(); }} className="input-form" data-testid="chat-form">
                <input
                  type="file"
                  ref={fileInputRef}
                  style={{ display: 'none' }}
                  accept=".pdf,.xlsx,.xls,.docx,.txt,.csv,.md"
                  onChange={(e) => { if (e.target.files[0]) { uploadFile(e.target.files[0]); e.target.value = ''; } }}
                  data-testid="file-input"
                />
                <button
                  type="button"
                  className="upload-btn"
                  onClick={() => fileInputRef.current?.click()}
                  disabled={isStreaming || uploadingFile}
                  data-testid="upload-btn"
                  title="Enviar arquivo (PDF, Excel, Word, TXT)"
                >
                  {uploadingFile ? <Loader2 size={16} className="spin" /> : <Paperclip size={16} />}
                </button>
                <input value={input} onChange={(e) => setInput(e.target.value)}
                  placeholder={uploadingFile ? 'Processando arquivo...' : 'Pergunte sobre o leilao, mercado, compradores...'}
                  className="chat-input" disabled={isStreaming || uploadingFile} data-testid="chat-input" />
                <button type="submit" disabled={isStreaming || uploadingFile || !input.trim()} className="send-btn" data-testid="send-btn">
                  {isStreaming ? <Loader2 size={18} className="spin" /> : <Send size={18} />}
                </button>
              </form>
              <div className="input-footer">
                <span className="status-text" data-testid="status-text">
                  Agente 17 - {uploadingFile ? 'Processando arquivo...' : isStreaming ? 'Processando...' : 'Pronto'} | PDF, XLSX, DOCX, TXT
                </span>
              </div>
            </div>
          </>
        )}

        <footer className="app-footer" data-testid="app-footer">
          RC Agropecuaria - Qualidade Total - Bocaiuva - MG
        </footer>
      </div>
    </div>
  );
}
