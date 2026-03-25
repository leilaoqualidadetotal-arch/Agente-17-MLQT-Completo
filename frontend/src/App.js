import React, { useState, useRef, useEffect, useCallback } from 'react';
import { Send, Loader2, Paperclip } from 'lucide-react';
import './App.css';

import { useStreamChat } from './hooks/useStreamChat';
import { MessageBubble } from './components/ChatComponents';
import { DossierView } from './components/DossierView';
import { GuestView, AddGuestModal } from './components/GuestView';
import { Sidebar } from './components/Sidebar';
import { AuthScreen } from './components/AuthScreen';
import { WhatsAppSetup } from './components/WhatsAppSetup';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

const SUGGESTIONS = [
  { label: 'Tendencias do mercado pecuario', text: 'Quais as tendencias do mercado pecuario para 2025?' },
  { label: 'Resumo do 16o leilao', text: 'Faca um resumo completo do 16o Mega Leilao Qualidade Total' },
  { label: 'Top compradores', text: 'Quais os maiores compradores historicos da RC Agropecuaria?' },
  { label: 'Racas mais vendidas', text: 'Quais racas de gado foram mais vendidas nos leiloes?' },
];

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
  const [showWhatsAppSetup, setShowWhatsAppSetup] = useState(false);
  const [whatsappStatus, setWhatsappStatus] = useState(null);
  const [user, setUser] = useState(null);
  const [authChecked, setAuthChecked] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem('user');
    if (saved) { try { setUser(JSON.parse(saved)); } catch (e) {} }
    setAuthChecked(true);
  }, []);

  useEffect(() => { messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [messages]);

  const fetchConversations = useCallback(async () => {
    try { const res = await fetch(`${BACKEND_URL}/api/conversations`); const d = await res.json(); setConversations(d.conversations || []); } catch (e) {}
  }, []);

  const fetchProfiles = useCallback(async () => {
    try { const res = await fetch(`${BACKEND_URL}/api/profiles`); const d = await res.json(); setProfiles(d.profiles || []); } catch (e) {}
  }, []);

  const fetchGuests = useCallback(async () => {
    try { const res = await fetch(`${BACKEND_URL}/api/marketing/guests`); const d = await res.json(); setGuests(d.guests || []); } catch (e) {}
  }, []);

  useEffect(() => { if (user) { fetchConversations(); fetchProfiles(); fetchGuests(); } }, [user, fetchConversations, fetchProfiles, fetchGuests]);

  // Poll WhatsApp connection status
  useEffect(() => {
    if (!user) return;
    const checkWA = async () => {
      try {
        const res = await fetch(`${BACKEND_URL}/api/whatsapp/status`);
        const data = await res.json();
        setWhatsappStatus(data);
      } catch { setWhatsappStatus({ status: 'offline', connected: false }); }
    };
    checkWA();
    const interval = setInterval(checkWA, 30000);
    return () => clearInterval(interval);
  }, [user]);

  useEffect(() => {
    if (messages.length > 0 && !isStreaming && user) {
      const t = setTimeout(() => { fetchConversations(); fetchProfiles(); fetchGuests(); }, 2500);
      return () => clearTimeout(t);
    }
  }, [messages.length, isStreaming, fetchConversations, fetchProfiles, fetchGuests, user]);

  const handleSelectConversation = (convId) => { loadConversation(convId); if (window.innerWidth < 900) setSidebarOpen(false); };
  const handleDeleteConversation = async (id) => {
    try { await fetch(`${BACKEND_URL}/api/conversations/${id}`, { method: 'DELETE' }); fetchConversations(); } catch (e) {}
  };
  const handleNewChat = () => { resetChat(); if (window.innerWidth < 900) setSidebarOpen(false); };

  const handleSelectBuyer = async (profile) => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/profiles/${profile.id}`);
      const full = await res.json();
      setActiveDossier(full);
      setActiveGuest(null);
    } catch (e) { setActiveDossier(profile); }
    if (window.innerWidth < 900) setSidebarOpen(false);
  };

  const handleEnrich = async (profileId) => {
    try {
      await fetch(`${BACKEND_URL}/api/profiles/${profileId}/enrich`, { method: 'POST' });
      const res = await fetch(`${BACKEND_URL}/api/profiles/${profileId}`);
      const updated = await res.json();
      setActiveDossier(updated);
      fetchProfiles();
    } catch (e) {}
  };

  const handleSelectGuest = async (guest) => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/marketing/guests/${guest.id}`);
      const full = await res.json();
      setActiveGuest(full);
      setActiveDossier(null);
    } catch (e) { setActiveGuest(guest); }
    if (window.innerWidth < 900) setSidebarOpen(false);
  };

  const handleRefreshGuest = async () => {
    if (!activeGuest) return;
    try {
      const res = await fetch(`${BACKEND_URL}/api/marketing/guests/${activeGuest.id}`);
      const full = await res.json();
      setActiveGuest(full);
      fetchGuests();
    } catch (e) {}
  };

  const handleAddGuest = async (name, phone) => {
    try {
      const res = await fetch(`${BACKEND_URL}/api/marketing/guests`, {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, phone })
      });
      const data = await res.json();
      if (data.error) return data.error;
      fetchGuests();
      setShowAddGuest(false);
      return null;
    } catch (e) { return 'Erro de conexao'; }
  };

  const handleLogout = () => { localStorage.removeItem('user'); setUser(null); };
  const handleSubmit = (e) => { e.preventDefault(); sendMessage(); };
  const handleFileUpload = (e) => { const file = e.target.files?.[0]; if (file) uploadFile(file); e.target.value = ''; };

  if (!authChecked) return null;
  if (!user) return <AuthScreen onAuth={setUser} />;

  return (
    <div className="app-container" data-testid="app-container">
      <Sidebar
        activeTab={sidebarTab} setActiveTab={setSidebarTab}
        conversations={conversations} profiles={profiles} guests={guests}
        onSelectConversation={handleSelectConversation}
        onDeleteConversation={handleDeleteConversation}
        onNewChat={handleNewChat} isOpen={sidebarOpen} setIsOpen={setSidebarOpen}
        activeConvId={conversationId} onSelectBuyer={handleSelectBuyer}
        onSelectGuest={handleSelectGuest} onAddGuest={() => setShowAddGuest(true)}
        whatsappStatus={whatsappStatus} onOpenWhatsAppSetup={() => setShowWhatsAppSetup(true)}
      />
      <main className="main-area" data-testid="main-area">
        <header className="main-header">
          <div className="logo-area"><div className="logo">17</div><div><span className="logo-title">Agente 17</span><span className="logo-subtitle">Mega Leilao Qualidade Total</span></div></div>
          <div style={{display:'flex',gap:10,alignItems:'center'}}>
            <span className="user-name">{user.name || user.email}</span>
            <button className="logout-btn" onClick={handleLogout} data-testid="logout-btn">Sair</button>
          </div>
        </header>

        {showAddGuest && <AddGuestModal onSubmit={handleAddGuest} onClose={() => setShowAddGuest(false)} />}
        {showWhatsAppSetup && <WhatsAppSetup onClose={() => setShowWhatsAppSetup(false)} />}

        {activeGuest ? (
          <GuestView guest={activeGuest} onBack={() => setActiveGuest(null)} onRefresh={handleRefreshGuest} />
        ) : activeDossier ? (
          <DossierView profile={activeDossier} onBack={() => setActiveDossier(null)} onEnrich={handleEnrich} />
        ) : (
          <div className="chat-area" data-testid="chat-area">
            <div className="messages-container">
              {messages.length === 0 ? (
                <div className="welcome-screen" data-testid="welcome-screen">
                  <div className="welcome-avatar">17</div>
                  <h2 className="welcome-title">Agente 17 MLQT</h2>
                  <p className="welcome-desc">Inteligencia de mercado para o 17o Mega Leilao Qualidade Total. Analise compradores, tendencias e estrategias.</p>
                  <div className="suggestions-grid">
                    {SUGGESTIONS.map((s, i) => (
                      <button key={i} className="suggestion-card" onClick={() => sendMessage(s.text)} data-testid={`suggestion-${i}`}>
                        {s.label}
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                messages.map(m => <MessageBubble key={m.id} message={m} />)
              )}
              <div ref={messagesEndRef} />
            </div>

            <form className="input-area" onSubmit={handleSubmit} data-testid="chat-form">
              <input type="file" ref={fileInputRef} className="file-input-hidden" accept=".pdf,.xlsx,.docx,.txt,.csv,.md"
                onChange={handleFileUpload} data-testid="file-input" />
              <button type="button" className="attach-btn" onClick={() => fileInputRef.current?.click()}
                disabled={uploadingFile} data-testid="attach-btn">
                {uploadingFile ? <Loader2 size={18} className="spin" /> : <Paperclip size={18} />}
              </button>
              <input value={input} onChange={e => setInput(e.target.value)} placeholder="Pergunte sobre o leilao, compradores, mercado..."
                className="chat-input" disabled={isStreaming} data-testid="chat-input" />
              <button type="submit" className="send-btn" disabled={!input.trim() || isStreaming} data-testid="send-btn">
                {isStreaming ? <Loader2 size={18} className="spin" /> : <Send size={18} />}
              </button>
            </form>
            <footer className="footer"><span>RC Agropecuaria &bull; Agente 17 MLQT</span></footer>
          </div>
        )}
      </main>
    </div>
  );
}
