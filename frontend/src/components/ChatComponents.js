import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Search, TrendingUp, FileText, Brain, Loader2, UserPlus, Users, MessageCircle, Send } from 'lucide-react';

const TOOL_INFO = {
  searchWeb: { label: 'Pesquisando na web', Icon: Search },
  updateBuyerDossier: { label: 'Atualizando dossie', Icon: FileText },
  getMarketTrends: { label: 'Analisando mercado', Icon: TrendingUp },
  generateBuyerDossier: { label: 'Gerando dossie de comprador', Icon: FileText },
  saveMemory: { label: 'Salvando na memoria', Icon: Brain },
  recallMemory: { label: 'Consultando memoria', Icon: Brain },
  addMarketingGuest: { label: 'Adicionando convidado', Icon: UserPlus },
  listMarketingGuests: { label: 'Listando convidados', Icon: Users },
  getGuestDetails: { label: 'Buscando perfil do convidado', Icon: MessageCircle },
  sendGuestMessage: { label: 'Enviando WhatsApp', Icon: Send },
};

export function ToolStatus({ tools }) {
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
            {tool.args?.guestName && <span className="tool-query">"{tool.args.guestName}"</span>}
            {tool.args?.region && <span className="tool-query">{tool.args.region}</span>}
            {tool.status === 'done' && <span className="tool-check">done</span>}
          </div>
        );
      })}
    </div>
  );
}

export function MessageBubble({ message }) {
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
