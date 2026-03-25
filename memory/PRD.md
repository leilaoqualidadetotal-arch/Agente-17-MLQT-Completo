# Agente 17 - PRD (Product Requirements Document)

## Problema Original
Ferramenta de inteligencia de mercado e marketing para empresa de leiloes de gado (RC Agropecuaria). Sistema inteligente para analise de compradores, gestao de dossies e marketing via WhatsApp.

## Personas
- **Operador de Leilao**: Usa o chat para consultas, analisa dossies de compradores
- **Marketing**: Gerencia convidados inteiramente pelo chat, acompanha conversas WhatsApp automaticas

## Stack Tecnica
- **Backend**: FastAPI (Python), Supabase (PostgreSQL + pgvector)
- **Frontend**: React, CSS customizado
- **IA**: OpenAI GPT-4o com tool-calling + RAG (10 ferramentas)
- **WhatsApp**: Baileys (whatsapp-web.js) - servico Node.js na porta 8085
- **SMS Fallback**: Twilio SMS (+13185798625)
- **Busca**: Tavily Search API
- **Auth**: JWT com passlib

## Funcionalidades Implementadas

### Core (Completo)
- Sistema de autenticacao (login/registro) com JWT
- Chat com IA (GPT-4o) com streaming e tool-calling (multi-round, ate 5 rodadas)
- Sistema RAG com embeddings e busca vetorial
- Upload e processamento de documentos (PDF, Excel)
- Sistema de dossies multi-edicao para compradores (14o e 16o leiloes)
- Enriquecimento web via Tavily Search

### WhatsApp via Baileys (Completo - 25/03/2026)
- Servico Node.js com @whiskeysockets/baileys
- QR Code para parear WhatsApp (como WhatsApp Web)
- Envio de mensagens diretamente pelo WhatsApp do usuario
- Webhook para receber mensagens incoming
- Interface de configuracao com QR Code no frontend
- Indicador de status (conectado/desconectado) na sidebar
- Fallback para SMS via Twilio quando WhatsApp indisponivel

### Marketing via Chat - 10 Tools IA (Completo)
- `addMarketingGuest` - Cria convidado + envia WhatsApp automatico
- `listMarketingGuests` - Lista todos convidados com status
- `getGuestDetails` - Perfil completo + conversa
- `sendGuestMessage` - Envia mensagem personalizada
- `searchWeb`, `getMarketTrends`, `generateBuyerDossier`, `saveMemory`, `recallMemory`, `updateBuyerDossier`

### Frontend (Completo)
- Componentes: AuthScreen, Sidebar, DossierView, GuestView, ChatComponents, WhatsAppSetup
- Hook customizado useStreamChat
- Layout responsivo com sidebar colapsavel
- Modal QR Code para WhatsApp
- Indicador de status WhatsApp na aba Marketing

## Arquitetura de Servicos
```
Frontend (React, porta 3000) <-> Backend (FastAPI, porta 8001) <-> WhatsApp Service (Node.js/Baileys, porta 8085)
                                     |                                        |
                                     v                                        v
                                  Supabase                            WhatsApp Web Protocol
                                  PostgreSQL                          (via QR Code pairing)
```

## Backlog Priorizado

### P2 - Medio Prazo
- Enriquecimento web proativo para compradores e convidados
- Analise comparativa entre edicoes de leilao

### P3 - Futuro
- Dashboard de marketing com metricas
- Score de propensao de compra baseado em conversas

## Credenciais de Teste
- test@test.com / test

## Como Usar
1. Abra o app e faca login
2. Va na aba Marketing e clique no botao de WiFi (vermelho)
3. Escaneie o QR Code com seu WhatsApp (Dispositivos conectados > Conectar dispositivo)
4. O indicador ficara verde = pronto
5. Pelo chat: "Convide Joao da Silva, telefone 31999998888"
6. O sistema cria o convidado e envia WhatsApp automaticamente
7. Quando o convidado responder, a IA continua a conversa e constroi o dossie
