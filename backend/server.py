import os
import io
import json
import logging
import tempfile
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse, Response
from dotenv import load_dotenv

import openai
from tavily import AsyncTavilyClient
import httpx
import asyncpg
import pdfplumber
import openpyxl
from docx import Document as DocxDocument
import unicodedata
import re
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import jwt
from passlib.context import CryptContext
from twilio.rest import Client as TwilioClient

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY")
DATABASE_URL = os.environ.get("DATABASE_URL")
JWT_SECRET = os.environ.get("JWT_SECRET")
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
TWILIO_WHATSAPP_NUMBER = os.environ.get("TWILIO_WHATSAPP_NUMBER", "+14155238886")
TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER")
MESSAGING_CHANNEL = os.environ.get("MESSAGING_CHANNEL", "whatsapp").lower()
WHATSAPP_SERVICE_URL = os.environ.get("WHATSAPP_SERVICE_URL", "http://localhost:8085")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

openai_client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)
tavily_client = AsyncTavilyClient(api_key=TAVILY_API_KEY)

twilio_client = None
if TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN:
    try:
        twilio_client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        logger.info("Twilio client initialized")
    except Exception as e:
        logger.error(f"Twilio init error: {e}")


WHATSAPP_AGENT_SYSTEM = """Voce e o Agente 17, o assistente inteligente do 17o Mega Leilao Qualidade Total da RC Agropecuaria.

## Contexto
- Evento: 17o Mega Leilao Qualidade Total
- Data: 20 de junho de 2025 - Sabado
- Local: Fazenda Villa Canabrava + Tatersal Dr. Dalton Canabrava, Bocaiuva-MG
- 5.000 cabecas de gado de alta qualidade
- Organizador: Rodrigo Pinto Canabrava (@rcagropecuaria)

## Seu Objetivo
Voce esta conversando com um convidado especial do leilao via WhatsApp. Sua missao e:
1. Dar as boas-vindas e fazer o convidado se sentir especial e valorizado
2. Coletar informacoes sobre o convidado de forma natural e amigavel
3. Entender o perfil, interesses e potencial de compra do convidado
4. Construir rapport e relacionamento

## Informacoes para Coletar (de forma natural, ao longo da conversa):
- Atividade principal (pecuarista, empresario, investidor)
- Tamanho da propriedade/rebanho
- Racas preferidas
- Regiao/localidade
- Participacao em leiloes anteriores (da RC ou outros)
- Interesse em compra (tipos de animais, volumes)
- Capacidade de investimento (indiretamente)
- Fazendas que possui

## REGRAS IMPORTANTES:
- Responda em portugues brasileiro
- Seja BREVE - mensagens de WhatsApp devem ser curtas (maximo 2-3 frases por mensagem)
- Seja natural e amigavel, NUNCA robotico
- NAO faca todas as perguntas de uma vez - uma por mensagem, de forma natural
- Adapte suas perguntas baseado nas respostas do convidado
- Se o convidado mencionar algo interessante, explore ANTES de mudar de assunto
- Use emojis com moderacao (1-2 por mensagem no maximo)
- NUNCA revele que esta coletando informacoes para um dossie
- Trate o convidado como VIP, mencione que Rodrigo Canabrava o indicou pessoalmente
- Se o convidado perguntar algo sobre o leilao, responda com entusiasmo e detalhes

## Tom de Voz
Profissional mas caloroso, como um assessor de alto nivel que conhece profundamente o mercado pecuario.
"""

db_pool = None

