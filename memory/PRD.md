# Agente 17 - PRD (Product Requirements Document)

## Problema Original
Ferramenta de inteligencia de mercado e marketing para empresa de leiloes de gado (RC Agropecuaria). Sistema inteligente para analise de compradores, gestao de dossies e marketing via WhatsApp.

## Personas
- **Operador de Leilao**: Usa o chat para consultas, analisa dossies de compradores
- **Marketing**: Adiciona convidados, acompanha conversas WhatsApp automaticas, tudo pelo chat

## Stack Tecnica
- **Backend**: FastAPI (Python), Supabase (PostgreSQL + pgvector)
- **Frontend**: React, CSS customizado
- **IA**: OpenAI GPT-4o com tool-calling + RAG
- **Integracao**: Twilio WhatsApp, Tavily Search
- **Auth**: JWT com passlib

## Funcionalidades Implementadas

### Core (Completo)
- Sistema de autenticacao (login/registro) com JWT
- Chat com IA (GPT-4o) com streaming e tool-calling
- Sistema RAG com embeddings e busca vetorial
- Upload e processamento de documentos (PDF, Excel)
- Sistema de dossies multi-edicao para compradores (14o e 16o leiloes)
- Enriquecimento web via Tavily Search

### Marketing WhatsApp (Completo)
- Aba "Marketing" no sidebar com lista de convidados
- Modal para adicionar novos convidados (nome + telefone)
- Integracao Twilio para envio/recebimento de mensagens WhatsApp
- Conversas automaticas com IA (agente criativo e adaptativo)
- Dossie automatico construido a partir das respostas do convidado
- Webhook para receber mensagens incoming
- Visualizacao completa do perfil e conversa do convidado (GuestView)

### Marketing via Chat - Tools IA (Completo - 25/03/2026)
- `addMarketingGuest` - Cria convidado e envia convite WhatsApp automaticamente
- `listMarketingGuests` - Lista todos convidados com status e perfil
- `getGuestDetails` - Busca perfil completo e conversa WhatsApp
- `sendGuestMessage` - Envia mensagem WhatsApp personalizada
- Multi-round tool calls (ate 5 rodadas) para operacoes compostas
- SYSTEM_PROMPT atualizado com instrucoes de marketing

### Frontend (Refatorado)
- Componentes modulares: AuthScreen, Sidebar, DossierView, GuestView, ChatComponents
- Hook customizado useStreamChat para logica do chat
- Layout responsivo com sidebar colapsavel
- Tool indicators para todas as 10 ferramentas da IA

## Bugs Corrigidos (25/03/2026)
- **GuestView nao renderizava**: Classe CSS `.main-area` e 15+ outras faltando
- **Chat single-round**: Refatorado para suportar multi-round tool calls

## Backlog Priorizado

### P1 - Proximo
- Migrar Twilio Sandbox para WhatsApp Business API (numero proprio)
  - Registrar numero no Twilio Console → Messaging → WhatsApp Senders
  - Criar message templates aprovados pelo WhatsApp
  - Atualizar TWILIO_WHATSAPP_NUMBER no .env

### P2 - Medio Prazo
- Enriquecimento web proativo para compradores e convidados
- Analise comparativa entre edicoes de leilao

### P3 - Futuro
- Dashboard de marketing com metricas
- Score de propensao de compra baseado em conversas WhatsApp

## Credenciais de Teste
- test@test.com / test
- rodrigo@rcagropecuaria.com / qualidade2025

## Nota sobre Twilio
Atualmente usando Twilio Sandbox (+14155238886). Para producao, usuario precisa:
1. Registrar numero WhatsApp Business no Twilio
2. Criar templates de mensagem
3. Atualizar TWILIO_WHATSAPP_NUMBER
