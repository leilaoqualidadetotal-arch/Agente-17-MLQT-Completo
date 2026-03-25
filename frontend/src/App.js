import React, { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Search, TrendingUp, FileText, Brain, Send, RefreshCw, Loader2, MessageSquare, Users, ChevronLeft, ChevronRight, Trash2, Clock } from 'lucide-react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

const TOOL_INFO = {
  searchWeb: { label: 'Pesquisando na web', Icon: Search },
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

function useStreamChat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const abortRef = useRef(null);
  const saveTimeoutRef = useRef(null);

  const saveConversation = useCallback(async (msgs, convId) => {
    if (msgs.length === 0) return;
    try {
      const payload = {
        messages: msgs.map(m => ({ role: m.role, content: m.content, tools: m.tools })),
      };
      if (convId) payload.id = convId;
      const res = await fetch(`${BACKEND_URL}/api/conversations`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (data.id && !convId) {
        setConversationId(data.id);
      }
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
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ messages: allMessages }),
        signal: abortRef.current.signal,
      });

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';
      let finalMessages = [];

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
              setMessages(prev => {
                const updated = [...prev];
                const last = updated[updated.length - 1];
                updated[updated.length - 1] = { ...last, content: last.content + data.content };
                finalMessages = updated;
                return updated;
              });
            }

            if (data.type === 'tool_start') {
              setMessages(prev => {
                const updated = [...prev];
                const last = updated[updated.length - 1];
                updated[updated.length - 1] = {
                  ...last,
                  tools: [...(last.tools || []), { name: data.tool, args: data.args, status: 'running' }],
                };
                finalMessages = updated;
                return updated;
              });
            }

            if (data.type === 'tool_end') {
              setMessages(prev => {
                const updated = [...prev];
                const last = updated[updated.length - 1];
                updated[updated.length - 1] = {
                  ...last,
                  tools: (last.tools || []).map(t =>
                    t.name === data.tool && t.status === 'running' ? { ...t, status: 'done' } : t
                  ),
                };
                finalMessages = updated;
                return updated;
              });
            }

            if (data.type === 'error') {
              setMessages(prev => {
                const updated = [...prev];
                const last = updated[updated.length - 1];
                updated[updated.length - 1] = {
                  ...last,
                  content: last.content || `Erro: ${data.message}`,
                  error: true,
                };
                finalMessages = updated;
                return updated;
              });
            }
          } catch (e) { /* ignore parse errors */ }
        }
      }

      // Save after streaming completes
      setMessages(prev => {
        debouncedSave(prev, conversationId);
        return prev;
      });

    } catch (e) {
      if (e.name !== 'AbortError') {
        setMessages(prev => {
          const updated = [...prev];
          if (updated.length > 0 && updated[updated.length - 1]?.role === 'assistant') {
            updated[updated.length - 1] = {
              ...updated[updated.length - 1],
              content: 'Erro de conexao. Tente novamente.',
              error: true,
            };
          }
          return updated;
        });
      }
    } finally {
      setIsStreaming(false);
    }
  }, [input, isStreaming, messages, conversationId, debouncedSave]);

  const resetChat = useCallback(() => {
    if (abortRef.current) abortRef.current.abort();
    setMessages([]);
    setInput('');
    setIsStreaming(false);
    setConversationId(null);
  }, []);

  const loadConversation = useCallback(async (convId) => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/conversations/${convId}`);
      const data = await res.json();
      if (data.messages) {
        const loaded = data.messages.map((m, i) => ({ ...m, id: Date.now() + i }));
        setMessages(loaded);
        setConversationId(convId);
      }
    } catch (e) { /* silent */ }
  }, []);

  return { messages, input, setInput, sendMessage, isStreaming, resetChat, conversationId, loadConversation };
}

function ToolStatus({ tools }) {
  if (!tools || tools.length === 0) return null;
  return (
    <div className="tool-indicators">
      {tools.map((tool, idx) => {
        const info = TOOL_INFO[tool.name] || { label: tool.name, Icon: Search };
        const { Icon } = info;
        return (
          <div key={idx} className={`tool-pill ${tool.status}`} data-testid={`tool-${tool.name}-${tool.status}`}>
            {tool.status === 'running' ? (
              <Loader2 size={13} className="tool-spinner" />
            ) : (
              <Icon size={13} />
            )}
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

function MessageBubble({ message }) {
  const isUser = message.role === 'user';
  return (
    <div className={`message-row ${isUser ? 'user' : 'assistant'}`} data-testid={`message-${message.role}`}>
      {!isUser && <div className="avatar">17</div>}
      <div className={`message-bubble ${isUser ? 'user-bubble' : 'assistant-bubble'} ${message.error ? 'error-bubble' : ''}`}>
        {!isUser && <ToolStatus tools={message.tools} />}
        {isUser ? (
          <p>{message.content}</p>
        ) : (
          <div className="markdown-content">
            {message.content ? (
              <ReactMarkdown remarkPlugins={[remarkGfm]}>{message.content}</ReactMarkdown>
            ) : (
              message.tools?.length === 0 && (
                <div className="typing-indicator" style={{ margin: 0, padding: 0 }}>
                  <div className="typing-dot" />
                  <div className="typing-dot" />
                  <div className="typing-dot" />
                </div>
              )
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function Sidebar({ activeTab, setActiveTab, conversations, profiles, onSelectConversation, onDeleteConversation, onNewChat, isOpen, setIsOpen, activeConvId }) {
  const formatDate = (iso) => {
    const d = new Date(iso);
    const now = new Date();
    const diff = now - d;
    if (diff < 3600000) return `${Math.max(1, Math.floor(diff / 60000))}min`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h`;
    return d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' });
  };

  return (
    <>
      <button className="sidebar-toggle" onClick={() => setIsOpen(!isOpen)} data-testid="sidebar-toggle">
        {isOpen ? <ChevronLeft size={18} /> : <ChevronRight size={18} />}
      </button>
      <aside className={`sidebar ${isOpen ? 'open' : ''}`} data-testid="sidebar">
        <div className="sidebar-tabs">
          <button
            className={`sidebar-tab ${activeTab === 'conversations' ? 'active' : ''}`}
            onClick={() => setActiveTab('conversations')}
            data-testid="tab-conversations"
          >
            <MessageSquare size={14} />
            <span>Conversas</span>
          </button>
          <button
            className={`sidebar-tab ${activeTab === 'buyers' ? 'active' : ''}`}
            onClick={() => setActiveTab('buyers')}
            data-testid="tab-buyers"
          >
            <Users size={14} />
            <span>Compradores</span>
          </button>
        </div>

        {activeTab === 'conversations' && (
          <div className="sidebar-content">
            <button className="sidebar-new-btn" onClick={onNewChat} data-testid="sidebar-new-chat">
              <RefreshCw size={13} />
              Nova Conversa
            </button>
            <div className="sidebar-list" data-testid="conversations-list">
              {conversations.length === 0 && (
                <div className="sidebar-empty">Nenhuma conversa salva</div>
              )}
              {conversations.map(c => (
                <div
                  key={c.id}
                  className={`sidebar-item ${activeConvId === c.id ? 'active' : ''}`}
                  onClick={() => onSelectConversation(c.id)}
                  data-testid={`conversation-${c.id}`}
                >
                  <div className="sidebar-item-content">
                    <span className="sidebar-item-title">{c.title}</span>
                    <span className="sidebar-item-date">
                      <Clock size={10} /> {formatDate(c.updated_at)}
                    </span>
                  </div>
                  <button
                    className="sidebar-item-delete"
                    onClick={(e) => { e.stopPropagation(); onDeleteConversation(c.id); }}
                    data-testid={`delete-conv-${c.id}`}
                  >
                    <Trash2 size={12} />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {activeTab === 'buyers' && (
          <div className="sidebar-content">
            <div className="sidebar-list" data-testid="buyers-list">
              {profiles.length === 0 && (
                <div className="sidebar-empty">
                  Nenhum comprador pesquisado ainda.
                  Use o chat para gerar dossies.
                </div>
              )}
              {profiles.map(p => (
                <div key={p.id} className="sidebar-item buyer-item" data-testid={`buyer-${p.id}`}>
                  <div className="buyer-avatar">
                    {p.full_name.split(' ').map(w => w[0]).slice(0, 2).join('')}
                  </div>
                  <div className="sidebar-item-content">
                    <span className="sidebar-item-title">{p.full_name}</span>
                    <span className="sidebar-item-date">
                      <Clock size={10} /> {formatDate(p.last_search)}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </aside>
    </>
  );
}

export default function App() {
  const { messages, input, setInput, sendMessage, isStreaming, resetChat, conversationId, loadConversation } = useStreamChat();
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [sidebarTab, setSidebarTab] = useState('conversations');
  const [conversations, setConversations] = useState([]);
  const [profiles, setProfiles] = useState([]);

  const fetchConversations = useCallback(async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/conversations`);
      const data = await res.json();
      setConversations(data.conversations || []);
    } catch (e) { /* silent */ }
  }, []);

  const fetchProfiles = useCallback(async () => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/profiles`);
      const data = await res.json();
      setProfiles(data.profiles || []);
    } catch (e) { /* silent */ }
  }, []);

  useEffect(() => {
    fetchConversations();
    fetchProfiles();
  }, [fetchConversations, fetchProfiles]);

  // Refresh conversations list when messages change (after save)
  useEffect(() => {
    if (messages.length > 0 && !isStreaming) {
      const timer = setTimeout(() => {
        fetchConversations();
        fetchProfiles();
      }, 2500);
      return () => clearTimeout(timer);
    }
  }, [messages.length, isStreaming, fetchConversations, fetchProfiles]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = (e) => {
    e.preventDefault();
    sendMessage();
  };

  const handleSelectConversation = (convId) => {
    loadConversation(convId);
    if (window.innerWidth < 900) setSidebarOpen(false);
  };

  const handleDeleteConversation = async (convId) => {
    try {
      await fetch(`${BACKEND_URL}/api/conversations/${convId}`, { method: 'DELETE' });
      setConversations(prev => prev.filter(c => c.id !== convId));
      if (conversationId === convId) resetChat();
    } catch (e) { /* silent */ }
  };

  const handleNewChat = () => {
    resetChat();
    if (window.innerWidth < 900) setSidebarOpen(false);
  };

  return (
    <div className="app-layout" data-testid="app-layout">
      <Sidebar
        activeTab={sidebarTab}
        setActiveTab={setSidebarTab}
        conversations={conversations}
        profiles={profiles}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={handleDeleteConversation}
        onNewChat={handleNewChat}
        isOpen={sidebarOpen}
        setIsOpen={setSidebarOpen}
        activeConvId={conversationId}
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
            <RefreshCw size={13} />
            <span>Nova Conversa</span>
          </button>
        </header>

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
                  <button key={i} className="chip" onClick={() => sendMessage(s)} data-testid={`suggestion-${i}`}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="messages-list" data-testid="messages-list">
              {messages.map((m) => (
                <MessageBubble key={m.id} message={m} />
              ))}
              <div ref={messagesEndRef} />
            </div>
          )}
        </main>

        <div className="input-area" data-testid="input-area">
          <form onSubmit={handleSubmit} className="input-form" data-testid="chat-form">
            <input
              ref={inputRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Pergunte sobre o leilao, mercado, compradores..."
              className="chat-input"
              disabled={isStreaming}
              data-testid="chat-input"
            />
            <button
              type="submit"
              disabled={isStreaming || !input.trim()}
              className="send-btn"
              data-testid="send-btn"
            >
              {isStreaming ? <Loader2 size={18} className="spin" /> : <Send size={18} />}
            </button>
          </form>
          <div className="input-footer">
            <span className="status-text" data-testid="status-text">
              Agente 17 - {isStreaming ? 'Processando...' : 'Pronto'}
            </span>
          </div>
        </div>

        <footer className="app-footer" data-testid="app-footer">
          RC Agropecuaria - Qualidade Total - Bocaiuva - MG
        </footer>
      </div>
    </div>
  );
}