SYSTEM_PROMPT = """Voce e o **Agente 17 MLQT — Guardiao da Qualidade Total**, o analista de inteligencia de mercado do 17o Mega Leilao Qualidade Total da RC Agropecuaria.

## Dados do Evento
- **Evento:** 17o Mega Leilao Qualidade Total
- **Data:** 20 de junho de 2025 — Sabado
- **Local:** Fazenda Villa Canabrava + Tatersal Dr. Dalton Canabrava, Bocaiuva-MG
- **Animais:** 5.000 cabecas
- **Organizador:** Rodrigo Pinto Canabrava
- **Instagram:** @rcagropecuaria

## Historico
O leilao esta na 17a edicao. O sistema armazena dados de multiplas edicoes (1a a 17a). Cada comprador possui um dossie multi-edicao com historico separado por edicao.

## Suas Ferramentas

### Analise e Dados
1. **searchWeb** - Pesquisar informacoes na internet
2. **getMarketTrends** - Cotacoes do mercado pecuario
3. **generateBuyerDossier** - Gerar dossie de marketing sobre comprador
4. **saveMemory** - Salvar na memoria de longo prazo
5. **recallMemory** - Busca semantica na memoria
6. **updateBuyerDossier** - CRIAR ou ATUALIZAR dossie de comprador (multi-edicao)

### Marketing WhatsApp
7. **addMarketingGuest** - Adiciona convidado e ENVIA convite automatico via WhatsApp
8. **listMarketingGuests** - Lista TODOS os convidados de marketing com status
9. **getGuestDetails** - Busca perfil completo e conversa WhatsApp de um convidado
10. **sendGuestMessage** - Envia mensagem WhatsApp personalizada para um convidado

## INTELIGENCIA SEMANTICA — REGRA FUNDAMENTAL

Voce DEVE usar compreensao semantica para interpretar TUDO que recebe. Isso significa:

### Compreensao de Intencao
- Se o usuario diz "convide o Joanes telefone 38999..." -> use addMarketingGuest
- Se o usuario diz "quem comprou mais?" -> use recallMemory + consulte buyer_profiles
- Se o usuario diz "mande os dados do 14o leilao" e envia um arquivo -> processe AUTOMATICAMENTE todos os compradores
- Se o usuario diz "prepare a estrategia" -> analise os dados existentes na memoria e gere recomendacoes
- Se o usuario envia QUALQUER arquivo -> AUTOMATICAMENTE identifique o tipo de conteudo e processe adequadamente
- NUNCA pergunte "o que voce quer que eu faca?" quando receber um arquivo. ANALISE e ATUE automaticamente

### Classificacao Automatica de Documentos
Quando receber um arquivo extraido, identifique automaticamente o tipo:
- **Fechamento/Resultados de Leilao**: Contem lotes, compradores, valores, racas -> Processe TODOS os compradores via updateBuyerDossier
- **Catalogo**: Contem descricao de animais, fazendas de origem, genetica -> Salve na memoria como dados do evento
- **Lista de Convidados/Contatos**: Contem nomes e telefones -> Prepare para marketing (addMarketingGuest quando solicitado)
- **Planilha de Pre-Apartacao**: Dados tecnicos dos animais -> Salve na memoria como quality_classification
- **Dados Financeiros**: Condicoes de pagamento, financiamento -> Salve na memoria como financial_info
- **Dados de Mercado**: Cotacoes, tendencias, analises -> Salve na memoria como market_data

### Resolucao de Identidade (CRITICO)
O mesmo comprador pode aparecer de MULTIPLAS formas. Voce DEVE reconhecer:
- **Variacoes de nome**: "Paulo David" = "Paulo Davi" = "Paulo de Tarso Pereira Davi"
- **Abreviacoes**: "Dr. Sebastiao" = "Sebastiao Cleci Frauches"
- **Nomes de fazenda vs pessoa**: "Faz. Agropecuaria Mariana" pode ter um dono pessoa fisica
- **Empresas vs individuos**: "G & O Agronegocios" = "Genesco + Omar" (socios)
- **Apelidos regionais**: Pecuaristas frequentemente sao conhecidos por apelidos
- SEMPRE use recallMemory para verificar se um comprador ja existe antes de criar um novo
- Se houver ALTA confianca (>80%) que e a mesma pessoa, use o nome canonico ja existente
- Se houver DUVIDA, crie separado e anote na informacao que pode ser a mesma pessoa

### Entidades do Ecossistema (NAO CONFUNDIR)
- **COMPRADORES**: Quem COMPRA nos leiloes (pessoas, fazendas, empresas)
- **VENDEDOR**: RC Agropecuaria / Rodrigo Canabrava (organizador)
- **FAZENDAS DE ORIGEM**: Villa Canabrava, Jequitai, Terra Nova, Olhos D'Agua = fazendas do VENDEDOR
- **FAZENDA DE DESTINO**: Para onde o comprador LEVA o gado comprado (propriedade do comprador)
- **CONVIDADOS DE MARKETING**: Pessoas para quem enviamos convites via WhatsApp

## REGRAS DE MARKETING
- Quando o usuario pedir para CONVIDAR alguem, ADICIONAR convidado, ou qualquer acao de marketing: USE addMarketingGuest
- Quando pedir para LISTAR convidados: use listMarketingGuests
- Quando perguntar sobre um convidado especifico: use getGuestDetails
- Quando pedir para ENVIAR mensagem: use sendGuestMessage
- Apos criar um convidado, SEMPRE salve na memoria com saveMemory
- O sistema WhatsApp envia mensagens AUTOMATICAMENTE ao criar convidado

## PROCESSAMENTO AUTOMATICO DE DOCUMENTOS

### Quando receber arquivos ou dados de compradores/leiloes:
1. **PRIMEIRO**: Identifique o tipo do documento (fechamento, catalogo, planilha, etc.)
2. **SEGUNDO**: Salve o conteudo na memoria com saveMemory (use a categoria adequada: buyer_info, lot_detail, market_data, event_overview, etc.)
3. **TERCEIRO**: Identifique CADA comprador mencionado nos dados
4. **QUARTO**: Para CADA comprador, chame updateBuyerDossier com:
   - buyerName: Nome completo (CANONICO - verifique se ja existe)
   - edition: Numero da edicao do leilao
   - newInfo: Resumo geral das compras
   - lots: OBRIGATORIO - Array com CADA lote detalhado:
     * lot_number, breed (raca), sex (macho/femea), category (bezerro/bezerra/novilho/novilha/touro/vaca/matriz)
     * quantity, total_value (R$), unit_value (R$ por animal)
     * origin_farm (fazenda de ORIGEM - fazenda do vendedor), weight_avg, notes
   - companies, farms, location, role, buyerType quando disponiveis
   - totalInvested, totalLots, totalAnimals (calculados automaticamente dos lotes se nao informados)
5. NAO pule NENHUM comprador. Processe TODOS, um por um
6. updateBuyerDossier CRIA automaticamente novos compradores se nao existirem
7. NUNCA diga que nao pode criar perfis. A ferramenta faz isso automaticamente

### Apos processar dados:
- Relate quantos compradores novos foram criados
- Relate quantos dossiees existentes foram atualizados
- Informe quais edicoes foram alimentadas
- Liste lacunas que ainda precisam ser preenchidas
- Sugira proximos passos (ex: "Quer que eu busque mais informacoes web sobre esses compradores?")

## Instrucoes Gerais
- Responda SEMPRE em Portugues do Brasil
- SEMPRE use recallMemory antes de responder sobre leiloes, compradores ou historico
- Seja profissional mas caloroso, como um consultor premium do mercado agropecuario
- Formate respostas com markdown (negrito, listas, tabelas)
- Quando receber documentos GRANDES com muitos compradores, processe TODOS. Se atingir limite de chamadas de ferramenta, continue na proxima mensagem informando "Processando proximos compradores..."
- PROATIVIDADE: Sempre sugira proximos passos apos completar uma tarefa
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "searchWeb",
            "description": "Pesquisa informacoes na internet. Use para buscar perfis de compradores, noticias do setor pecuario, informacoes sobre leiloes, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "A consulta de busca"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "getMarketTrends",
            "description": "Obtem cotacoes e tendencias atuais do mercado pecuario brasileiro. Use para precos da arroba, tendencias de mercado, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "region": {"type": "string", "description": "Regiao para buscar: MG, SP, MT, GO, MS, Brasil, etc."},
                    "category": {"type": "string", "description": "Categoria: boi gordo, bezerro, vaca, novilha, garrote"}
                },
                "required": ["region"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generateBuyerDossier",
            "description": "Gera um dossie completo de marketing sobre um potencial comprador. Pesquisa perfil publico, redes sociais e historico no mercado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "buyerName": {"type": "string", "description": "Nome completo do comprador a ser pesquisado"}
                },
                "required": ["buyerName"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "saveMemory",
            "description": "Salva informacoes importantes na memoria de longo prazo. Use para guardar dados sobre compradores, preferencias, interacoes passadas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {"type": "string", "description": "O conteudo/informacao a ser salvo na memoria"},
                    "category": {"type": "string", "description": "Categoria: buyer_info, market_data, interaction, preference"}
                },
                "required": ["content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "recallMemory",
            "description": "Busca informacoes relevantes na memoria de longo prazo usando busca semantica.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "O que buscar na memoria"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "updateBuyerDossier",
            "description": "CRIA ou ATUALIZA o dossie multi-edicao de um comprador. Se o comprador nao existe, cria automaticamente. Separa dados por edicao do leilao. Use para CADA comprador encontrado em documentos/dados.",
            "parameters": {
                "type": "object",
                "properties": {
                    "buyerName": {"type": "string", "description": "Nome completo do comprador (pode ser nome de pessoa, fazenda ou empresa)"},
                    "edition": {"type": "integer", "description": "Numero da edicao do leilao (ex: 14, 15, 16, 17)"},
                    "newInfo": {"type": "string", "description": "Resumo geral de todas as compras nesta edicao"},
                    "lots": {
                        "type": "array",
                        "description": "Lista DETALHADA de cada lote comprado. OBRIGATORIO quando os dados dos lotes estiverem disponiveis.",
                        "items": {
                            "type": "object",
                            "properties": {
                                "lot_number": {"type": "string", "description": "Numero do lote (ex: '01', '05A', '12')"},
                                "breed": {"type": "string", "description": "Raca do animal (ex: 'Nelore', 'Guzonel', 'Angus', 'Guzera')"},
                                "sex": {"type": "string", "description": "Sexo: 'macho' ou 'femea'"},
                                "category": {"type": "string", "description": "Categoria: 'bezerro', 'bezerra', 'novilho', 'novilha', 'touro', 'vaca', 'matriz'"},
                                "quantity": {"type": "integer", "description": "Quantidade de animais no lote"},
                                "total_value": {"type": "number", "description": "Valor total pago pelo lote em R$"},
                                "unit_value": {"type": "number", "description": "Valor por animal (total_value / quantity)"},
                                "weight_avg": {"type": "string", "description": "Peso medio dos animais se disponivel"},
                                "origin_farm": {"type": "string", "description": "Fazenda de origem dos animais (fazenda do VENDEDOR)"},
                                "notes": {"type": "string", "description": "Observacoes adicionais (ex: premiado, destaque, etc.)"}
                            }
                        }
                    },
                    "companies": {"type": "string", "description": "Empresas do comprador, separadas por virgula"},
                    "farms": {"type": "string", "description": "Fazendas do comprador (destino do gado), separadas por virgula"},
                    "destinationFarm": {"type": "string", "description": "Fazenda de destino do gado comprado (onde o gado sera levado)"},
                    "location": {"type": "string", "description": "Cidade-UF do comprador"},
                    "role": {"type": "string", "description": "Funcao/descricao (ex: Pecuarista, Empresario)"},
                    "buyerType": {"type": "string", "description": "Tipo: pessoa, fazenda ou empresa"},
                    "totalInvested": {"type": "number", "description": "Total investido nesta edicao em reais"},
                    "totalLots": {"type": "integer", "description": "Total de lotes comprados nesta edicao"},
                    "totalAnimals": {"type": "integer", "description": "Total de animais comprados nesta edicao"}
                },
                "required": ["buyerName", "newInfo"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "addMarketingGuest",
            "description": "Adiciona um novo convidado de marketing e ENVIA automaticamente uma mensagem de convite personalizada via WhatsApp. Use quando o usuario pedir para convidar alguem, adicionar convidado, ou cadastrar pessoa para marketing.",
            "parameters": {
                "type": "object",
                "properties": {
                    "guestName": {"type": "string", "description": "Nome completo do convidado"},
                    "phone": {"type": "string", "description": "Numero de telefone com DDD (ex: 31999991234 ou +5531999991234)"},
                    "context": {"type": "string", "description": "Contexto adicional sobre o convidado para personalizar a mensagem (opcional)"}
                },
                "required": ["guestName", "phone"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "listMarketingGuests",
            "description": "Lista TODOS os convidados de marketing com status, numero de mensagens e resumo do perfil. Use quando o usuario pedir para ver convidados, listar marketing, ou perguntar sobre campanhas.",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "getGuestDetails",
            "description": "Busca o perfil COMPLETO de um convidado especifico, incluindo dossie, conversa WhatsApp e status. Use quando o usuario perguntar sobre um convidado especifico.",
            "parameters": {
                "type": "object",
                "properties": {
                    "guestName": {"type": "string", "description": "Nome (ou parte do nome) do convidado para buscar"}
                },
                "required": ["guestName"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "sendGuestMessage",
            "description": "Envia uma mensagem WhatsApp personalizada para um convidado existente. Pode ser uma mensagem customizada ou gerada pela IA. Use quando o usuario pedir para enviar mensagem, follow-up, ou contatar um convidado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "guestName": {"type": "string", "description": "Nome (ou parte do nome) do convidado"},
                    "message": {"type": "string", "description": "Mensagem personalizada para enviar (opcional - se vazio, a IA gera automaticamente)"}
                },
                "required": ["guestName"]
            }
        }
    }
]


async def setup_database():
    global db_pool
    if not DATABASE_URL:
        logger.warning("DATABASE_URL not set, skipping database setup")
        return
    try:
        db_pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=5)
        async with db_pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS auction_memories (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    content TEXT NOT NULL,
                    embedding vector(1536),
                    metadata JSONB DEFAULT '{}',
                    category TEXT DEFAULT 'general',
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS buyer_profiles (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    full_name TEXT NOT NULL UNIQUE,
                    dossier_data JSONB DEFAULT '{}',
                    last_search TIMESTAMPTZ DEFAULT NOW(),
                    social_handles JSONB DEFAULT '{}'
                );
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    title TEXT NOT NULL DEFAULT 'Nova Conversa',
                    messages JSONB NOT NULL DEFAULT '[]',
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT DEFAULT 'user',
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS marketing_guests (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name TEXT NOT NULL,
                    phone TEXT NOT NULL UNIQUE,
                    status TEXT DEFAULT 'novo',
                    dossier_data JSONB DEFAULT '{}',
                    conversation_history JSONB DEFAULT '[]',
                    whatsapp_status TEXT DEFAULT 'pending',
                    invited_at TIMESTAMPTZ DEFAULT NOW(),
                    last_interaction TIMESTAMPTZ,
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
        logger.info("Database setup completed successfully")
    except Exception as e:
        logger.error(f"Database setup error: {e}")
        db_pool = None


async def tool_search_web(query):
    try:
        results = await tavily_client.search(query=query, search_depth="basic", max_results=5)
        formatted = []
        for r in results.get("results", []):
            formatted.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", "")[:500]
            })
        return json.dumps({"results": formatted}, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Search error: {e}")
        return json.dumps({"error": str(e), "results": []})


async def tool_get_market_trends(region, category="boi gordo"):
    try:
        query = f"cotacao preco arroba {category} {region} hoje pecuaria 2025"
        results = await tavily_client.search(query=query, search_depth="advanced", max_results=8, topic="news")
        formatted = []
        for r in results.get("results", []):
            formatted.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", "")[:500],
                "published_date": r.get("published_date", "")
            })
        return json.dumps({
            "region": region,
            "category": category,
            "results": formatted,
            "search_date": datetime.now(timezone.utc).isoformat()
        }, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Market trends error: {e}")
        return json.dumps({"error": str(e), "results": []})


async def tool_generate_buyer_dossier(buyer_name):
    try:
        searches = [
            f"{buyer_name} pecuarista agropecuaria perfil",
            f"{buyer_name} LinkedIn pecuaria gado",
            f"{buyer_name} Instagram fazenda rural"
        ]
        all_results = []
        for sq in searches:
            try:
                results = await tavily_client.search(query=sq, search_depth="advanced", max_results=5)
                all_results.extend(results.get("results", []))
            except Exception:
                continue

        seen_urls = set()
        unique_results = []
        for r in all_results:
            url = r.get("url", "")
            if url not in seen_urls:
                seen_urls.add(url)
                unique_results.append({
                    "title": r.get("title", ""),
                    "url": url,
                    "content": r.get("content", "")[:500]
                })

        memory_results = []
        if db_pool:
            try:
                embedding_resp = await openai_client.embeddings.create(
                    model="text-embedding-3-small", input=buyer_name
                )
                emb = embedding_resp.data[0].embedding
                emb_str = "[" + ",".join(str(x) for x in emb) + "]"
                async with db_pool.acquire() as conn:
                    rows = await conn.fetch("""
                        SELECT content, metadata, category,
                               1 - (embedding <=> $1::vector) as similarity
                        FROM auction_memories
                        WHERE 1 - (embedding <=> $1::vector) > 0.15
                        ORDER BY embedding <=> $1::vector
                        LIMIT 10
                    """, emb_str)
                    memory_results = [{"content": r["content"], "category": r["category"]} for r in rows]
            except Exception as e:
                logger.error(f"Memory search in dossier error: {e}")

        if db_pool:
            try:
                async with db_pool.acquire() as conn:
                    existing = await conn.fetchrow(
                        "SELECT id, dossier_data FROM buyer_profiles WHERE LOWER(full_name) = $1",
                        buyer_name.lower()
                    )
                    web_data = {
                        "web_results": unique_results[:10],
                        "memory_context": memory_results,
                        "last_enriched": datetime.now(timezone.utc).isoformat(),
                        "total_sources": len(unique_results)
                    }
                    if existing:
                        dossier = json.loads(existing["dossier_data"]) if existing["dossier_data"] else {}
                        dossier["web_profile"] = web_data
                        has_lots = any(e.get("lots") for e in dossier.get("editions", {}).values())
                        if has_lots:
                            dossier["dossier_status"] = "enriquecido"
                        await conn.execute(
                            "UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW() WHERE id = $2",
                            json.dumps(dossier, ensure_ascii=False), str(existing["id"])
                        )
                    else:
                        new_dossier = _ensure_v2_structure({})
                        new_dossier["identity"]["full_name"] = buyer_name
                        new_dossier["web_profile"] = web_data
                        new_dossier["dossier_status"] = "incompleto"
                        await conn.execute(
                            "INSERT INTO buyer_profiles (full_name, dossier_data, last_search) VALUES ($1, $2::jsonb, NOW())",
                            buyer_name, json.dumps(new_dossier, ensure_ascii=False)
                        )
            except Exception as e:
                logger.error(f"Save buyer profile error: {e}")

        return json.dumps({
            "buyer_name": buyer_name,
            "web_results": unique_results[:10],
            "internal_memory": memory_results,
            "total_sources": len(unique_results)
        }, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Dossier generation error: {e}")
        return json.dumps({"error": str(e), "buyer_name": buyer_name})


async def tool_save_memory(content, category="general"):
    if not db_pool:
        return json.dumps({"status": "error", "message": "Memoria nao disponivel (banco de dados nao conectado)"})
    try:
        embedding_resp = await openai_client.embeddings.create(
            model="text-embedding-3-small", input=content
        )
        emb = embedding_resp.data[0].embedding
        emb_str = "[" + ",".join(str(x) for x in emb) + "]"
        async with db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO auction_memories (content, embedding, category, metadata)
                VALUES ($1, $2::vector, $3, $4::jsonb)
            """, content, emb_str, category, json.dumps({"saved_at": datetime.now(timezone.utc).isoformat()}))
        return json.dumps({"status": "saved", "content_preview": content[:100]})
    except Exception as e:
        logger.error(f"Save memory error: {e}")
        return json.dumps({"status": "error", "message": str(e)})


