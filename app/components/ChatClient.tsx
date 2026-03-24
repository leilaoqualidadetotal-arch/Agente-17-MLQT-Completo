"use client"
// @ts-nocheck
import { useChat } from "@ai-sdk/react"
import { useState, useRef, useEffect } from "react"

export default function ChatClient() {
  const [chatKey, setChatKey] = useState(0)
  const chat = useChat({
    api: "/api/chat",
    id: String(chatKey),
    maxSteps: 5,
  }) as any;

  const { messages, input, handleInputChange, handleSubmit, status, sendMessage, append } = chat;

  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  // Função de envio inteligente que detecta o método disponível
  const onFormSubmit = (e: any) => {
    e.preventDefault();
    const currentInput = typeof input === 'string' ? input : (chat.input || "");
    if (!currentInput.trim()) return;

    console.log(">>> [Agente 17] Tentando enviar:", currentInput);
    
    try {
      if (typeof sendMessage === 'function') {
        sendMessage(currentInput);
      } else if (typeof append === 'function') {
        append({ role: 'user', content: currentInput });
      } else if (typeof handleSubmit === 'function') {
        handleSubmit(e);
      }
    } catch (err) {
      console.error("Erro no envio:", err);
    }
  }

  const isBusy = status === 'streaming' || status === 'submitting';

  return (
    <div style={{
      width: "100%", maxWidth: "800px", flex: 1, display: "flex", flexDirection: "column", padding: "20px", gap: "16px",
    }}>
      <div style={{ flex: 1, overflowY: "auto", display: "flex", flexDirection: "column", gap: "16px", minHeight: "400px" }}>
        {messages.length === 0 && (
          <div style={{ textAlign: "center", color: "rgba(201,168,76,0.5)", marginTop: "60px", fontSize: "14px" }}>
            <div style={{ fontSize: "24px", marginBottom: "10px" }}>🐂</div>
            Olá! Sou o Guardião da Qualidade Total.<br/>Como posso ajudar você no 17º Mega Leilão hoje?
          </div>
        )}
        {messages.map((m: any) => (
          <div key={m.id} style={{
            alignSelf: m.role === "user" ? "flex-end" : "flex-start",
            maxWidth: "85%", display: "flex", flexDirection: "column", gap: "4px",
          }}>
            <div style={{
              padding: "12px 16px", borderRadius: "16px",
              background: m.role === "user" ? "#c9a84c" : "rgba(255,255,255,0.05)",
              color: m.role === "user" ? "#0d2210" : "#ffffff",
              border: m.role === "user" ? "none" : "1px solid rgba(201,168,76,0.2)",
              fontSize: "15px", lineHeight: "1.5", whiteSpace: "pre-wrap",
              boxShadow: m.role === "user" ? "0 4px 12px rgba(201,168,76,0.2)" : "none",
            }}>
              {m.content}
              
              {m.toolInvocations?.map((ti: any) => (
                <div key={ti.toolCallId} style={{
                  marginTop: "10px", padding: "10px", background: "rgba(201,168,76,0.1)",
                  borderRadius: "8px", fontSize: "12px", borderLeft: "3px solid #c9a84c",
                  color: "#c9a84c", fontStyle: "italic",
                }}>
                  {ti.toolName === "searchWeb" && `🔍 Pesquisando: ${ti.args.query}...`}
                  {ti.toolName === "generateBuyerDossier" && `📋 Analisando: ${ti.args.buyerName}...`}
                  {ti.state === 'result' && <div style={{ marginTop: '5px', color: 'rgba(255,255,255,0.4)', fontSize: '10px' }}>✅ Processado</div>}
                </div>
              ))}
            </div>
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      <form onSubmit={onFormSubmit} style={{ 
        display: "flex", gap: "12px", marginTop: "20px", background: "rgba(0,0,0,0.2)",
        padding: "10px", borderRadius: "12px", border: "1px solid rgba(201,168,76,0.1)"
      }}>
        <input
          value={input}
          onChange={handleInputChange}
          placeholder="Me fale tudo sobre o mega leilao qualidade total..."
          style={{ flex: 1, background: "transparent", border: "none", padding: "12px", color: "#ffffff", fontSize: "16px", outline: "none" }}
        />
        <button
          type="submit"
          disabled={isBusy}
          style={{
            background: "#c9a84c", color: "#0d2210", border: "none", borderRadius: "8px",
            padding: "0 20px", fontWeight: "bold", cursor: "pointer", 
            opacity: isBusy ? 0.5 : 1, transition: "all 0.2s"
          }}
        >
          {isBusy ? "..." : "Enviar"}
        </button>
      </form>

      <div style={{ fontSize: "10px", color: "rgba(255,255,255,0.2)", display: "flex", justifyContent: "space-between", marginTop: "10px", padding: "0 10px" }}>
        <span>Agente 17 • {status === 'idle' || status === 'ready' ? 'Pronto' : 'Pensando...'}</span>
        <button onClick={() => setChatKey(k => k + 1)} style={{ background: "none", border: "none", color: "#c9a84c", cursor: "pointer", fontSize: "10px", textDecoration: "underline" }}>
          Nova Conversa
        </button>
      </div>
    </div>
  )
}
