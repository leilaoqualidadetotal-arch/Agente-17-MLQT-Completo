// @ts-nocheck
// @ts-nocheck
"use client"
import dynamic from 'next/dynamic'

// Carrega o chat apenas no cliente para evitar erros de hidratação que quebram eventos
const ChatClient = dynamic(() => import('./components/ChatClient'), { 
  ssr: false,
  loading: () => <div style={{ color: '#c9a84c', padding: '20px', textAlign: 'center' }}>Carregando Agente 17...</div>
})

export default function Page() {
  return (
    <div style={{
      minHeight: "100vh",
      background: "#0d2210",
      display: "flex",
      flexDirection: "column",
      alignItems: "center",
      fontFamily: "Georgia, 'Times New Roman', serif",
      color: "#ffffff",
    }}>
      {/* Header Premium (Pode ser SSR) */}
      <div style={{
        width: "100%",
        background: "linear-gradient(180deg, #0a1a0a 0%, #0d2210 100%)",
        borderBottom: "1px solid rgba(201,168,76,0.25)",
        padding: "20px 80px 16px 24px",
        textAlign: "center",
        position: "relative",
      }}>
        <div style={{ width: "40px", height: "1px", background: "#c9a84c", margin: "0 auto 10px" }} />
        <div style={{ fontSize: "10px", letterSpacing: "5px", textTransform: "uppercase", color: "#c9a84c", marginBottom: "4px", fontStyle: "italic" }}>
          RC Agropecuária
        </div>
        <div style={{ fontSize: "9px", letterSpacing: "3px", textTransform: "uppercase", color: "rgba(201,168,76,0.5)", marginBottom: "6px" }}>
          Rodrigo Canabrava e Convidados
        </div>
        <h1 style={{ fontSize: "clamp(20px,4vw,28px)", fontWeight: "400", color: "#ffffff", margin: "0 0 2px 0", letterSpacing: "4px", textTransform: "uppercase" }}>
          17º Mega Leilão
        </h1>
        <div style={{ fontSize: "clamp(13px,2.5vw,17px)", color: "#c9a84c", letterSpacing: "6px", textTransform: "uppercase", marginBottom: "10px" }}>
          Qualidade Total
        </div>
        <div style={{ width: "60px", height: "1px", background: "linear-gradient(90deg, transparent, #c9a84c, transparent)", margin: "0 auto 10px" }} />
        <div style={{ display: "flex", justifyContent: "center", gap: "clamp(10px,3vw,28px)", flexWrap: "wrap", marginBottom: "6px" }}>
          {[["📅", "20 Jun 2025 · Sábado"], ["📍", "Bocaiúva · MG"], ["🐂", "5.000 Animais"]].map(([icon, label], i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: "5px", fontSize: "11px", color: "rgba(255,255,255,0.6)" }}>
              <span>{icon}</span><span>{label}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Chat Component (Client-Only) */}
      <ChatClient />

      {/* Footer */}
      <div style={{ width: "100%", padding: "10px 24px", textAlign: "center", borderTop: "1px solid rgba(201,168,76,0.1)", background: "rgba(0,0,0,0.3)", marginTop: "auto" }}>
        <div style={{ fontSize: "9px", color: "rgba(255,255,255,0.2)", letterSpacing: "2px", textTransform: "uppercase" }}>
          RC Agropecuária · Qualidade Total · Bocaiúva · MG
        </div>
      </div>
    </div>
  )
}