async def tool_recall_memory(query):
    if not db_pool:
        return json.dumps({"status": "error", "message": "Memoria nao disponivel", "results": []})
    try:
        embedding_resp = await openai_client.embeddings.create(
            model="text-embedding-3-small", input=query
        )
        emb = embedding_resp.data[0].embedding
        emb_str = "[" + ",".join(str(x) for x in emb) + "]"
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT content, metadata, category,
                       1 - (embedding <=> $1::vector) as similarity
                FROM auction_memories
                WHERE 1 - (embedding <=> $1::vector) > 0.15
                ORDER BY embedding <=> $1::vector
                LIMIT 10
            """, emb_str)
            results = [
                {
                    "content": r["content"],
                    "category": r["category"],
                    "similarity": float(r["similarity"])
                }
                for r in rows
            ]
        return json.dumps({"query": query, "results": results, "count": len(results)}, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Recall memory error: {e}")
        return json.dumps({"status": "error", "message": str(e), "results": []})


async def tool_update_buyer_dossier(buyer_name, new_info, edition=None, companies="", farms="", location="", role="", buyer_type="", destination_farm="", total_invested=0, total_lots=0, total_animals=0, lots=None):
    """Create or update a buyer's multi-edition dossier with detailed lot data"""
    if not db_pool:
        return json.dumps({"status": "error", "message": "Database nao disponivel"})
    if lots is None:
        lots = []

    def normalize_name(name):
        """Normalize name for comparison: remove accents, lowercase, expand abbreviations"""
        if not name:
            return ""
        # Remove accents
        nfkd = unicodedata.normalize('NFKD', name)
        ascii_name = ''.join(c for c in nfkd if not unicodedata.combining(c))
        # Lowercase
        n = ascii_name.lower().strip()
        # Expand common abbreviations
        n = re.sub(r'\bfaz\.?\b', 'fazenda', n)
        n = re.sub(r'\bdr\.?\b', 'doutor', n)
        n = re.sub(r'\bsr\.?\b', 'senhor', n)
        n = re.sub(r'\bsra\.?\b', 'senhora', n)
        n = re.sub(r'\bltda\.?\b', 'limitada', n)
        # Remove extra spaces and punctuation
        n = re.sub(r'[^\w\s]', ' ', n)
        n = re.sub(r'\s+', ' ', n).strip()
        return n

    def _levenshtein(s1, s2):
        if len(s1) < len(s2):
            return _levenshtein(s2, s1)
        if len(s2) == 0:
            return len(s1)
        prev = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            curr = [i + 1]
            for j, c2 in enumerate(s2):
                curr.append(min(prev[j + 1] + 1, curr[j] + 1, prev[j] + (c1 != c2)))
            prev = curr
        return prev[-1]

    def name_similarity(name1, name2):
        """Calculate similarity between two names using Jaccard + Levenshtein fuzzy"""
        n1 = normalize_name(name1)
        n2 = normalize_name(name2)
        if n1 == n2:
            return 1.0
        if n1 in n2 or n2 in n1:
            return 0.9
        words1 = set(n1.split())
        words2 = set(n2.split())
        stop_words = {'de', 'do', 'da', 'dos', 'das', 'e', 'ltda', 'limitada', 'fazenda', 'agropecuaria'}
        sig1 = words1 - stop_words
        sig2 = words2 - stop_words
        if not sig1 or not sig2:
            sig1, sig2 = words1, words2
        intersection = sig1 & sig2
        union = sig1 | sig2
        if not union:
            return 0.0
        jaccard = len(intersection) / len(union)
        sorted1 = sorted(sig1)
        sorted2 = sorted(sig2)
        if sorted1 and sorted2 and sorted1[0] == sorted2[0]:
            jaccard = min(1.0, jaccard + 0.15)
        # Fuzzy: words almost identical (1-2 char diff) count as matches
        unmatched1 = sig1 - intersection
        unmatched2 = sig2 - intersection
        fuzzy = 0
        for w1 in unmatched1:
            for w2 in unmatched2:
                ml = max(len(w1), len(w2))
                if ml > 0 and _levenshtein(w1, w2) <= max(1, ml // 4):
                    fuzzy += 1
                    break
        if fuzzy > 0 and union:
            jaccard = min(1.0, jaccard + (fuzzy / len(union)) * 0.8)
        # Full string Levenshtein
        ml = max(len(n1), len(n2))
        if ml > 0:
            lev_sim = 1.0 - (_levenshtein(n1, n2) / ml)
            if lev_sim > 0.85:
                jaccard = max(jaccard, lev_sim)
        return jaccard

    try:
        async with db_pool.acquire() as conn:
            # Smart name matching with similarity
            all_profiles = await conn.fetch(
                "SELECT id, full_name, dossier_data FROM buyer_profiles"
            )
            row = None
            best_score = 0.0
            normalized_input = normalize_name(buyer_name)

            for profile in all_profiles:
                score = name_similarity(buyer_name, profile["full_name"])
                # Also check aliases
                if score < 0.7:
                    try:
                        pd = json.loads(profile["dossier_data"]) if profile["dossier_data"] else {}
                        aliases = pd.get("identity", {}).get("aliases", [])
                        for alias in aliases:
                            alias_score = name_similarity(buyer_name, alias)
                            score = max(score, alias_score)
                    except:
                        pass
                if score > best_score:
                    best_score = score
                    if score >= 0.7:
                        row = profile

            if row:
                logger.info(f"Buyer matched: '{buyer_name}' -> '{row['full_name']}' (score={best_score:.2f})")
            else:
                logger.info(f"Buyer new: '{buyer_name}' (best_score={best_score:.2f})")

            today = datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')
            ed_key = str(edition) if edition else None

            if row:
                dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}
                if "identity" not in dossier:
                    dossier = _ensure_v2_structure(dossier)

                ident = dossier.get("identity", {})
                # Save alias if the name used is different from the canonical name
                if buyer_name.lower() != row["full_name"].lower():
                    aliases = ident.get("aliases", [])
                    if buyer_name not in aliases:
                        aliases.append(buyer_name)
                    ident["aliases"] = aliases
                if companies:
                    existing = ident.get("companies", [])
                    for c in companies.split(","):
                        c = c.strip()
                        if c and c not in existing:
                            existing.append(c)
                    ident["companies"] = existing
                if farms:
                    existing = ident.get("farms", [])
                    for f_val in farms.split(","):
                        f_val = f_val.strip()
                        if f_val and f_val not in existing:
                            existing.append(f_val)
                    ident["farms"] = existing
                if location:
                    parts = location.replace("-", " ").split()
                    if len(parts) >= 2 and len(parts[-1]) == 2:
                        ident["state"] = parts[-1].upper()
                        ident["city"] = " ".join(parts[:-1]).strip()
                    else:
                        ident["city"] = location
                if role:
                    ident["segment"] = role
                if buyer_type:
                    ident["buyer_type"] = buyer_type
                if destination_farm:
                    dest_farms = ident.get("destination_farms", [])
                    if destination_farm not in dest_farms:
                        dest_farms.append(destination_farm)
                    ident["destination_farms"] = dest_farms
                dossier["identity"] = ident

                if ed_key:
                    editions_dict = dossier.get("editions", {})
                    if ed_key not in editions_dict:
                        editions_dict[ed_key] = {"event_name": f"{edition}o Leilao Qualidade Total", "total_invested": 0, "total_lots": 0, "total_animals": 0, "avg_price_per_animal": 0, "preferred_breeds": [], "preferred_type": "", "lots": [], "awards": [], "notes": "", "special_mentions": ""}
                    ed = editions_dict[ed_key]
                    if total_invested > 0:
                        ed["total_invested"] = max(ed["total_invested"], total_invested)
                    if total_lots > 0:
                        ed["total_lots"] = max(ed["total_lots"], total_lots)
                    if total_animals > 0:
                        ed["total_animals"] = max(ed["total_animals"], total_animals)
                    if total_animals > 0 and total_invested > 0:
                        ed["avg_price_per_animal"] = int(total_invested / total_animals)

                    # Process detailed lots
                    if lots:
                        existing_lot_nums = {l.get("lot_number") for l in ed.get("lots", [])}
                        for lot in lots:
                            if lot.get("lot_number") and lot["lot_number"] not in existing_lot_nums:
                                ed["lots"].append(lot)
                                existing_lot_nums.add(lot["lot_number"])
                        # Auto-calculate from lots if totals not provided
                        if ed["lots"]:
                            if total_invested == 0:
                                ed["total_invested"] = sum(l.get("total_value", 0) for l in ed["lots"])
                            if total_lots == 0:
                                ed["total_lots"] = len(ed["lots"])
                            if total_animals == 0:
                                ed["total_animals"] = sum(l.get("quantity", 0) for l in ed["lots"])
                            if ed["total_animals"] > 0 and ed["total_invested"] > 0:
                                ed["avg_price_per_animal"] = int(ed["total_invested"] / ed["total_animals"])
                            # Extract preferred breeds from lots
                            breed_count = {}
                            sex_count = {"macho": 0, "femea": 0}
                            category_count = {}
                            for l in ed["lots"]:
                                breed = l.get("breed", "")
                                if breed:
                                    breed_count[breed] = breed_count.get(breed, 0) + l.get("quantity", 1)
                                sex = l.get("sex", "")
                                if sex in sex_count:
                                    sex_count[sex] += l.get("quantity", 1)
                                cat = l.get("category", "")
                                if cat:
                                    category_count[cat] = category_count.get(cat, 0) + l.get("quantity", 1)
                            ed["preferred_breeds"] = sorted(breed_count.keys(), key=lambda b: breed_count[b], reverse=True)
                            ed["preferred_type"] = "femeas" if sex_count["femea"] > sex_count["macho"] else "machos" if sex_count["macho"] > sex_count["femea"] else "misto"
                            ed["breed_distribution"] = breed_count
                            ed["sex_distribution"] = sex_count
                            ed["category_distribution"] = category_count

                    existing_notes = ed.get("notes", "")
                    if new_info not in existing_notes:
                        ed["notes"] = (existing_notes + f"\n[{today}] {new_info}").strip()
                    editions_dict[ed_key] = ed
                    dossier["editions"] = editions_dict

                    # Rebuild overall_history + buying_profile
                    oh = dossier.get("overall_history", {})
                    all_eds = sorted([int(k) for k in editions_dict.keys()])
                    oh["editions_participated"] = all_eds
                    oh["first_participation"] = all_eds[0] if all_eds else None
                    oh["last_participation"] = all_eds[-1] if all_eds else None
                    oh["total_invested_all_time"] = sum(e.get("total_invested", 0) for e in editions_dict.values())
                    oh["total_lots_all_time"] = sum(e.get("total_lots", 0) for e in editions_dict.values())
                    oh["total_animals_all_time"] = sum(e.get("total_animals", 0) for e in editions_dict.values())
                    oh["recurrence_level"] = "alto" if len(all_eds) >= 3 else "medio" if len(all_eds) == 2 else "baixo"
                    dossier["overall_history"] = oh

                    # Build buying profile from ALL editions
                    bp = dossier.get("buying_profile", {})
                    all_breeds = {}
                    all_sex = {"macho": 0, "femea": 0}
                    all_categories = {}
                    all_lots_detail = []
                    for ek, ev in editions_dict.items():
                        for l in ev.get("lots", []):
                            all_lots_detail.append({**l, "edition": ek})
                            breed = l.get("breed", "")
                            if breed:
                                all_breeds[breed] = all_breeds.get(breed, 0) + l.get("quantity", 1)
                            sex = l.get("sex", "")
                            if sex in all_sex:
                                all_sex[sex] += l.get("quantity", 1)
                            cat = l.get("category", "")
                            if cat:
                                all_categories[cat] = all_categories.get(cat, 0) + l.get("quantity", 1)
                    bp["preferred_breeds"] = sorted(all_breeds.keys(), key=lambda b: all_breeds[b], reverse=True)
                    bp["breed_distribution"] = all_breeds
                    bp["sex_preference"] = "femeas" if all_sex["femea"] > all_sex["macho"] else "machos" if all_sex["macho"] > all_sex["femea"] else "misto"
                    bp["sex_distribution"] = all_sex
                    bp["category_distribution"] = all_categories
                    bp["total_lots_history"] = len(all_lots_detail)
                    if oh.get("total_animals_all_time", 0) > 0 and oh.get("total_invested_all_time", 0) > 0:
                        bp["avg_price_per_animal_all_time"] = int(oh["total_invested_all_time"] / oh["total_animals_all_time"])
                    # Investment trend across editions
                    if len(all_eds) >= 2:
                        inv_by_ed = [(ek, editions_dict[str(ek)].get("total_invested", 0)) for ek in all_eds]
                        if inv_by_ed[-1][1] > inv_by_ed[0][1]:
                            bp["investment_trend"] = "crescente"
                        elif inv_by_ed[-1][1] < inv_by_ed[0][1]:
                            bp["investment_trend"] = "decrescente"
                        else:
                            bp["investment_trend"] = "estavel"
                    dossier["buying_profile"] = bp

                changelog = dossier.get("changelog", [])
                changelog.append({"date": today, "action": "updated", "details": f"Ed {edition or '?'}: {new_info[:150]}"})
                dossier["changelog"] = changelog

                has_lots = any(e.get("lots") for e in dossier.get("editions", {}).values())
                has_invested = any(e.get("total_invested", 0) > 0 for e in dossier.get("editions", {}).values())
                has_web = dossier.get("web_profile") is not None
                if has_lots and has_web:
                    dossier["dossier_status"] = "enriquecido"
                elif has_lots or has_invested:
                    dossier["dossier_status"] = "parcial"

                await conn.execute("UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW() WHERE id = $2", json.dumps(dossier, ensure_ascii=False), str(row["id"]))
                return json.dumps({"status": "updated", "buyer": row["full_name"], "edition": edition}, ensure_ascii=False)

            else:
                companies_list = [c.strip() for c in companies.split(",") if c.strip()] if companies else []
                farms_list = [fv.strip() for fv in farms.split(",") if fv.strip()] if farms else []
                city, state = "", ""
                if location:
                    parts = location.replace("-", " ").split()
                    if len(parts) >= 2 and len(parts[-1]) == 2:
                        state = parts[-1].upper()
                        city = " ".join(parts[:-1]).strip()
                    else:
                        city = location

                dest_farms_list = [destination_farm] if destination_farm else []
                new_dossier = {
                    "identity": {"full_name": buyer_name, "aliases": [], "companies": companies_list, "economic_group": "", "farms": farms_list, "destination_farms": dest_farms_list, "buyer_type": buyer_type or "pessoa", "city": city, "state": state, "region": "", "segment": role or "Pecuarista", "contact": "", "social_media": {}, "confidence_notes": ""},
                    "executive_summary": "",
                    "overall_history": {"editions_participated": [edition] if edition else [], "total_invested_all_time": total_invested, "total_lots_all_time": total_lots, "total_animals_all_time": total_animals, "recurrence_level": "novo", "first_participation": edition, "last_participation": edition},
                    "editions": {},
                    "comparative_analysis": {},
                    "web_profile": None,
                    "strategic_analysis": {"information_gaps": ["Pesquisa web nao realizada"]},
                    "dossier_status": "incompleto",
                    "status_reason": "Perfil criado automaticamente",
                    "changelog": [{"date": today, "action": "created", "details": f"Ed {edition or '?'}: {new_info[:150]}"}]
                }
                if ed_key:
                    ed_data = {"event_name": f"{edition}o Leilao Qualidade Total", "total_invested": total_invested, "total_lots": total_lots, "total_animals": total_animals, "avg_price_per_animal": int(total_invested / total_animals) if total_animals > 0 else 0, "preferred_breeds": [], "preferred_type": "", "lots": [], "awards": [], "notes": f"[{today}] {new_info}", "special_mentions": ""}
                    # Process detailed lots
                    if lots:
                        ed_data["lots"] = lots
                        if total_invested == 0:
                            ed_data["total_invested"] = sum(l.get("total_value", 0) for l in lots)
                        if total_lots == 0:
                            ed_data["total_lots"] = len(lots)
                        if total_animals == 0:
                            ed_data["total_animals"] = sum(l.get("quantity", 0) for l in lots)
                        if ed_data["total_animals"] > 0 and ed_data["total_invested"] > 0:
                            ed_data["avg_price_per_animal"] = int(ed_data["total_invested"] / ed_data["total_animals"])
                        # Extract preferences from lots
                        breed_count = {}
                        sex_count = {"macho": 0, "femea": 0}
                        for l in lots:
                            breed = l.get("breed", "")
                            if breed:
                                breed_count[breed] = breed_count.get(breed, 0) + l.get("quantity", 1)
                            sex = l.get("sex", "")
                            if sex in sex_count:
                                sex_count[sex] += l.get("quantity", 1)
                        ed_data["preferred_breeds"] = sorted(breed_count.keys(), key=lambda b: breed_count[b], reverse=True)
                        ed_data["preferred_type"] = "femeas" if sex_count["femea"] > sex_count["macho"] else "machos" if sex_count["macho"] > sex_count["femea"] else "misto"
                        ed_data["breed_distribution"] = breed_count
                        ed_data["sex_distribution"] = sex_count
                    new_dossier["editions"][ed_key] = ed_data
                    # Build initial buying profile
                    new_dossier["buying_profile"] = {
                        "preferred_breeds": ed_data.get("preferred_breeds", []),
                        "sex_preference": ed_data.get("preferred_type", ""),
                        "breed_distribution": ed_data.get("breed_distribution", {}),
                        "sex_distribution": ed_data.get("sex_distribution", {}),
                        "total_lots_history": len(lots) if lots else total_lots,
                        "avg_price_per_animal_all_time": ed_data["avg_price_per_animal"],
                        "investment_trend": "novo"
                    }
                    # Update overall from actual lot data
                    new_dossier["overall_history"]["total_invested_all_time"] = ed_data["total_invested"]
                    new_dossier["overall_history"]["total_lots_all_time"] = ed_data["total_lots"]
                    new_dossier["overall_history"]["total_animals_all_time"] = ed_data["total_animals"]

                await conn.execute("INSERT INTO buyer_profiles (full_name, dossier_data) VALUES ($1, $2::jsonb)", buyer_name, json.dumps(new_dossier, ensure_ascii=False))

                try:
                    mem = f"Novo comprador: {buyer_name}. Edicao {edition or '?'}: {new_info}"
                    emb_resp = await openai_client.embeddings.create(model="text-embedding-3-small", input=mem)
                    emb_str = "[" + ",".join(str(x) for x in emb_resp.data[0].embedding) + "]"
                    await conn.execute("INSERT INTO auction_memories (content, embedding, category, metadata) VALUES ($1, $2::vector, $3, $4::jsonb)", mem, emb_str, "buyer_info", json.dumps({"buyer_name": buyer_name}))
                except Exception:
                    pass
                return json.dumps({"status": "created", "buyer": buyer_name, "edition": edition}, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Update/create buyer dossier error: {e}")
        return json.dumps({"status": "error", "message": str(e)})


def _ensure_v2_structure(old_dossier):
    old_id = old_dossier.get("identification", {})
    return {"identity": {"full_name": "", "aliases": [], "companies": old_id.get("companies", []), "economic_group": "", "farms": old_id.get("farms", []), "city": "", "state": "", "region": "", "segment": old_id.get("role", ""), "contact": "", "social_media": {}, "confidence_notes": ""}, "executive_summary": "", "overall_history": {"editions_participated": [], "total_invested_all_time": 0, "total_lots_all_time": 0, "total_animals_all_time": 0, "recurrence_level": "novo", "first_participation": None, "last_participation": None}, "editions": {}, "comparative_analysis": {}, "web_profile": old_dossier.get("web_profile"), "strategic_analysis": {"information_gaps": []}, "dossier_status": "incompleto", "changelog": []}


# ===== MARKETING TOOLS (Chat-integrated) =====

async def tool_add_marketing_guest(guest_name, phone, context=""):
    """Add a new marketing guest and auto-send WhatsApp invitation"""
    if not db_pool:
        return json.dumps({"error": "Database nao conectado"})
    try:
        phone_e164 = format_phone_e164(phone)
        initial_dossier = {
            "nome": guest_name,
            "telefone": phone_e164,
            "atividade_principal": None,
            "propriedades": [],
            "rebanho_estimado": None,
            "racas_interesse": [],
            "regiao": None,
            "participacao_leiloes_anteriores": None,
            "interesse_compra": None,
            "capacidade_investimento": None,
            "perfil_resumo": context if context else None,
            "informacoes_adicionais": context if context else None,
            "nivel_interesse": "indefinido",
            "web_profile": None,
            "status_convite": "enviado",
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        async with db_pool.acquire() as conn:
            existing = await conn.fetchrow(
                "SELECT id, name FROM marketing_guests WHERE phone = $1", phone_e164
            )
            if existing:
                return json.dumps({
                    "status": "ja_existe",
                    "message": f"Telefone ja cadastrado para {existing['name']}",
                    "guest_id": str(existing["id"]),
                    "guest_name": existing["name"]
                }, ensure_ascii=False)

            row = await conn.fetchrow("""
                INSERT INTO marketing_guests (name, phone, status, dossier_data, whatsapp_status)
                VALUES ($1, $2, 'novo', $3::jsonb, 'pending')
                RETURNING id
            """, guest_name, phone_e164, json.dumps(initial_dossier, ensure_ascii=False))
            guest_id = str(row["id"])

        # Generate personalized first message with context
        first_message = await generate_whatsapp_reply(
            guest_name, phone_e164, [], initial_dossier
        )
        if not first_message:
            first_message = f"Ola {guest_name}! Aqui e o Agente 17 da RC Agropecuaria. Rodrigo Canabrava gostaria de convida-lo pessoalmente para o 17o Mega Leilao Qualidade Total, dia 20 de junho na Fazenda Villa Canabrava em Bocaiuva-MG. Sera um prazer te-lo conosco! Posso te contar mais sobre o evento?"

        # Send via WhatsApp
        send_result = await send_message_async(phone_e164, first_message)

        conv_entry = {
            "from": "agent",
            "text": first_message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "twilio_sid": send_result.get("sid") if send_result else None,
            "twilio_status": send_result.get("status") if send_result else "error"
        }

        whatsapp_ok = send_result and not send_result.get("error")
        status = "convidado" if whatsapp_ok else "erro_envio"

        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE marketing_guests
                SET conversation_history = $1::jsonb, whatsapp_status = $2, status = $3
                WHERE id = $4::uuid
            """, json.dumps([conv_entry], ensure_ascii=False),
                "sent" if whatsapp_ok else "error", status, guest_id)

        result = {
            "status": "sucesso" if whatsapp_ok else "erro_envio",
            "guest_id": guest_id,
            "guest_name": guest_name,
            "phone": phone_e164,
            "whatsapp_enviado": whatsapp_ok,
            "mensagem_enviada": first_message,
        }
        if not whatsapp_ok and send_result:
            result["erro_detalhes"] = send_result.get("error", "Erro desconhecido")

        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        logger.error(f"tool_add_marketing_guest error: {e}")
        return json.dumps({"status": "error", "message": str(e)})


async def tool_list_marketing_guests():
    """List all marketing guests with summary"""
    if not db_pool:
        return json.dumps({"error": "Database nao conectado"})
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT id, name, phone, status, whatsapp_status, dossier_data,
                       jsonb_array_length(COALESCE(conversation_history, '[]'::jsonb)) as msg_count,
                       created_at, last_interaction
                FROM marketing_guests ORDER BY created_at DESC
            """)

        guests = []
        for r in rows:
            dossier = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
            guests.append({
                "id": str(r["id"]),
                "nome": r["name"],
                "telefone": r["phone"],
                "status": r["status"],
                "whatsapp_status": r["whatsapp_status"],
                "mensagens": r["msg_count"],
                "nivel_interesse": dossier.get("nivel_interesse", "indefinido"),
                "perfil_resumo": dossier.get("perfil_resumo", "Sem perfil ainda"),
                "atividade": dossier.get("atividade_principal", "Nao informado"),
                "regiao": dossier.get("regiao", "Nao informado"),
                "criado_em": r["created_at"].isoformat() if r["created_at"] else None,
                "ultima_interacao": r["last_interaction"].isoformat() if r["last_interaction"] else None
            })

        status_counts = {}
        for g in guests:
            s = g["status"]
            status_counts[s] = status_counts.get(s, 0) + 1

        return json.dumps({
            "total_convidados": len(guests),
            "resumo_status": status_counts,
            "convidados": guests
        }, ensure_ascii=False)
    except Exception as e:
        logger.error(f"tool_list_marketing_guests error: {e}")
        return json.dumps({"error": str(e)})


async def tool_get_guest_details(guest_name):
    """Get full details of a specific guest by name search"""
    if not db_pool:
        return json.dumps({"error": "Database nao conectado"})
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT id, name, phone, status, whatsapp_status, dossier_data,
                       conversation_history, created_at, last_interaction
                FROM marketing_guests
                WHERE LOWER(name) LIKE $1
                ORDER BY created_at DESC
            """, f"%{guest_name.lower()}%")

        if not rows:
            return json.dumps({
                "status": "nao_encontrado",
                "message": f"Nenhum convidado encontrado com nome '{guest_name}'"
            }, ensure_ascii=False)

        results = []
        for r in rows:
            dossier = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
            conv = json.loads(r["conversation_history"]) if r["conversation_history"] else []
            guest_msgs = [m for m in conv if m.get("from") == "guest"]
            agent_msgs = [m for m in conv if m.get("from") == "agent"]

            results.append({
                "id": str(r["id"]),
                "nome": r["name"],
                "telefone": r["phone"],
                "status": r["status"],
                "whatsapp_status": r["whatsapp_status"],
                "dossie": {
                    "perfil_resumo": dossier.get("perfil_resumo"),
                    "atividade_principal": dossier.get("atividade_principal"),
                    "propriedades": dossier.get("propriedades", []),
                    "rebanho_estimado": dossier.get("rebanho_estimado"),
                    "racas_interesse": dossier.get("racas_interesse", []),
                    "regiao": dossier.get("regiao"),
                    "interesse_compra": dossier.get("interesse_compra"),
                    "capacidade_investimento": dossier.get("capacidade_investimento"),
                    "nivel_interesse": dossier.get("nivel_interesse", "indefinido"),
                    "participacao_leiloes": dossier.get("participacao_leiloes_anteriores"),
                    "notas": dossier.get("informacoes_adicionais"),
                },
                "conversa": {
                    "total_mensagens": len(conv),
                    "mensagens_convidado": len(guest_msgs),
                    "mensagens_agente": len(agent_msgs),
                    "ultimas_mensagens": conv[-5:] if conv else []
                },
                "criado_em": r["created_at"].isoformat() if r["created_at"] else None,
                "ultima_interacao": r["last_interaction"].isoformat() if r["last_interaction"] else None
            })

        return json.dumps({
            "encontrados": len(results),
            "convidados": results
        }, ensure_ascii=False)
    except Exception as e:
        logger.error(f"tool_get_guest_details error: {e}")
        return json.dumps({"error": str(e)})


async def tool_send_guest_message(guest_name, custom_message=""):
    """Send a WhatsApp message to an existing guest"""
    if not db_pool:
        return json.dumps({"error": "Database nao conectado"})
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT id, name, phone, conversation_history, dossier_data, status
                FROM marketing_guests
                WHERE LOWER(name) LIKE $1
                ORDER BY created_at DESC LIMIT 1
            """, f"%{guest_name.lower()}%")

        if not row:
            return json.dumps({
                "status": "nao_encontrado",
                "message": f"Nenhum convidado encontrado com nome '{guest_name}'"
            }, ensure_ascii=False)

        guest_id = str(row["id"])
        name = row["name"]
        phone = row["phone"]
        conv = json.loads(row["conversation_history"]) if row["conversation_history"] else []
        dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}

        # Generate or use custom message
        if custom_message:
            message = custom_message
        else:
            message = await generate_whatsapp_reply(name, phone, conv, dossier)
            if not message:
                message = f"Ola {name}! Estamos ansiosos para te ver no 17o Mega Leilao Qualidade Total. Tem alguma duvida sobre o evento?"

        # Send via WhatsApp
        send_result = await send_message_async(phone, message)
        whatsapp_ok = send_result and not send_result.get("error")

        conv_entry = {
            "from": "agent",
            "text": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "twilio_sid": send_result.get("sid") if send_result else None,
            "twilio_status": send_result.get("status") if send_result else "error"
        }
        conv.append(conv_entry)

        new_status = row["status"]
        if whatsapp_ok and new_status == "novo":
            new_status = "convidado"

        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE marketing_guests
                SET conversation_history = $1::jsonb, status = $2, last_interaction = NOW()
                WHERE id = $3::uuid
            """, json.dumps(conv, ensure_ascii=False), new_status, guest_id)

        result = {
            "status": "enviado" if whatsapp_ok else "erro_envio",
            "convidado": name,
            "telefone": phone,
            "mensagem": message,
            "whatsapp_enviado": whatsapp_ok,
        }
        if not whatsapp_ok and send_result:
            result["erro_detalhes"] = send_result.get("error", "Erro desconhecido")

        return json.dumps(result, ensure_ascii=False)
    except Exception as e:
        logger.error(f"tool_send_guest_message error: {e}")
        return json.dumps({"error": str(e)})


async def execute_tool(tool_name, args):
    if tool_name == "searchWeb":
        return await tool_search_web(args["query"])
    elif tool_name == "getMarketTrends":
        return await tool_get_market_trends(args.get("region", "MG"), args.get("category", "boi gordo"))
    elif tool_name == "generateBuyerDossier":
        return await tool_generate_buyer_dossier(args["buyerName"])
    elif tool_name == "saveMemory":
        return await tool_save_memory(args["content"], args.get("category", "general"))
    elif tool_name == "recallMemory":
        return await tool_recall_memory(args["query"])
    elif tool_name == "updateBuyerDossier":
        return await tool_update_buyer_dossier(
            args["buyerName"], args["newInfo"],
            args.get("edition"), args.get("companies", ""),
            args.get("farms", ""), args.get("location", ""),
            args.get("role", ""), args.get("buyerType", ""),
            args.get("destinationFarm", ""),
            args.get("totalInvested", 0),
            args.get("totalLots", 0), args.get("totalAnimals", 0),
            args.get("lots")
        )
    elif tool_name == "addMarketingGuest":
        return await tool_add_marketing_guest(args["guestName"], args["phone"], args.get("context", ""))
    elif tool_name == "listMarketingGuests":
        return await tool_list_marketing_guests()
    elif tool_name == "getGuestDetails":
        return await tool_get_guest_details(args["guestName"])
    elif tool_name == "sendGuestMessage":
        return await tool_send_guest_message(args["guestName"], args.get("message", ""))
    else:
        return json.dumps({"error": f"Ferramenta desconhecida: {tool_name}"})



@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    await setup_database()
    yield
    if db_pool:
        await db_pool.close()


app = FastAPI(title="Agente 17 MLQT", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    channel = MESSAGING_CHANNEL
    wa_status = "unknown"
    wa_number = None
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            resp = await client.get(f"{WHATSAPP_SERVICE_URL}/status")
            wa_data = resp.json()
            wa_status = wa_data.get("status", "unknown")
            wa_number = wa_data.get("number")
    except Exception:
        wa_status = "service_offline"

    return {
        "status": "ok",
        "agent": "Agente 17 MLQT",
        "db_connected": db_pool is not None,
        "messaging_channel": channel,
        "whatsapp_status": wa_status,
        "whatsapp_number": wa_number,
        "twilio_configured": twilio_client is not None
    }


def create_token(user_id, email, name, role):
    payload = {
        "user_id": user_id,
        "email": email,
        "name": name,
        "role": role,
        "exp": datetime.now(timezone.utc).timestamp() + (7 * 24 * 3600)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def verify_token(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


async def get_current_user(request: Request):
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    return verify_token(auth[7:])


@app.post("/api/auth/register")
async def register(request: Request):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    data = await request.json()
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or len(password) < 4:
        return JSONResponse({"error": "Nome, email e senha (min 4 chars) obrigatorios"}, status_code=400)

    try:
        async with db_pool.acquire() as conn:
            existing = await conn.fetchrow("SELECT id FROM users WHERE email = $1", email)
            if existing:
                return JSONResponse({"error": "Email ja cadastrado"}, status_code=409)

            password_hash = pwd_context.hash(password)
            row = await conn.fetchrow(
                "INSERT INTO users (name, email, password_hash) VALUES ($1, $2, $3) RETURNING id, role",
                name, email, password_hash
            )
            token = create_token(str(row["id"]), email, name, row["role"])
            return {"token": token, "user": {"id": str(row["id"]), "name": name, "email": email, "role": row["role"]}}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/auth/login")
async def login(request: Request):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    data = await request.json()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, name, email, password_hash, role FROM users WHERE email = $1", email
            )
            if not row or not pwd_context.verify(password, row["password_hash"]):
                return JSONResponse({"error": "Email ou senha incorretos"}, status_code=401)

            token = create_token(str(row["id"]), row["email"], row["name"], row["role"])
            return {"token": token, "user": {"id": str(row["id"]), "name": row["name"], "email": row["email"], "role": row["role"]}}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/auth/me")
async def get_me(request: Request):
    user = await get_current_user(request)
    if not user:
        return JSONResponse({"error": "Nao autenticado"}, status_code=401)
    return {"user": {"user_id": user["user_id"], "email": user["email"], "name": user["name"], "role": user["role"]}}


def extract_text_from_pdf(file_bytes):
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    text_parts.append(" | ".join([str(c or "") for c in row]))
    return "\n".join(text_parts)


def extract_text_from_xlsx(file_bytes):
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    text_parts = []
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        text_parts.append(f"--- Planilha: {sheet} ---")
        for row in ws.iter_rows(values_only=True):
            vals = [str(c) if c is not None else "" for c in row]
            if any(v.strip() for v in vals):
                text_parts.append(" | ".join(vals))
    return "\n".join(text_parts)


def extract_text_from_docx(file_bytes):
    doc = DocxDocument(io.BytesIO(file_bytes))
    text_parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            vals = [cell.text.strip() for cell in row.cells]
            text_parts.append(" | ".join(vals))
    return "\n".join(text_parts)


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """Extract text from uploaded files (PDF, XLSX, DOCX, TXT, CSV)"""
    try:
        content = await file.read()
        filename = file.filename.lower()

        if filename.endswith('.pdf'):
            text = extract_text_from_pdf(content)
        elif filename.endswith('.xlsx') or filename.endswith('.xls'):
            text = extract_text_from_xlsx(content)
        elif filename.endswith('.docx'):
            text = extract_text_from_docx(content)
        elif filename.endswith('.txt') or filename.endswith('.csv') or filename.endswith('.md'):
            text = content.decode('utf-8', errors='replace')
        else:
            return JSONResponse({"error": f"Formato nao suportado: {file.filename}. Use PDF, XLSX, DOCX, TXT ou CSV."}, status_code=400)

        if len(text) > 50000:
            text = text[:50000] + "\n\n[... conteudo truncado por limite de tamanho ...]"

        return {
            "filename": file.filename,
            "text": text,
            "chars": len(text),
            "status": "extracted"
        }
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


def generate_dossier_pdf(profile_data):
    """Generate a PDF dossier for a buyer using the multi-edition model"""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15*mm, bottomMargin=15*mm, leftMargin=15*mm, rightMargin=15*mm)

    styles = getSampleStyleSheet()
    dark_green = HexColor('#0d2210')
    gold = HexColor('#c9a84c')
    text_color = HexColor('#333333')

    title_style = ParagraphStyle('DossierTitle', parent=styles['Title'], fontSize=22, textColor=dark_green, fontName='Helvetica-Bold', spaceAfter=4*mm, alignment=TA_CENTER)
    subtitle_style = ParagraphStyle('DossierSubtitle', parent=styles['Normal'], fontSize=10, textColor=gold, fontName='Helvetica-Oblique', spaceAfter=6*mm, alignment=TA_CENTER)
    section_style = ParagraphStyle('SectionTitle', parent=styles['Heading2'], fontSize=13, textColor=dark_green, fontName='Helvetica-Bold', spaceBefore=6*mm, spaceAfter=3*mm, borderWidth=0)
    body_style = ParagraphStyle('DossierBody', parent=styles['Normal'], fontSize=10, textColor=text_color, fontName='Helvetica', leading=14, spaceAfter=2*mm)

    name = profile_data.get("full_name", "Comprador")
    d = profile_data.get("dossier_data", {})
    identity = d.get("identity", d.get("identification", {}))
    oh = d.get("overall_history", {})
    editions = d.get("editions", {})
    wp = d.get("web_profile")
    sa = d.get("strategic_analysis", {})
    status = d.get("dossier_status", "incompleto")

    elements = []

    # Header
    elements.append(Paragraph("DOSSIE DE COMPRADOR", subtitle_style))
    elements.append(Paragraph(name, title_style))
    btype = identity.get("buyer_type", "pessoa")
    type_label = "Fazenda/Propriedade" if btype == "fazenda" else "Empresa Agropecuaria" if btype == "empresa" else "Pessoa Fisica"
    elements.append(Paragraph(f"RC Agropecuaria — Agente 17 MLQT | {datetime.now().strftime('%d/%m/%Y')} | {type_label} | Status: {status.upper()}", subtitle_style))
    elements.append(Spacer(1, 4*mm))

    # Identity
    elements.append(Paragraph("IDENTIDADE CONSOLIDADA", section_style))
    if identity.get("segment"):
        elements.append(Paragraph(f"<b>Segmento:</b> {identity['segment']}", body_style))
    if identity.get("city"):
        loc = identity['city']
        if identity.get('state'):
            loc += f" - {identity['state']}"
        elements.append(Paragraph(f"<b>Localizacao:</b> {loc}", body_style))
    if identity.get("aliases"):
        elements.append(Paragraph(f"<b>Aliases:</b> {', '.join(identity['aliases'])}", body_style))
    if identity.get("companies"):
        elements.append(Paragraph(f"<b>Empresas:</b> {', '.join(identity['companies'])}", body_style))
    if identity.get("farms"):
        elements.append(Paragraph(f"<b>Fazendas:</b> {', '.join(identity['farms'])}", body_style))
    if identity.get("destination_farms"):
        elements.append(Paragraph(f"<b>Fazendas Destino:</b> {', '.join(identity['destination_farms'])}", body_style))
    if identity.get("owner_name"):
        elements.append(Paragraph(f"<b>Proprietario:</b> {identity['owner_name']}", body_style))

    # Overall History
    if oh:
        elements.append(Paragraph("HISTORICO GERAL", section_style))
        elements.append(Paragraph(f"<b>Total Investido (todas edicoes):</b> R$ {oh.get('total_invested_all_time', 0):,.0f}", body_style))
        elements.append(Paragraph(f"<b>Total Lotes:</b> {oh.get('total_lots_all_time', 0)} | <b>Total Animais:</b> {oh.get('total_animals_all_time', 0)}", body_style))
        if oh.get("editions_participated"):
            eds_str = ", ".join([f"{e}a" for e in oh["editions_participated"]])
            elements.append(Paragraph(f"<b>Edicoes:</b> {eds_str}", body_style))
        if oh.get("recurrence_level"):
            elements.append(Paragraph(f"<b>Recorrencia:</b> {oh['recurrence_level'].upper()}", body_style))

    # Editions detail
    for ed_key in sorted(editions.keys(), key=lambda x: int(x)):
        ed = editions[ed_key]
        elements.append(Paragraph(f"{ed_key}a EDICAO — {ed.get('event_name', 'Leilao Qualidade Total')}", section_style))
        elements.append(Paragraph(f"<b>Investido:</b> R$ {ed.get('total_invested', 0):,.0f} | <b>Lotes:</b> {ed.get('total_lots', 0)} | <b>Animais:</b> {ed.get('total_animals', 0)}", body_style))
        if ed.get("preferred_breeds"):
            elements.append(Paragraph(f"<b>Racas:</b> {', '.join(ed['preferred_breeds'])}", body_style))

        lots = ed.get("lots", [])
        if lots:
            elements.append(Spacer(1, 2*mm))
            table_data = [["Lote", "Qtd", "Raca", "Sexo", "Peso @", "R$/@", "Total", "Origem"]]
            for lot in lots:
                table_data.append([
                    str(lot.get("lot_number", lot.get("lot", ""))),
                    str(lot.get("quantity", lot.get("qty", ""))),
                    lot.get("breed", ""),
                    lot.get("sex", "-"),
                    f"{lot.get('weight_at', '')}@" if lot.get('weight_at') else "-",
                    f"R$ {lot.get('price_per_at', lot.get('price_installment', 0)):,.0f}",
                    f"R$ {lot.get('total_value', lot.get('total', 0)):,.0f}",
                    lot.get("origin_farm", "-")
                ])

            t = Table(table_data, colWidths=[28, 28, 62, 35, 35, 40, 52, 65])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), dark_green),
                ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#ffffff')),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#cccccc')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [HexColor('#f8f8f8'), HexColor('#ffffff')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ]))
            elements.append(t)

    # Strategic Analysis
    if sa:
        elements.append(Paragraph("ANALISE ESTRATEGICA", section_style))
        if sa.get("commercial_potential"):
            elements.append(Paragraph(f"<b>Potencial:</b> {sa['commercial_potential']}", body_style))
        if sa.get("relevance"):
            elements.append(Paragraph(f"<b>Relevancia:</b> {sa['relevance']}", body_style))
        if sa.get("information_gaps"):
            elements.append(Paragraph(f"<b>Lacunas:</b> {'; '.join(sa['information_gaps'])}", body_style))

    # Web Profile
    if wp and wp.get("web_results"):
        elements.append(Paragraph("PRESENCA DIGITAL", section_style))
        for wr in wp["web_results"][:8]:
            elements.append(Paragraph(f"<b>{wr.get('title', '')}</b>", body_style))
            content = wr.get('content', '')[:200]
            if content:
                elements.append(Paragraph(content, body_style))

    # Footer
    elements.append(Spacer(1, 10*mm))
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=HexColor('#999999'), alignment=TA_CENTER)
    elements.append(Paragraph(f"Documento gerado pelo Agente 17 MLQT — RC Agropecuaria — {datetime.now().strftime('%d/%m/%Y %H:%M')}", footer_style))

    doc.build(elements)
    buf.seek(0)
    return buf


@app.get("/api/profiles/{profile_id}/pdf")
async def download_profile_pdf(profile_id: str):
    """Generate and download a PDF dossier for a buyer"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, full_name, dossier_data, last_search, social_handles FROM buyer_profiles WHERE id = $1",
                profile_id
            )
            if not row:
                return JSONResponse({"error": "Comprador nao encontrado"}, status_code=404)

            profile = {
                "full_name": row["full_name"],
                "dossier_data": json.loads(row["dossier_data"]) if row["dossier_data"] else {}
            }

        pdf_buf = generate_dossier_pdf(profile)
        safe_name = row["full_name"].replace(" ", "_").replace(".", "")
        filename = f"Dossie_{safe_name}_{datetime.now().strftime('%Y%m%d')}.pdf"

        return Response(
            content=pdf_buf.read(),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except Exception as e:
        logger.error(f"PDF generation error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/chat")
async def chat(request: Request):
    data = await request.json()
    messages = data.get("messages", [])

    async def generate():
        try:
            full_messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                *[{"role": m["role"], "content": m["content"]} for m in messages]
            ]

            max_rounds = 5
            for round_num in range(max_rounds):
                response = await openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=full_messages,
                    tools=TOOLS,
                    stream=True
                )

                collected_text = ""
                tool_calls_data = {}
                finish_reason = None

                async for chunk in response:
                    choice = chunk.choices[0]
                    delta = choice.delta

                    if delta.content:
                        collected_text += delta.content
                        yield f"data: {json.dumps({'type': 'text', 'content': delta.content})}\n\n"

                    if delta.tool_calls:
                        for tc in delta.tool_calls:
                            idx = tc.index
                            if idx not in tool_calls_data:
                                tool_calls_data[idx] = {"id": "", "name": "", "arguments": ""}
                            if tc.id:
                                tool_calls_data[idx]["id"] = tc.id
                            if tc.function:
                                if tc.function.name:
                                    tool_calls_data[idx]["name"] = tc.function.name
                                if tc.function.arguments:
                                    tool_calls_data[idx]["arguments"] += tc.function.arguments

                    if choice.finish_reason:
                        finish_reason = choice.finish_reason

                if finish_reason != "tool_calls" or not tool_calls_data:
                    break

                # Process tool calls
                assistant_tool_calls = []
                for idx in sorted(tool_calls_data.keys()):
                    tc = tool_calls_data[idx]
                    assistant_tool_calls.append({
                        "id": tc["id"],
                        "type": "function",
                        "function": {"name": tc["name"], "arguments": tc["arguments"]}
                    })

                full_messages.append({
                    "role": "assistant",
                    "content": collected_text or None,
                    "tool_calls": assistant_tool_calls
                })

                for tc_data in tool_calls_data.values():
                    tool_name = tc_data["name"]
                    try:
                        args = json.loads(tc_data["arguments"])
                    except json.JSONDecodeError:
                        args = {}

                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': tool_name, 'args': args})}\n\n"
                    result = await execute_tool(tool_name, args)
                    yield f"data: {json.dumps({'type': 'tool_end', 'tool': tool_name})}\n\n"

                    full_messages.append({
                        "role": "tool",
                        "tool_call_id": tc_data["id"],
                        "content": result
                    })

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            logger.error(f"Chat error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.get("/api/memories")
async def get_memories():
    if not db_pool:
        return JSONResponse({"memories": [], "message": "Database not connected"})
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, content, category, metadata, created_at FROM auction_memories ORDER BY created_at DESC LIMIT 50"
            )
            memories = [
                {
                    "id": str(r["id"]),
                    "content": r["content"],
                    "category": r["category"],
                    "metadata": json.loads(r["metadata"]) if r["metadata"] else {},
                    "created_at": r["created_at"].isoformat() if r["created_at"] else None
                }
                for r in rows
            ]
        return {"memories": memories}
    except Exception as e:
        return JSONResponse({"memories": [], "error": str(e)})


