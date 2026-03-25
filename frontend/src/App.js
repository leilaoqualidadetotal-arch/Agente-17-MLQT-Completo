import React, { useState, useRef, useEffect, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Search, TrendingUp, FileText, Brain, Send, RefreshCw, Loader2 } from 'lucide-react';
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
  "Quais sao os destaques em genetica Nelore?",
  "Me fale sobre a RC Agropecuaria",
];

function useStreamChat() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isStreaming, setIsStreaming] = useState(false);
  const abortRef = useRef(null);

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
                return updated;
              });
            }
          } catch (e) { /* ignore parse errors */ }
        }
      }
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
  }, [input, isStreaming, messages]);

  const resetChat = useCallback(() => {
    if (abortRef.current) abortRef.current.abort();
    setMessages([]);
    setInput('');
    setIsStreaming(false);
  }, []);

  return { messages, input, setInput, sendMessage, isStreaming, resetChat };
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

export default function App() {
  const { messages, input, setInput, sendMessage, isStreaming, resetChat } = useStreamChat();
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const handleSubmit = (e) => {
    e.preventDefault();
    sendMessage();
  };

  return (
    <div className="app-container">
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
        <button className="new-chat-btn" onClick={resetChat} data-testid="new-chat-btn">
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
  );
}
