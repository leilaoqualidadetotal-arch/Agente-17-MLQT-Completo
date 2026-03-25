# Agente 17 - PRD (Product Requirements Document)

## Problema Original
Ferramenta de inteligencia de mercado e marketing para empresa de leiloes de gado (RC Agropecuaria). Sistema inteligente para analise de compradores, gestao de dossies e marketing via mensagens (SMS/WhatsApp).

## Personas
- **Operador de Leilao**: Usa o chat para consultas, analisa dossies de compradores
- **Marketing**: Gerencia convidados inteiramente pelo chat, acompanha conversas automaticas

## Stack Tecnica
- **Backend**: FastAPI (Python), Supabase (PostgreSQL + pgvector)
- **Frontend**: React, CSS customizado
- **IA**: OpenAI GPT-4o com tool-calling + RAG (10 ferramentas)
- **Mensageria**: Twilio SMS (produção) / WhatsApp (configuravel via .env)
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

### Marketing via Chat - 10 Tools IA (Completo)
- `searchWeb` - Pesquisa na web
- `getMarketTrends` - Cotacoes do mercado
- `generateBuyerDossier` - Gera dossie de comprador
- `saveMemory` - Salva na memoria
- `recallMemory` - Busca na memoria
- `updateBuyerDossier` - Atualiza dossie de comprador
- `addMarketingGuest` - Cria convidado + envia SMS automatico
- `listMarketingGuests` - Lista todos convidados com status
- `getGuestDetails` - Perfil completo + conversa
- `sendGuestMessage` - Envia SMS personalizado

### Mensageria (Completo - SMS Producao)
- Numero Twilio SMS: +13185798625 (comprado automaticamente)
- Canal configuravel via MESSAGING_CHANNEL (sms/whatsapp)
- Webhook SMS: /api/webhook/sms
- Webhook WhatsApp: /api/webhook/whatsapp
- Conversas automaticas com IA
- Dossie automatico construido a partir das respostas
- SMS confirmado entregue para numeros brasileiros

### Frontend (Completo)
- Componentes modulares: AuthScreen, Sidebar, DossierView, GuestView, ChatComponents
- Hook customizado useStreamChat
- Layout responsivo com sidebar colapsavel
- Labels atualizados para SMS (sem referencias a WhatsApp)

## Backlog Priorizado

### P2 - Medio Prazo
- Enriquecimento web proativo para compradores e convidados
- Analise comparativa entre edicoes de leilao

### P3 - Futuro
- Dashboard de marketing com metricas
- Score de propensao de compra baseado em conversas
- Migrar para WhatsApp Business API quando Facebook Business estiver disponivel

## Credenciais de Teste
- test@test.com / test

## Configuracao Twilio
- TWILIO_PHONE_NUMBER=+13185798625 (SMS)
- MESSAGING_CHANNEL=sms
- Webhook SMS: /api/webhook/sms (configurado automaticamente no Twilio)
- Custo: ~$0.06/SMS + $1.15/mes pelo numero