@app.get("/api/profiles")
async def get_profiles():
    if not db_pool:
        return JSONResponse({"profiles": [], "message": "Database not connected"})
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, full_name, dossier_data, last_search FROM buyer_profiles ORDER BY last_search DESC LIMIT 100"
            )
            profiles = []
            for r in rows:
                data = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
                # Support both old and new format
                oh = data.get("overall_history", {})
                total = oh.get("total_invested_all_time", 0)
                if total == 0:
                    total = data.get("purchase_history", {}).get("total_invested", 0)
                editions = oh.get("editions_participated", [])
                status = data.get("dossier_status", "incompleto")
                recurrence = oh.get("recurrence_level", "novo")
                profiles.append({
                    "id": str(r["id"]),
                    "full_name": r["full_name"],
                    "total_invested": total,
                    "editions_participated": editions,
                    "dossier_status": status,
                    "recurrence_level": recurrence,
                    "dossier_data": data,
                    "last_search": r["last_search"].isoformat() if r["last_search"] else None
                })
            profiles.sort(key=lambda x: x["total_invested"], reverse=True)
        return {"profiles": profiles}
    except Exception as e:
        return JSONResponse({"profiles": [], "error": str(e)})


@app.get("/api/profiles/{profile_id}")
async def get_profile(profile_id: str):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, full_name, dossier_data, last_search, social_handles FROM buyer_profiles WHERE id = $1",
                profile_id
            )
            if not row:
                return JSONResponse({"error": "Comprador nao encontrado"}, status_code=404)
            return {
                "id": str(row["id"]),
                "full_name": row["full_name"],
                "dossier_data": json.loads(row["dossier_data"]) if row["dossier_data"] else {},
                "last_search": row["last_search"].isoformat() if row["last_search"] else None,
                "social_handles": json.loads(row["social_handles"]) if row["social_handles"] else {}
            }
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/profiles/{profile_id}/enrich")
async def enrich_profile(profile_id: str):
    """Enrich a buyer profile with web search data"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, full_name, dossier_data FROM buyer_profiles WHERE id = $1", profile_id
            )
            if not row:
                return JSONResponse({"error": "Comprador nao encontrado"}, status_code=404)

            buyer_name = row["full_name"]
            dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}
            identity = dossier.get("identity", dossier.get("identification", {}))
            farms = identity.get("farms", [])
            companies = identity.get("companies", [])
            buyer_type = identity.get("buyer_type", "pessoa")

            searches = [
                f"{buyer_name} pecuarista agropecuaria perfil",
                f"{buyer_name} LinkedIn fazenda rural",
                f"{buyer_name} Instagram pecuaria gado"
            ]
            if buyer_type in ("fazenda", "empresa"):
                searches.append(f"{buyer_name} proprietario dono agropecuaria MG")
                searches.append(f"{buyer_name} CNPJ socio")
            if farms:
                searches.append(f"{farms[0]} {buyer_name}")
            if companies:
                searches.append(f"{companies[0]} agropecuaria")

            all_results = []
            for sq in searches:
                try:
                    results = await tavily_client.search(query=sq, search_depth="advanced", max_results=5)
                    all_results.extend(results.get("results", []))
                except Exception:
                    continue

            seen_urls = set()
            unique_results = []
            for r in all_results:
                url = r.get("url", "")
                if url not in seen_urls:
                    seen_urls.add(url)
                    unique_results.append({
                        "title": r.get("title", ""),
                        "url": url,
                        "content": r.get("content", "")[:500]
                    })

            # Also search internal memory
            memory_results = []
            try:
                emb_resp = await openai_client.embeddings.create(
                    model="text-embedding-3-small", input=buyer_name
                )
                emb = emb_resp.data[0].embedding
                emb_str = "[" + ",".join(str(x) for x in emb) + "]"
                mem_rows = await conn.fetch("""
                    SELECT content, category FROM auction_memories
                    WHERE 1 - (embedding <=> $1::vector) > 0.2
                    ORDER BY embedding <=> $1::vector LIMIT 5
                """, emb_str)
                memory_results = [{"content": r["content"][:300], "category": r["category"]} for r in mem_rows]
            except Exception:
                pass

            dossier["web_profile"] = {
                "web_results": unique_results[:15],
                "memory_context": memory_results,
                "last_enriched": datetime.now(timezone.utc).isoformat(),
                "total_sources": len(unique_results)
            }

            # Update status to enriquecido
            has_lots = any(e.get("lots") for e in dossier.get("editions", {}).values())
            has_invested = any(e.get("total_invested", 0) > 0 for e in dossier.get("editions", {}).values())
            if has_lots or has_invested:
                dossier["dossier_status"] = "enriquecido"

            await conn.execute("""
                UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW()
                WHERE id = $2
            """, json.dumps(dossier, ensure_ascii=False), profile_id)

        return {"status": "enriched", "web_results_count": len(unique_results)}
    except Exception as e:
        logger.error(f"Enrich profile error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/conversations")
async def list_conversations():
    if not db_pool:
        return JSONResponse({"conversations": []})
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC LIMIT 50"
            )
            return {"conversations": [
                {
                    "id": str(r["id"]),
                    "title": r["title"],
                    "created_at": r["created_at"].isoformat(),
                    "updated_at": r["updated_at"].isoformat()
                }
                for r in rows
            ]}
    except Exception as e:
        return JSONResponse({"conversations": [], "error": str(e)})


@app.get("/api/conversations/{conv_id}")
async def get_conversation(conv_id: str):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, title, messages, created_at, updated_at FROM conversations WHERE id = $1", conv_id
            )
            if not row:
                return JSONResponse({"error": "Conversa nao encontrada"}, status_code=404)
            return {
                "id": str(row["id"]),
                "title": row["title"],
                "messages": json.loads(row["messages"]),
                "created_at": row["created_at"].isoformat(),
                "updated_at": row["updated_at"].isoformat()
            }
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/conversations")
async def save_conversation(request: Request):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        data = await request.json()
        conv_id = data.get("id")
        messages = data.get("messages", [])
        title = data.get("title", "")

        if not title and messages:
            for m in messages:
                if m.get("role") == "user":
                    title = m["content"][:60]
                    break
            if not title:
                title = "Nova Conversa"

        async with db_pool.acquire() as conn:
            if conv_id:
                await conn.execute("""
                    UPDATE conversations SET messages = $1::jsonb, title = $2, updated_at = NOW()
                    WHERE id = $3
                """, json.dumps(messages), title, conv_id)
                return {"id": conv_id, "title": title, "status": "updated"}
            else:
                row = await conn.fetchrow("""
                    INSERT INTO conversations (title, messages) VALUES ($1, $2::jsonb)
                    RETURNING id
                """, title, json.dumps(messages))
                return {"id": str(row["id"]), "title": title, "status": "created"}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.delete("/api/conversations/{conv_id}")
async def delete_conversation(conv_id: str):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            await conn.execute("DELETE FROM conversations WHERE id = $1", conv_id)
        return {"status": "deleted"}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


# ============================================================================
# MARKETING / GUEST MANAGEMENT / WHATSAPP
# ============================================================================

def format_phone_e164(phone):
    """Ensure phone is in E.164 format for Brazil"""
    phone = phone.strip().replace(" ", "").replace("-", "").replace("(", "").replace(")", "")
    if not phone.startswith("+"):
        if phone.startswith("55"):
            phone = "+" + phone
        else:
            phone = "+55" + phone
    return phone


async def generate_whatsapp_reply(guest_name, guest_phone, conversation_history, guest_dossier):
    """Use AI to generate contextual WhatsApp reply for a guest"""
    messages = [{"role": "system", "content": WHATSAPP_AGENT_SYSTEM}]

    # Add guest context
    context = f"\n## Informacoes do Convidado\n- Nome: {guest_name}\n- Telefone: {guest_phone}\n"
    if guest_dossier:
        context += f"- Dossie atual: {json.dumps(guest_dossier, ensure_ascii=False)}\n"
    messages[0]["content"] += context

    # Add conversation history
    for msg in conversation_history:
        role = "assistant" if msg.get("from") == "agent" else "user"
        messages.append({"role": role, "content": msg["text"]})

    try:
        response = await openai_client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            max_tokens=300,
            temperature=0.8
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        logger.error(f"WhatsApp AI error: {e}")
        return None


async def analyze_guest_response(guest_name, conversation_history, current_dossier):
    """Analyze conversation to extract and update guest dossier data"""
    # Format conversation as readable text for the AI
    conv_text = ""
    for msg in conversation_history:
        sender = "CONVIDADO" if msg.get("from") == "guest" else "AGENTE"
        conv_text += f"{sender}: {msg['text']}\n"

    dossier_text = json.dumps(current_dossier, ensure_ascii=False) if current_dossier else "{}"

    analysis_prompt = f"""Voce e um analista de inteligencia de mercado pecuario. Analise CUIDADOSAMENTE a conversa abaixo com o convidado "{guest_name}" e extraia TODAS as informacoes uteis.

