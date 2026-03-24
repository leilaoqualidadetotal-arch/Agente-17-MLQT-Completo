import type { Metadata } from "next"

export const metadata: Metadata = {
  title: "17º Mega Leilão Qualidade Total — RC Agropecuária",
  description: "Agente 17 MLQT — Guardião da Qualidade Total. 20 de junho de 2025, Bocaiúva-MG. 5.000 animais.",
  openGraph: {
    title: "17º Mega Leilão Qualidade Total",
    description: "RC Agropecuária — Rodrigo Canabrava e Convidados. 20/06/2025 — Bocaiúva-MG",
    siteName: "RC Agropecuária",
  },
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" suppressHydrationWarning={true}>
      <body style={{ margin: 0, padding: 0, background: "#0d2210" }} suppressHydrationWarning={true}>{children}</body>
    </html>
  )
}