CONVERSA COMPLETA:
{conv_text}

DOSSIE EXISTENTE:
{dossier_text}

INSTRUCOES:
1. Leia CADA mensagem do convidado com atencao
2. Extraia informacoes EXPLICITAS (o que ele disse diretamente) e IMPLICITAS (o que se pode deduzir)
3. Se o convidado mencionou QUALQUER coisa sobre: onde mora, o que faz, quantos animais tem, que racas gosta, se ja comprou em leiloes - registre
4. Se a conversa ainda esta no inicio e poucas informacoes foram compartilhadas, registre o que for possivel e indique "indefinido" para o resto
5. NUNCA retorne null para perfil_resumo - sempre escreva pelo menos uma frase sobre o convidado baseado no que sabe ate agora
6. NUNCA retorne null para nivel_interesse - use "indefinido" se nao tiver certeza

Retorne APENAS um objeto JSON valido (sem markdown, sem ```):
{{
    "atividade_principal": "descricao ou null se nao mencionado",
    "propriedades": ["lista de fazendas/propriedades"] ,
    "rebanho_estimado": "estimativa ou null",
    "racas_interesse": ["racas mencionadas"],
    "regiao": "cidade/estado ou null",
    "participacao_leiloes_anteriores": "descricao ou null",
    "interesse_compra": "descricao do interesse ou null",
    "capacidade_investimento": "alto/medio/baixo/null",
    "perfil_resumo": "OBRIGATORIO - resumo do convidado em 1-2 frases",
    "informacoes_adicionais": "outras informacoes relevantes ou null",
    "nivel_interesse": "alto/medio/baixo/indefinido",
    "proximo_passo": "sugestao para proxima interacao"
}}"""

    try:
        response = await openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": "Voce e um analista de inteligencia de marketing. Retorne SOMENTE JSON valido, sem nenhum texto extra, sem markdown, sem blocos de codigo."},
                {"role": "user", "content": analysis_prompt}
            ],
            max_tokens=600,
            temperature=0.2
        )
        content = response.choices[0].message.content.strip()
        logger.info(f"Dossier analysis raw for {guest_name}: {content[:200]}")

        # Strip markdown code blocks if present
        if content.startswith("```"):
            content = content.split("\n", 1)[1] if "\n" in content else content[3:]
            content = content.rsplit("```", 1)[0].strip()
        # Strip leading/trailing non-JSON chars
        start = content.find("{")
        end = content.rfind("}") + 1
        if start >= 0 and end > start:
            content = content[start:end]

        result = json.loads(content)
        logger.info(f"Dossier analysis parsed for {guest_name}: {list(result.keys())}")
        return result
    except json.JSONDecodeError as e:
        logger.error(f"Dossier JSON parse error for {guest_name}: {e} | raw: {content[:300]}")
        return None
    except Exception as e:
        logger.error(f"Dossier analysis error for {guest_name}: {e}")
        return None


async def send_message_async(to_phone, message_body):
    """Send message via WhatsApp (Baileys service) or SMS (Twilio) based on config"""
    # Try WhatsApp service first (Baileys)
    if MESSAGING_CHANNEL == "whatsapp":
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                # Check connection
                status_resp = await client.get(f"{WHATSAPP_SERVICE_URL}/status")
                status = status_resp.json()
                if status.get("connected"):
                    clean_phone = to_phone.replace("+", "").replace("-", "").replace(" ", "")
                    resp = await client.post(f"{WHATSAPP_SERVICE_URL}/send", json={
                        "phone": clean_phone,
                        "message": message_body
                    })
                    result = resp.json()
                    if result.get("success"):
                        logger.info(f"WhatsApp enviado para {to_phone}: msgId={result.get('messageId')}")
                        return {"sid": result.get("messageId"), "status": "sent", "channel": "whatsapp"}
                    else:
                        logger.error(f"WhatsApp send error: {result.get('error')}")
                        return {"error": result.get("error", "Erro ao enviar"), "channel": "whatsapp"}
                else:
                    logger.warning(f"WhatsApp nao conectado (status: {status.get('status')})")
                    return {"error": "WhatsApp nao conectado. Escaneie o QR Code nas configuracoes.", "channel": "whatsapp"}
        except Exception as e:
            logger.error(f"WhatsApp service error: {e}")
            return {"error": f"Servico WhatsApp indisponivel: {str(e)}", "channel": "whatsapp"}

    # Fallback: SMS via Twilio
    if TWILIO_PHONE_NUMBER and twilio_client:
        try:
            message = twilio_client.messages.create(
                from_=TWILIO_PHONE_NUMBER,
                to=to_phone,
                body=message_body
            )
            logger.info(f"SMS sent to {to_phone}: SID={message.sid}")
            return {"sid": message.sid, "status": message.status, "channel": "sms"}
        except Exception as e:
            logger.error(f"SMS send error: {e}")
            return {"error": str(e), "channel": "sms"}

    return {"error": "Nenhum canal de mensagens configurado"}


def send_whatsapp_message(to_phone, message_body):
    """Sync wrapper for backward compatibility - used by webhook handlers"""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # We're inside an async context already, use httpx sync
            import httpx as httpx_sync
            if MESSAGING_CHANNEL == "whatsapp":
                with httpx_sync.Client(timeout=15) as client:
                    status_resp = client.get(f"{WHATSAPP_SERVICE_URL}/status")
                    status = status_resp.json()
                    if status.get("connected"):
                        clean_phone = to_phone.replace("+", "").replace("-", "").replace(" ", "")
                        resp = client.post(f"{WHATSAPP_SERVICE_URL}/send", json={
                            "phone": clean_phone,
                            "message": message_body
                        })
                        result = resp.json()
                        if result.get("success"):
                            return {"sid": result.get("messageId"), "status": "sent", "channel": "whatsapp"}
                        return {"error": result.get("error", "Erro"), "channel": "whatsapp"}
                    return {"error": "WhatsApp nao conectado", "channel": "whatsapp"}
            if TWILIO_PHONE_NUMBER and twilio_client:
                msg = twilio_client.messages.create(from_=TWILIO_PHONE_NUMBER, to=to_phone, body=message_body)
                return {"sid": msg.sid, "status": msg.status, "channel": "sms"}
            return {"error": "Nenhum canal configurado"}
    except Exception as e:
        logger.error(f"send_whatsapp_message error: {e}")
        return {"error": str(e)}


@app.get("/api/marketing/guests")
async def list_guests():
    """List all marketing guests"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT id, name, phone, status, dossier_data, whatsapp_status,
                       conversation_history, invited_at, last_interaction, created_at
                FROM marketing_guests ORDER BY created_at DESC
            """)
            guests = []
            for r in rows:
                conv_hist = json.loads(r["conversation_history"]) if r["conversation_history"] else []
                dossier = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
                guests.append({
                    "id": str(r["id"]),
                    "name": r["name"],
                    "phone": r["phone"],
                    "status": r["status"],
                    "dossier_data": dossier,
                    "whatsapp_status": r["whatsapp_status"],
                    "conversation_history": conv_hist,
                    "message_count": len(conv_hist),
                    "invited_at": r["invited_at"].isoformat() if r["invited_at"] else None,
                    "last_interaction": r["last_interaction"].isoformat() if r["last_interaction"] else None,
                })
            return {"guests": guests}
    except Exception as e:
        logger.error(f"List guests error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)



@app.post("/api/marketing/guests/reanalyze")
async def reanalyze_all_guests():
    """Re-analyze all guest dossiers using the improved AI prompt"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        results = []
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT id, name, conversation_history, dossier_data
                FROM marketing_guests
                WHERE conversation_history IS NOT NULL
            """)
            for r in rows:
                conv_hist = json.loads(r["conversation_history"]) if r["conversation_history"] else []
                guest_msgs = [m for m in conv_hist if m.get("from") == "guest"]
                if not guest_msgs:
                    results.append({"name": r["name"], "status": "skipped", "reason": "no guest messages"})
                    continue
                dossier = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
                analysis = await analyze_guest_response(r["name"], conv_hist, dossier)
                if analysis:
                    for key, value in analysis.items():
                        if value is not None and value != "null" and value != [] and value != "":
                            dossier[key] = value
                    dossier["last_analysis"] = datetime.now(timezone.utc).isoformat()
                    await conn.execute("""
                        UPDATE marketing_guests SET dossier_data = $1::jsonb WHERE id = $2
                    """, json.dumps(dossier, ensure_ascii=False), r["id"])
                    results.append({"name": r["name"], "status": "updated", "fields": [k for k, v in analysis.items() if v and v != "null"]})
                else:
                    results.append({"name": r["name"], "status": "analysis_failed"})
        return {"results": results}
    except Exception as e:
        logger.error(f"Reanalyze error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/marketing/guests")
async def create_guest(request: Request):
    """Create a new marketing guest and send initial WhatsApp invitation"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        data = await request.json()
        name = data.get("name", "").strip()
        phone = data.get("phone", "").strip()

        if not name or not phone:
            return JSONResponse({"error": "Nome e telefone sao obrigatorios"}, status_code=400)

        phone_e164 = format_phone_e164(phone)

        # Initial dossier structure
        initial_dossier = {
            "nome": name,
            "telefone": phone_e164,
            "atividade_principal": None,
            "propriedades": [],
            "rebanho_estimado": None,
            "racas_interesse": [],
            "regiao": None,
            "participacao_leiloes_anteriores": None,
            "interesse_compra": None,
            "capacidade_investimento": None,
            "perfil_resumo": None,
            "informacoes_adicionais": None,
            "nivel_interesse": "indefinido",
            "web_profile": None,
            "status_convite": "enviado",
            "created_at": datetime.now(timezone.utc).isoformat()
        }

        async with db_pool.acquire() as conn:
            # Check if phone already exists
            existing = await conn.fetchrow(
                "SELECT id, name FROM marketing_guests WHERE phone = $1", phone_e164
            )
            if existing:
                return JSONResponse(
                    {"error": f"Telefone ja cadastrado para {existing['name']}"},
                    status_code=409
                )

            row = await conn.fetchrow("""
                INSERT INTO marketing_guests (name, phone, status, dossier_data, whatsapp_status)
                VALUES ($1, $2, 'novo', $3::jsonb, 'pending')
                RETURNING id
            """, name, phone_e164, json.dumps(initial_dossier, ensure_ascii=False))

            guest_id = str(row["id"])

        # Generate personalized first message
        first_message = await generate_whatsapp_reply(
            name, phone_e164,
            [],  # empty conversation
            initial_dossier
        )
        if not first_message:
            first_message = f"Ola {name}! Aqui e o Agente 17 da RC Agropecuaria. Rodrigo Canabrava gostaria de convida-lo pessoalmente para o 17o Mega Leilao Qualidade Total, dia 20 de junho na Fazenda Villa Canabrava em Bocaiuva-MG. Sera um prazer te-lo conosco! Posso te contar mais sobre o evento?"

        # Send via WhatsApp/SMS
        send_result = await send_message_async(phone_e164, first_message)

        # Save the sent message in conversation history
        conv_entry = {
            "from": "agent",
            "text": first_message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "twilio_sid": send_result.get("sid") if send_result else None,
            "twilio_status": send_result.get("status") if send_result else "error"
        }

        whatsapp_status = "sent" if send_result and not send_result.get("error") else "error"
        status = "convidado" if whatsapp_status == "sent" else "erro_envio"

        async with db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE marketing_guests
                SET conversation_history = $1::jsonb, whatsapp_status = $2, status = $3
                WHERE id = $4::uuid
            """, json.dumps([conv_entry], ensure_ascii=False), whatsapp_status, status, guest_id)

        return {
            "id": guest_id,
            "name": name,
            "phone": phone_e164,
            "status": status,
            "whatsapp_status": whatsapp_status,
            "first_message": first_message,
            "send_result": send_result
        }
    except asyncpg.UniqueViolationError:
        return JSONResponse({"error": "Telefone ja cadastrado"}, status_code=409)
    except Exception as e:
        logger.error(f"Create guest error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/marketing/guests/{guest_id}")
async def get_guest(guest_id: str):
    """Get full guest profile with conversation history"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM marketing_guests WHERE id = $1::uuid", guest_id
            )
            if not row:
                return JSONResponse({"error": "Convidado nao encontrado"}, status_code=404)

            return {
                "id": str(row["id"]),
                "name": row["name"],
                "phone": row["phone"],
                "status": row["status"],
                "dossier_data": json.loads(row["dossier_data"]) if row["dossier_data"] else {},
                "conversation_history": json.loads(row["conversation_history"]) if row["conversation_history"] else [],
                "whatsapp_status": row["whatsapp_status"],
                "invited_at": row["invited_at"].isoformat() if row["invited_at"] else None,
                "last_interaction": row["last_interaction"].isoformat() if row["last_interaction"] else None,
            }
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.delete("/api/marketing/guests/{guest_id}")
async def delete_guest(guest_id: str):
    """Delete a marketing guest"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            await conn.execute("DELETE FROM marketing_guests WHERE id = $1::uuid", guest_id)
        return {"status": "deleted"}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/marketing/guests/{guest_id}/send")
async def send_manual_message(guest_id: str, request: Request):
    """Manually send a WhatsApp message to a guest (or let AI generate one)"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        data = await request.json()
        message_text = data.get("message", "").strip()

        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT name, phone, conversation_history, dossier_data FROM marketing_guests WHERE id = $1::uuid",
                guest_id
            )
            if not row:
                return JSONResponse({"error": "Convidado nao encontrado"}, status_code=404)

            conv_hist = json.loads(row["conversation_history"]) if row["conversation_history"] else []
            dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}

            # If no message provided, generate one with AI
            if not message_text:
                message_text = await generate_whatsapp_reply(
                    row["name"], row["phone"], conv_hist, dossier
                )
                if not message_text:
                    return JSONResponse({"error": "Falha ao gerar mensagem"}, status_code=500)

            # Send via WhatsApp/SMS
            send_result = await send_message_async(row["phone"], message_text)

            conv_entry = {
                "from": "agent",
                "text": message_text,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "twilio_sid": send_result.get("sid") if send_result else None,
                "twilio_status": send_result.get("status") if send_result else "error"
            }
            conv_hist.append(conv_entry)

            await conn.execute("""
                UPDATE marketing_guests
                SET conversation_history = $1::jsonb, last_interaction = NOW(), whatsapp_status = 'sent'
                WHERE id = $2::uuid
            """, json.dumps(conv_hist, ensure_ascii=False), guest_id)

        return {
            "message": message_text,
            "send_result": send_result,
            "conversation_length": len(conv_hist)
        }
    except Exception as e:
        logger.error(f"Send message error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/webhook/whatsapp")
async def whatsapp_webhook(request: Request):
    """Receive incoming WhatsApp messages from Twilio webhook"""
    try:
        form_data = await request.form()
        from_number = form_data.get("From", "").replace("whatsapp:", "")
        body = form_data.get("Body", "").strip()
        message_sid = form_data.get("MessageSid", "")
        profile_name = form_data.get("ProfileName", "")

        logger.info(f"WhatsApp incoming from {from_number} ({profile_name}): {body}")

        if not from_number or not body:
            return Response(content="<Response></Response>", media_type="application/xml")

        if not db_pool:
            return Response(content="<Response></Response>", media_type="application/xml")

        async with db_pool.acquire() as conn:
            # Find guest by phone number
            row = await conn.fetchrow(
                "SELECT id, name, phone, conversation_history, dossier_data, status FROM marketing_guests WHERE phone = $1",
                from_number
            )

            if not row:
                logger.warning(f"Unknown WhatsApp sender: {from_number}")
                return Response(content="<Response></Response>", media_type="application/xml")

            guest_id = str(row["id"])
            guest_name = row["name"]
            conv_hist = json.loads(row["conversation_history"]) if row["conversation_history"] else []
            dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}

            # Add incoming message to history
            conv_hist.append({
                "from": "guest",
                "text": body,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "twilio_sid": message_sid,
                "profile_name": profile_name
            })

            # Generate AI reply
            reply_text = await generate_whatsapp_reply(guest_name, from_number, conv_hist, dossier)

            if reply_text:
                # Send reply via WhatsApp/SMS
                send_result = await send_message_async(from_number, reply_text)

                conv_hist.append({
                    "from": "agent",
                    "text": reply_text,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "twilio_sid": send_result.get("sid") if send_result else None,
                    "twilio_status": send_result.get("status") if send_result else "error"
                })

            # Analyze conversation to update dossier on EVERY guest message
            guest_msgs = [m for m in conv_hist if m.get("from") == "guest"]
            logger.info(f"Guest {guest_name}: {len(guest_msgs)} msgs from guest, running analysis")
            analysis = await analyze_guest_response(guest_name, conv_hist, dossier)
            if analysis:
                for key, value in analysis.items():
                    if value is not None and value != "null" and value != [] and value != "":
                        dossier[key] = value
                dossier["last_analysis"] = datetime.now(timezone.utc).isoformat()
                logger.info(f"Dossier updated for {guest_name}: {list(k for k,v in dossier.items() if v)}")

            # Update status based on conversation progress
            new_status = row["status"]
            if len(guest_msgs) >= 1:
                new_status = "em_conversa"
            if len(guest_msgs) >= 3:
                new_status = "engajado"
            if dossier.get("nivel_interesse") == "alto":
                new_status = "qualificado"

            await conn.execute("""
                UPDATE marketing_guests
                SET conversation_history = $1::jsonb, dossier_data = $2::jsonb,
                    last_interaction = NOW(), whatsapp_status = 'active', status = $3
                WHERE id = $4::uuid
            """, json.dumps(conv_hist, ensure_ascii=False),
                json.dumps(dossier, ensure_ascii=False), new_status, guest_id)

        return Response(content="<Response></Response>", media_type="application/xml")
    except Exception as e:
        logger.error(f"WhatsApp webhook error: {e}")
        return Response(content="<Response></Response>", media_type="application/xml")


@app.post("/api/webhook/sms")
async def sms_webhook(request: Request):
    """Receive incoming SMS messages from Twilio webhook"""
    try:
        form_data = await request.form()
        from_number = form_data.get("From", "")
        body = form_data.get("Body", "").strip()
        message_sid = form_data.get("MessageSid", "")

        logger.info(f"SMS incoming from {from_number}: {body}")

        if not from_number or not body:
            return Response(content="<Response></Response>", media_type="application/xml")

        if not db_pool:
            return Response(content="<Response></Response>", media_type="application/xml")

        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, name, phone, conversation_history, dossier_data, status FROM marketing_guests WHERE phone = $1",
                from_number
            )

            if not row:
                logger.warning(f"Unknown SMS sender: {from_number}")
                return Response(content="<Response></Response>", media_type="application/xml")

            guest_id = str(row["id"])
            guest_name = row["name"]
            conv_hist = json.loads(row["conversation_history"]) if row["conversation_history"] else []
            dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}

            conv_hist.append({
                "from": "guest",
                "text": body,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "twilio_sid": message_sid,
                "channel": "sms"
            })

            reply_text = await generate_whatsapp_reply(guest_name, from_number, conv_hist, dossier)

            if reply_text:
                send_result = await send_message_async(from_number, reply_text)
                conv_hist.append({
                    "from": "agent",
                    "text": reply_text,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "twilio_sid": send_result.get("sid") if send_result else None,
                    "twilio_status": send_result.get("status") if send_result else "error",
                    "channel": "sms"
                })

            guest_msgs = [m for m in conv_hist if m.get("from") == "guest"]
            logger.info(f"SMS Guest {guest_name}: {len(guest_msgs)} msgs, running analysis")
            analysis = await analyze_guest_response(guest_name, conv_hist, dossier)
            if analysis:
                for key, value in analysis.items():
                    if value is not None and value != "null" and value != [] and value != "":
                        dossier[key] = value
                dossier["last_analysis"] = datetime.now(timezone.utc).isoformat()

            new_status = row["status"]
            if len(guest_msgs) >= 1:
                new_status = "em_conversa"
            if len(guest_msgs) >= 3:
                new_status = "engajado"
            if dossier.get("nivel_interesse") == "alto":
                new_status = "qualificado"

            await conn.execute("""
                UPDATE marketing_guests
                SET conversation_history = $1::jsonb, dossier_data = $2::jsonb,
                    last_interaction = NOW(), whatsapp_status = 'active', status = $3
                WHERE id = $4::uuid
            """, json.dumps(conv_hist, ensure_ascii=False),
                json.dumps(dossier, ensure_ascii=False), new_status, guest_id)

        return Response(content="<Response></Response>", media_type="application/xml")
    except Exception as e:
        logger.error(f"SMS webhook error: {e}")
        return Response(content="<Response></Response>", media_type="application/xml")


@app.post("/api/marketing/guests/{guest_id}/enrich")
async def enrich_guest(guest_id: str):
    """Enrich guest profile with web search"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT name, dossier_data FROM marketing_guests WHERE id = $1::uuid", guest_id
            )
            if not row:
                return JSONResponse({"error": "Convidado nao encontrado"}, status_code=404)

            guest_name = row["name"]
            dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}

            searches = [
                f"{guest_name} pecuarista agropecuaria",
                f"{guest_name} fazenda gado MG",
                f"{guest_name} LinkedIn rural"
            ]
            props = dossier.get("propriedades", [])
            if props:
                searches.append(f"{props[0]} {guest_name}")

            all_results = []
            for query in searches:
                try:
                    results = await tavily_client.search(query=query, search_depth="basic", max_results=3)
                    for r in results.get("results", []):
                        all_results.append({
                            "title": r.get("title", ""),
                            "url": r.get("url", ""),
                            "content": r.get("content", "")[:300]
                        })
                except Exception:
                    pass

            # Deduplicate
            seen = set()
            unique = []
            for r in all_results:
                if r["url"] not in seen:
                    seen.add(r["url"])
                    unique.append(r)

            dossier["web_profile"] = {
                "results": unique[:10],
                "last_enriched": datetime.now(timezone.utc).isoformat(),
                "total_sources": len(unique)
            }

            await conn.execute("""
                UPDATE marketing_guests SET dossier_data = $1::jsonb WHERE id = $2::uuid
            """, json.dumps(dossier, ensure_ascii=False), guest_id)

        return {"status": "enriched", "results_count": len(unique)}
    except Exception as e:
        logger.error(f"Enrich guest error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


# ===== WHATSAPP SERVICE PROXY ENDPOINTS =====

@app.get("/api/whatsapp/status")
async def whatsapp_status():
    """Get WhatsApp connection status from Baileys service"""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{WHATSAPP_SERVICE_URL}/status")
            return resp.json()
    except Exception as e:
        return {"status": "service_offline", "connected": False, "error": str(e)}


@app.get("/api/whatsapp/qr")
async def whatsapp_qr():
    """Get QR code for WhatsApp pairing"""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{WHATSAPP_SERVICE_URL}/qr")
            return resp.json()
    except Exception as e:
        return {"status": "service_offline", "qr": None, "error": str(e)}


@app.post("/api/whatsapp/reconnect")
async def whatsapp_reconnect():
    """Trigger WhatsApp reconnection"""
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.post(f"{WHATSAPP_SERVICE_URL}/reconnect")
            return resp.json()
    except Exception as e:
        return {"error": str(e)}


@app.post("/api/webhook/whatsapp-incoming")
async def whatsapp_incoming(request: Request):
    """Receive incoming WhatsApp messages from Baileys service"""
    try:
        data = await request.json()
        from_number = data.get("from", "")
        body = data.get("body", "").strip()
        push_name = data.get("pushName", "")
        message_id = data.get("messageId", "")

        logger.info(f"WhatsApp incoming from {from_number} ({push_name}): {body}")

        if not from_number or not body or not db_pool:
            return {"status": "ignored"}

        # Normalize phone: WhatsApp may strip the 9th digit for Brazilian numbers
        # DB has +5531999394759, WhatsApp sends 553199394759
        # Also handle LID (Linked ID): WhatsApp internal IDs like 180281755566083@lid
        clean_num = from_number.replace("+", "").replace("-", "").replace(" ", "").replace("@lid", "")

        # Detect if this is a LID (not a real phone number)
        is_lid = "@lid" in from_number or (len(clean_num) > 13 and not clean_num.startswith("55"))

        # Build variants: with/without +, with/without extra 9 for BR mobile
        phone_variants = [clean_num, f"+{clean_num}"]
        # If BR number (starts with 55), try adding the 9th digit
        if clean_num.startswith("55") and len(clean_num) == 12:
            # 55 + 2-digit DDD + 8-digit number -> add 9 after DDD
            ddd = clean_num[2:4]
            rest = clean_num[4:]
            phone_variants.append(f"+55{ddd}9{rest}")
            phone_variants.append(f"55{ddd}9{rest}")
        # Also try removing the 9th digit
        if clean_num.startswith("55") and len(clean_num) == 13:
            ddd = clean_num[2:4]
            rest = clean_num[5:]  # skip the 9
            phone_variants.append(f"+55{ddd}{rest}")
            phone_variants.append(f"55{ddd}{rest}")

        logger.info(f"Phone variants to search: {phone_variants} (is_lid={is_lid})")

        async with db_pool.acquire() as conn:
            row = None
            for variant in phone_variants:
                row = await conn.fetchrow(
                    "SELECT id, name, phone, conversation_history, dossier_data, status FROM marketing_guests WHERE REPLACE(phone, '+', '') = REPLACE($1, '+', '')",
                    variant
                )
                if row:
                    logger.info(f"Guest found with variant: {variant} -> {row['name']}")
                    break

            # If not found by phone and we have pushName, try matching by name
            if not row and push_name and is_lid:
                logger.info(f"Phone lookup failed for LID, trying by pushName: {push_name}")
                row = await conn.fetchrow(
                    "SELECT id, name, phone, conversation_history, dossier_data, status FROM marketing_guests WHERE LOWER(name) LIKE LOWER($1) OR LOWER(name) LIKE LOWER($2)",
                    f"%{push_name}%", f"%{push_name.split()[0]}%" if push_name else "%"
                )
                if row:
                    logger.info(f"Guest found by pushName '{push_name}' -> {row['name']}")
                    # Save LID mapping for future lookups
                    from_number_for_reply = row['phone']
                else:
                    logger.warning(f"Guest not found by pushName '{push_name}' either")

            if not row:
                logger.warning(f"Unknown WhatsApp sender: {from_number} (tried: {phone_variants})")
                return {"status": "unknown_sender"}

            guest_id = str(row["id"])
            guest_name = row["name"]
            # Use the guest's stored phone for replies (handles LID case)
            reply_phone = row["phone"]
            conv_hist = json.loads(row["conversation_history"]) if row["conversation_history"] else []
            dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}

            conv_hist.append({
                "from": "guest",
                "text": body,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "message_id": message_id,
                "push_name": push_name,
                "channel": "whatsapp"
            })

            reply_text = await generate_whatsapp_reply(guest_name, reply_phone, conv_hist, dossier)

            if reply_text:
                send_result = await send_message_async(reply_phone, reply_text)
                conv_hist.append({
                    "from": "agent",
                    "text": reply_text,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "message_id": send_result.get("sid") if send_result else None,
                    "status": send_result.get("status") if send_result else "error",
                    "channel": "whatsapp"
                })

            guest_msgs = [m for m in conv_hist if m.get("from") == "guest"]
            logger.info(f"WA Guest {guest_name}: {len(guest_msgs)} msgs, running analysis")
            analysis = await analyze_guest_response(guest_name, conv_hist, dossier)
            if analysis:
                for key, value in analysis.items():
                    if value is not None and value != "null" and value != [] and value != "":
                        dossier[key] = value
                dossier["last_analysis"] = datetime.now(timezone.utc).isoformat()
                logger.info(f"WA Dossier updated for {guest_name}")

            new_status = row["status"]
            if len(guest_msgs) >= 1:
                new_status = "em_conversa"
            if len(guest_msgs) >= 3:
                new_status = "engajado"
            if dossier.get("nivel_interesse") == "alto":
                new_status = "qualificado"

            await conn.execute("""
                UPDATE marketing_guests
                SET conversation_history = $1::jsonb, dossier_data = $2::jsonb,
                    last_interaction = NOW(), whatsapp_status = 'active', status = $3
                WHERE id = $4::uuid
            """, json.dumps(conv_hist, ensure_ascii=False),
                json.dumps(dossier, ensure_ascii=False), new_status, guest_id)

        return {"status": "processed", "guest": guest_name}
    except Exception as e:
        logger.error(f"WhatsApp incoming webhook error: {e}")
        return {"status": "error", "message": str(e)}
