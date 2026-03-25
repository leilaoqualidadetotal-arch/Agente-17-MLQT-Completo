"""
Seed Memory Script - 16o Leilao Qualidade Total
Carrega toda a inteligencia do 16o leilao na memoria do Agente 17
"""
import os
import json
import asyncio
import asyncpg
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

openai_client = AsyncOpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
DATABASE_URL = os.environ.get("DATABASE_URL")

MEMORIES = [
    # ===== EVENT OVERVIEW =====
    {
        "content": """VISAO GERAL - 16o LEILAO QUALIDADE TOTAL
Evento: 16a Edicao do Leilao Qualidade Total - Rodrigo Canabrava e Convidados
Data: 14 de junho de 2025 (Sabado)
Local: Fazenda Villa Canabrava, Tattersal Dr. Dalton Canabrava, Bocaiuva-MG (antes Engenheiro Navarro-MG)
Animais ofertados: 3.339 animais divididos em 59 lotes (2.690 machos + 649 femeas)
Racas: Nelore, Guzonel (Guzera x Nelore), Cruz. Ind. Bonsmara, Tri Cross, F1 Angus
Leiloeiro: Claudio Gasperini (Sindicato Nacional dos Leiloeiros Rurais)
Empresa Leiloeira: Berrante Leiloes (Rogerio e Edesio)
Transmissao: Boi Virtual, Lance Rural, YouTube
Resultado: 100% de liquidez - TODOS os 59 lotes vendidos (pista limpa)
Faturamento total: R$ 11.306.840,00
Tema: Integracao sistemica dos tres pilares da pecuaria moderna - Genetica, Nutricao e Manejo""",
        "category": "event_overview"
    },
    {
        "content": """CONDICOES FINANCEIRAS - 16o LEILAO QUALIDADE TOTAL
Pagamento base: Lances baseados no valor da parcela. 4 parcelas (a vista, 30, 60 e 90 dias)
Opcao 2: Prazo medio de 45 dias (vencimento unico em 29 de julho)
Opcao 3: Pagamento a vista com desconto de 3% sobre 96% do valor total
Comissao: 4% para compradores, 4% para vendedores e 3% em caso de defesa
Prazo para retirada dos animais: ate 21 de junho
Suporte logistico: Lerinho Transportes, 1000 Transportes (cargas asseguradas)
Cooperativa financeira: Sicredi (seguro especial para o evento)
NOTA: Os precos nos registros sao o VALOR DA PARCELA. Para calcular o valor total de um lote: parcela x 4 x quantidade de animais""",
        "category": "financial_info"
    },
    # ===== MARKET ANALYSIS =====
    {
        "content": """ANALISE DE MERCADO - TEORIA DA CONVERGENCIA TRIPLA (Claudio Gasperini)
O leiloeiro Claudio Gasperini apresentou a 'Teoria da Convergencia Tripla': Pela primeira vez na historia, os tres maiores produtores de carne bovina (EUA, Brasil e China) estao no mesmo ponto do ciclo pecuario - fim do ciclo de baixa e inicio da alta.
Motivo: Escassez de bezerros devido ao abate recorde de femeas nos anos anteriores.
Projecao: Arroba futura a R$ 350,00, validando os precos praticados no pregao.
Implicacao: Este e o melhor momento para investir em bezerros, pois a escassez futura elevara significativamente os precos. O 16o leilao ofereceu animais a precos que, projetados para o ciclo de alta, representam excelente custo-beneficio.""",
        "category": "market_analysis"
    },
    {
        "content": """ANALISE GENETICA - ESTRATEGIA RC AGROPECUARIA
A genetica e o insumo mais barato da producao pecuaria (Dr. Rodrigo Canabrava).
IATF (Inseminacao Artificial em Tempo Fixo):
- Doses de touros de elite como Ford Five Camparino: R$ 100,00 por dose
- Comboio da Santa Nice: R$ 70,00 por dose
- Custo irrisorio face ao incremento de peso e precocidade gerados
GUZONEL (Guzera x Nelore):
- Uso estrategico da heterose (vigor hibrido)
- Confere rusticidade e habilidade materna superior para o bioma mineiro
- Dr. Geraldo Melo elogiou: 'O cruzamento Guzonel do Dr. Rodrigo e o resumo do que as racas zebuinas podem produzir no Brasil, aliando precocidade, acabamento e peso a pasto'
BONSMARA / CRUZAMENTO INDUSTRIAL:
- Rendimento de carcaca acima de 60%
- Capacidade de terminacao rapida (abate aos 15-20 meses)
- Lote 01 com tricross Bonsmara: 307 kg aos 7 meses (10 arrobas - 'capa de revista')
EQUINOS: Coberturas do garanhao Brad Spooks J Villa (Quarto de Milha) por R$ 2.000,00 em 10 parcelas de R$ 200,00
DESTAQUE TECNICO: Lote 28 - animais ganharam 12 kg em 10 dias (de 296 para 308 kg), ganho superior a 1 kg/dia com as maes, comprovando o potencial de conversao alimentar da genetica Canabrava.""",
        "category": "genetic_insight"
    },
    # ===== BUYER PROFILES =====
    {
        "content": """PERFIL DE COMPRADOR - PAULO DE TARSO PEREIRA DAVI (Agropecuaria Itapua / Distrinorte)
Status: MAIOR COMPRADOR DO 16o LEILAO QUALIDADE TOTAL (em valores nominais)
Premio: Ganhou a mula preta 'Naomi' (filha do jumento Maab Uberabao) e tera placa no memorial na 17a edicao
Discurso: Elogiou a valorizacao do Norte de Minas, afirmando que a genetica de Rodrigo Canabrava proporciona ganhos de 8 a 9 arrobas por ano contra 5 a 6 arrobas do gado comum
COMPRAS REALIZADAS:
- Lote 07: 100 machos Nelore, 200kg, R$ 800/parcela = R$ 320.000
- Lote 08: 70 machos Guzonel, 232kg, R$ 870/parcela = R$ 243.600
- Lote 10: 30 machos Nelore, 280kg, R$ 1.200/parcela = R$ 144.000
- Lote 12: 100 machos Nelore, 208kg, R$ 790/parcela = R$ 316.000
- Lote 13: 100 machos Nelore, 172kg, R$ 660/parcela = R$ 264.000
- Lote 14: 100 machos Tri Cross, 212kg, R$ 780/parcela = R$ 312.000
- Lote 23: 100 machos Guzonel, 198kg, R$ 780/parcela = R$ 312.000
- Lote 32: 100 machos Guzonel, 183kg, R$ 680/parcela = R$ 272.000
- Lote 34: 30 machos Nelore, 274kg, R$ 1.040/parcela = R$ 124.800
- Lote 41: 100 machos Nelore, 172kg, R$ 660/parcela = R$ 264.000
- Lote 42: 70 machos Nelore, 204kg, R$ 810/parcela = R$ 229.600
- Lote 43: 30 machos Nelore, 243kg, R$ 970/parcela = R$ 116.400
PERFIL: Comprador de alto volume, foco em machos para recria/engorda. Investe pesado em genetica Nelore e cruzamentos. Acredita no potencial de valorizacao do Norte de Minas.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - DR. SEBASTIAO CLECI FRAUCHES
Status: Pioneiro regional, primeiro comprador na inauguracao do tatersal em 2024. COMPROU O PRIMEIRO E O ULTIMO LOTE DO 16o LEILAO.
Homenagem: Placa comemorativa no memorial da Canabrava. Reconhecido como grande lider e pioneiro da pecuaria no Norte de Minas.
Representantes: Juarez Flavio (52 anos de trabalho), Aristides Orlando (48 anos), Leo
Leonardo (Fazenda Santa Angela) o definiu como figura paterna e mestre que dedica seu tempo a formacao de pessoas.
COMPRAS REALIZADAS:
- Lote 09: 30 machos Nelore, 257kg, R$ 1.000/parcela = R$ 120.000
- Lote 18: 30 machos Guzonel, 269kg, R$ 1.010/parcela = R$ 121.200
- Lote 10: 30 machos Nelore, 280kg, R$ 1.200/parcela (disputou)
- Lote 22: 100 machos Guzonel, 228kg, R$ 880/parcela = R$ 352.000
- Lote 24: 30 machos Nelore, 246kg, R$ 980/parcela = R$ 117.600
- Lote 28: 30 machos Guzonel, 308kg dia, R$ 1.210/parcela = R$ 145.200
- Lote 29: 30 machos Guzonel, 256kg, R$ 1.000/parcela = R$ 132.000
- Lote 33: 100 machos Guzonel, 241kg, R$ 950/parcela = R$ 380.000
- Lote 35: 30 machos Nelore, 263kg, R$ 1.050/parcela = R$ 126.000
- Lote 45: 50 machos Guzonel, 251kg, R$ 980/parcela = R$ 196.000 (ULTIMO LOTE)
- Lote 47: 35 machos Nelore (Colonial Agrop.), 254kg, R$ 1.050/parcela = R$ 147.000
- Lote 06: 30 machos Guzonel, 244kg = R$ 110.400
PERFIL: Grande pecuarista historico, foco em machos de qualidade. Forte interesse em Guzonel e Nelore premium. Representado por equipe de confianca (Juarez, Orlando, Leo). Comprador consistente e fiel ao evento.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - ADEMILSON RABELO
Status: Homenageado como pecuarista visionario e maior investidor do 15o Leilao
Placa comemorativa no memorial da Canabrava
COMPRAS REALIZADAS:
- Lote 36: 100 machos Nelore, 239kg, R$ 1.000/parcela = R$ 400.000
- Lote 05: 30 machos Guzonel, 261kg, R$ 1.000/parcela = R$ 120.000
- Lote 46: 70 machos Nelore (Carmo Agrop.), 238kg, R$ 880/parcela = R$ 246.400
- Lote 52: 100 machos Nelore (Jose Nilson), R$ 950/parcela = R$ 380.000
PERFIL: Comprador de alto volume, investidor consistente entre edicoes. Forte preferencia por Nelore. Disputou diversos lotes onde perdeu para outros compradores (especialmente Dr. Cleci). Pecuarista visionario com visao de longo prazo.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - GABRIEL CLAUDIO DE SALES (G Agropecuaria / Gessales Agropecuaria / Fazenda Novo Horizonte)
COMPRAS REALIZADAS:
- Lote 01: 30 machos Tricross Bonsmara, 307kg, R$ 1.180/parcela = R$ 141.600 (DESTAQUE: animais de 10 arrobas aos 7 meses!)
- Lote 04: 50 femeas Tricross, 276kg, R$ 890/parcela = R$ 178.000
- Lote 03: 30 femeas Cruz. Bonsmara, 227kg, R$ 860/parcela = R$ 103.200
PERFIL: Forte interesse em cruzamento industrial (Bonsmara/Tricross). Investiu em machos premium e femeas para reproducao. Comprador sofisticado que valoriza alto rendimento de carcaca.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - HUGO ANDREANI (Fazenda Sao Paulo)
COMPRAS REALIZADAS:
- Lote 31: 100 machos Guzonel, 216kg, R$ 810/parcela = R$ 324.000
- Lote 27: 100 machos Guzonel, 216kg, R$ 800/parcela = R$ 320.000
PERFIL: Comprador de alto volume focado em Guzonel. Disputou lotes com Dr. Cleci. Preferencia por lotes grandes (100 animais) de peso medio. Total: 200 machos Guzonel.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - JOSE RONALDO CESAR IRENO (Curvelo)
COMPRAS REALIZADAS:
- Lote 48: 28 femeas Nelore (Balnagar), 291kg, R$ 910/parcela = R$ 101.920
- Lote 56: 50 femeas Nelore (Regis Cabral), 254kg, R$ 730/parcela = R$ 146.000
- Lote 57: 27 femeas Nelore (Regis Cabral), 307kg, R$ 770/parcela = R$ 83.160
PERFIL: Forte interesse em femeas para reproducao. Comprador de Curvelo. Total: 105 femeas Nelore para formacao de plantel.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - AFRANIO CESAR IRENO (Curvelo)
COMPRAS REALIZADAS:
- Lote 24: Disputou (penultimo lance)
- Lote 38: 30 machos Nelore, 247kg, R$ 1.050/parcela = R$ 126.000
- Lote 28: Disputou ate R$ 1.200 (perdeu para Dr. Cleci)
PERFIL: Comprador ativo de Curvelo. Disputa lotes de alta qualidade. Possivel parente de Jose Ronaldo Cesar Ireno.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - DIEGO MAURICIO MENEZES BENINE (Fazenda Santa Cecilia, Carneirinhos-MG)
COMPRAS REALIZADAS:
- Lote 02: 30 machos Cruz. Bonsmara, 236kg, R$ 960/parcela = R$ 115.200
- Lote 15: 50 machos Tri Cross, 265kg, R$ 960/parcela = R$ 194.000
PERFIL: Interesse em cruzamento industrial (Bonsmara/Tri Cross). Fazenda em Carneirinhos-MG.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - WARLEY VIANEY GOMES MAIA (Fazenda Aroeira, Curvelo)
COMPRAS REALIZADAS:
- Lote 50 (GEL Agronegocios): 30 novilhas Nelore prenhas, 397kg, R$ 1.480/parcela = R$ 177.600
PERFIL: Comprador do unico lote de novilhas prenhas do leilao. Investimento em femeas de alta qualidade com prenhezes confirmadas de Nelore PO (100 a 200 dias de gestacao). Fazenda Aroeira em Curvelo.""",
        "category": "buyer_profile"
    },
    {
        "content": """PERFIL DE COMPRADOR - ROGERIO GONCALVES DE QUEIROZ (Fazenda Baixa Verde, Francisco Sa)
COMPRAS REALIZADAS:
- Lote 20: 30 machos Guzonel, 252kg, R$ 960/parcela = R$ 115.200
- Lote 27: 100 machos Guzonel, 216kg, R$ 800/parcela = R$ 320.000
PERFIL: Comprador de Guzonel. Fazenda Baixa Verde em Francisco Sa-MG. Total: 130 machos.""",
        "category": "buyer_profile"
    },
    {
        "content": """OUTROS COMPRADORES IMPORTANTES - 16o LEILAO:
- Junco Agropastoril: Lote 37 (100 Nelore 191kg R$740) + Lote 32 (100 Guzonel 183kg R$680) = R$ 568.000
- Marcelo Cunha Farah (Faz. Vaca Preta, Uberaba): Lote 04 (50 femeas R$178.000) + Lote 16 (100 femeas R$260.000) = R$ 438.000
- Grupo Friza: Lote 59 (55 machos Guzonel 230kg R$900) = R$ 198.000
- Paulo Cesar Rabelo (Faz. Capao da Ema): Lote 06 (100 machos 244kg R$920) + Lote 25 (30 machos R$1.000) = ~R$ 488.000
- Pedro Salvo (4a geracao de produtores rurais): Lote 21 (30 bezerras Guzonel R$680) = R$ 81.600
- Mateus Rodrigues (Faz. MR Campo Limpo, Bocaiuva): Lote 39 (30 bezerras Guzonel 173kg R$630) = R$ 75.600
- Omar Lucena (Eng. Navarro): Lote 40 (30 bezerras Guzonel R$630) = R$ 75.600
- Joao Batista Gomes Torres (Faz. Mata Verde, Bocaiuva): Lote 55 (35 bezerras Nelore R$900) = R$ 127.400
- Andre Nascimento (Para de Minas): Lote 17 (30 bezerras Tri Cross 240kg R$730) = R$ 87.600
- Antonio Francisco de Miranda: Lote 49 (30 machos F1 Angus ~300kg R$990) = R$ 118.800
- Fazenda Pe da Serra (Kirley): Lote 46 (70 Nelore R$880) + Lote 11 (50 Nelore R$960) = ~R$ 438.400
- Jose Geraldo de Almeida Junior (Faz. Lagaao, Bocaiuva): Lote 53 (100 Nelore 190kg R$650) = R$ 260.000
- Major (Varzea da Palma): Lote 30 (30 machos Nelore 265kg R$980) = R$ 117.600
- Dr. Jaques/Pecuaria Retiro Velho: Lote 26 (100 Guzonel 177kg R$690) + Lote 44 (100 Nelore 204kg R$770) = R$ 584.000
- Carmo Agropecuaria: Lote 54 (75 novilhas Nelore 373kg R$920) = R$ 276.000
- Fazenda Uberaba (Sr. Eurico/Jose da Silva): Lote 60 (50 bezerras Angus 220kg R$780) = R$ 156.000""",
        "category": "buyer_profile"
    },
    # ===== HOMENAGES & CEREMONIES =====
    {
        "content": """HOMENAGENS E CERIMONIAL - 16o LEILAO QUALIDADE TOTAL
ACAO SOLIDARIA: O leilao comecou com pedido de doacoes via Pix para a familia de Catia e Manuela (filha especial com sequelas neurologicas por falta de oxigenacao no parto), parentes de Carla, ex-colega falecida recentemente.
INAUGURACAO DO MEMORIAL DA CANABRAVA: Descerramento de placas comemorativas.
HOMENAGEADOS:
1. Dr. Sebastiao Cleci Frauches - Pioneiro regional, primeiro comprador na inauguracao do tatersal
2. Ademilson Rabelo - Pecuarista visionario, maior investidor do 15o leilao
DISCURSO DE LEONARDO (Fazenda Santa Angela): Destacou a longevidade das parcerias no campo. Citou os 52 anos de trabalho de Juarez Flavio e 48 anos de Aristides Orlando com o Dr. Cleci, definindo-o como figura paterna e mestre.
ANIVERSARIANTES: Domingo Sergipano e Genivaldo Ferreira Passos comemoraram aniversario durante o evento.
SUCESSAO FAMILIAR: Pedro Salvo representa a 4a geracao de produtores (bisavo, avo, pai Toninho e agora ele).""",
        "category": "ceremony"
    },
    # ===== VIP ATTENDEES =====
    {
        "content": """AUTORIDADES E CONVIDADOS VIP - 16o LEILAO QUALIDADE TOTAL
- Thales Fernandes: Secretario de Estado da Agricultura de MG
- Antonio Pitangui de Salvo: Presidente da FAEMG
- Senador Carlos Viana: Presente com sua esposa
- Cristiana Gutierres: Lideranca da ABCCH Mangalarga Marchador (tambem vendeu lote 49 com 30 F1 Angus)
- Roberto Bocaiuva: Prefeito de Engenheiro Navarro
- Paulo Roberto Nascimento: Grupo Confinamento Elite Transcape (Uberlandia), viajou de BH especialmente para prestigiar
INDUSTRIA FRIGORIFICA PRESENTE: Representantes da Minerva, Norte Carnes e Frizza, monitorando qualidade dos animais para mercado premium e exportacao.""",
        "category": "vip_attendee"
    },
    # ===== RESULTS =====
    {
        "content": """RESULTADOS FINAIS E PREMIACOES - 16o LEILAO QUALIDADE TOTAL
LIQUIDEZ: 100% - Todos os 59 lotes vendidos (pista limpa)
FATURAMENTO TOTAL: R$ 11.306.840,00
MAIOR COMPRADOR (valor nominal): Paulo de Tarso Pereira Davi (Agropecuaria Itapua/Distrinorte)
PREMIO: Mula preta 'Naomi' (exemplar de elite, filha de Maab Uberabao, linhagem de Maab Protasio e Beija-Flor MA)
RECONHECIMENTO: Nome perpetuado no memorial da fazenda na 17a edicao
DESTAQUE: Dr. Sebastiao Cleci Frauches comprou o primeiro lote (Lote 09) e o ultimo (Lote 45) do dia
CONFIRMACAO: 17a edicao para o proximo ano, consolidando a Fazenda Villa Canabrava como polo de excelencia""",
        "category": "result_award"
    },
    # ===== COMPLETE LOT RESULTS WITH VALUES =====
    {
        "content": """RESULTADOS COMPLETOS DOS LOTES - PARTE 1 (Lotes 01 a 20)
Lote 01: 30 machos Tricross Bonsmara, 307kg, R$1.180/parcela, Comprador: Gabriel Sales (Faz. Novo Horizonte), Total: R$ 141.600
Lote 02: 30 machos Cruz. Bonsmara, 236kg, R$960/parcela, Comprador: Diego Mauricio Menezes, Total: R$ 115.200
Lote 03: 30 femeas Cruz. Bonsmara, 227kg, R$860/parcela, Comprador: Gabriel Sales, Total: R$ 103.200
Lote 04: 50 femeas Tricross, 276kg, R$890/parcela, Comprador: Marcelo Cunha Farah, Total: R$ 178.000
Lote 05: 30 machos Guzonel, 261kg, R$1.000/parcela, Comprador: Ademilson Rabelo, Total: R$ 120.000
Lote 06: 30 machos Guzonel, 244kg, R$920/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 110.400
Lote 07: 100 machos Guzonel, 207kg, R$800/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 320.000
Lote 08: 70 machos Guzonel, 232kg, R$870/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 243.600
Lote 09: 30 machos Nelore, 257kg, R$1.000/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 120.000
Lote 10: 30 machos Nelore, 280kg, R$1.200/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 144.000
Lote 11: 50 machos Nelore, 235kg, R$960/parcela, Comprador: Cassio Eduardo / Faz Pe da Serra, Total: R$ 192.000
Lote 12: 100 machos Nelore, 208kg, R$790/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 316.000
Lote 13: 100 machos Nelore, 172kg, R$660/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 264.000
Lote 14: 100 machos Tri Cross, 212kg, R$780/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 312.000
Lote 15: 50 machos Tri Cross, 265kg, R$960/parcela, Comprador: Diego Mauricio Menezes, Total: R$ 194.000
Lote 16: 100 femeas Tri Cross, 201kg, R$650/parcela, Comprador: Marcelo Cunha Farah, Total: R$ 260.000
Lote 17: 30 femeas Tri Cross, 240kg, R$730/parcela, Comprador: Andre Nascimento (Para de Minas), Total: R$ 87.600
Lote 18: 30 machos Guzonel, 269kg, R$1.010/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 121.200
Lote 19: 30 femeas Guzonel, 158kg, R$580/parcela, Comprador: Geraldo Jose Melo Filho, Total: R$ 69.600
Lote 20: 30 machos Guzonel, 252kg, R$960/parcela, Comprador: Rogerio G. Queiroz (Faz. Baixa Verde), Total: R$ 115.200""",
        "category": "lot_detail"
    },
    {
        "content": """RESULTADOS COMPLETOS DOS LOTES - PARTE 2 (Lotes 21 a 40)
Lote 21: 30 femeas Guzonel, 186kg, R$680/parcela, Comprador: Pedro Salvo, Total: R$ 81.600
Lote 22: 100 machos Guzonel, 228kg, R$880/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 352.000
Lote 23: 100 machos Guzonel, 198kg, R$780/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 312.000
Lote 24: 30 machos Nelore, 246kg, R$980/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 117.600
Lote 25: 30 machos Nelore, 264kg, R$1.000/parcela, Comprador: Paulo Cesar Rabelo, Total: R$ 120.000
Lote 26: 100 machos Guzonel, 177kg, R$690/parcela, Comprador: Dr. Jaques (Retiro Velho), Total: R$ 276.000
Lote 27: 100 machos Guzonel, 216kg, R$800/parcela, Comprador: Rogerio Goncalves de Queiroz, Total: R$ 320.000
Lote 28: 30 machos Guzonel, 308kg(dia), R$1.210/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 145.200
Lote 29: 30 machos Guzonel, 256kg, R$1.000/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 132.000
Lote 30: 30 machos Guzonel, 265kg, R$980/parcela, Comprador: Major (Varzea da Palma) / Glemes Coimbra, Total: R$ 117.600
Lote 31: 100 machos Guzonel, 216kg, R$810/parcela, Comprador: Hugo Andreani (Faz. Sao Paulo), Total: R$ 324.000
Lote 32: 100 machos Guzonel, 183kg, R$680/parcela, Comprador: Paulo de Tarso (Itapua) / Junco, Total: R$ 272.000
Lote 33: 100 machos Guzonel, 241kg, R$950/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 380.000
Lote 34: 30 machos Nelore, 274kg, R$1.040/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 124.800
Lote 35: 30 machos Nelore, 263kg, R$1.050/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 126.000
Lote 36: 100 machos Nelore, 239kg, R$1.000/parcela, Comprador: Ademilson Rabelo, Total: R$ 400.000
Lote 37: 100 machos Nelore, 191kg, R$740/parcela, Comprador: Junco Agropastoril, Total: R$ 296.000
Lote 38: 30 machos Nelore, 247kg, R$1.050/parcela, Comprador: Afranio Cesar Ireno (Curvelo), Total: R$ 126.000
Lote 39: 30 femeas Guzonel, 173kg, R$630/parcela, Comprador: Mateus Rodrigues (MR Campo Limpo), Total: R$ 75.600
Lote 40: 30 femeas Guzonel, 158kg, R$630/parcela, Comprador: Omar Lucena (Eng. Navarro), Total: R$ 75.600""",
        "category": "lot_detail"
    },
    {
        "content": """RESULTADOS COMPLETOS DOS LOTES - PARTE 3 (Lotes 41 a 60)
Lote 41: 100 machos Nelore, 172kg, R$660/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 264.000
Lote 42: 70 machos Nelore, 204kg, R$810/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 229.600
Lote 43: 30 machos Nelore, 243kg, R$970/parcela, Comprador: Paulo de Tarso (Itapua), Total: R$ 116.400
Lote 44: 100 machos Guzonel, 204kg, R$770/parcela, Comprador: Jaques Rodrigues (Retiro Velho), Total: R$ 308.000
Lote 45: 50 machos Guzonel, 251kg, R$980/parcela, Comprador: Sebastiao Cleci Frauches (ULTIMO LOTE), Total: R$ 196.000
Lote 46: 70 machos Nelore (Carmo Agropecuaria), 238kg, R$880/parcela, Comprador: Ademilson Rabelo / Faz Pe da Serra, Total: R$ 246.400
Lote 47: 35 machos Nelore (Colonial Agrop.), 254kg, R$1.050/parcela, Comprador: Sebastiao Cleci Frauches, Total: R$ 147.000
Lote 48: 28 femeas Nelore (Balnagar), 291kg, R$910/parcela, Comprador: Jose Ronaldo Cesar Ireno, Total: R$ 101.920
Lote 49: 30 machos F1 Angus (Cristiana Gutierrez), ~300kg, R$990/parcela, Comprador: Antonio Francisco de Miranda, Total: R$ 118.800
Lote 50: 30 femeas Nelore prenhas (GEL Agronegocios), 397kg, R$1.480/parcela, Comprador: Warley Maia (Faz. Aroeira, Curvelo), Total: R$ 177.600 DESTAQUE: Unico lote de novilhas prenhas (prenhezes Nelore PO 100-200 dias)
Lote 52: 100 machos Nelore (Jose Nilson Rabelo), R$950/parcela, Comprador: Ademilson Rabelo, Total: R$ 380.000
Lote 53: 100 machos Nelore (Jose Nilson Rabelo), 190kg, R$650/parcela, Comprador: Jose Geraldo Almeida Jr (Faz. Lagaao), Total: R$ 260.000
Lote 54: 75 femeas Nelore (MAP Agrop.), 373kg, R$920/parcela, Comprador: Carmo Agropecuaria, Total: R$ 276.000
Lote 55: 35 femeas Nelore (Orlando Giordani), 245kg, R$900/parcela, Comprador: Joao Batista G. Torres (Faz. Mata Verde), Total: R$ 127.400
Lote 56: 50 femeas Nelore (Regis Cabral), 254kg, R$730/parcela, Comprador: Jose Ronaldo Cesar Ireno, Total: R$ 146.000
Lote 57: 27 femeas Nelore (Regis Cabral), 307kg, R$770/parcela, Comprador: Jose Ronaldo Cesar Ireno, Total: R$ 83.160
Lote 58: 24 femeas Nelore (Regis Cabral), 258kg, R$760/parcela, Comprador: Jose Geraldo Neves (Eng. Navarro), Total: R$ 72.960
Lote 59: 55 machos Guzonel (Sergio Manuel, Faz. Pau de Raio), 230kg, R$900/parcela, Comprador: Grupo Friza / Raphael Simoes, Total: R$ 198.000
Lote 60: 50 femeas 1/2 Angus (Sergio Manuel, Faz. Pau de Raio), 220kg, R$780/parcela, Comprador: Faz. Uberaba (Euripedes Jose da Silva), Total: R$ 156.000""",
        "category": "lot_detail"
    },
    # ===== CATALOG & FARM DATA =====
    {
        "content": """FAZENDAS E VENDEDORES DO 16o LEILAO - DADOS DO CATALOGO
PRINCIPAL VENDEDOR: Rodrigo Pinto Canabrava (45 lotes)
FAZENDAS RC AGROPECUARIA:
1. Fazenda Olhos D'Agua (ODSM) - Bocaiuva/MG, 29km de Engenheiro Navarro - Lotes 01-17
2. Fazenda Jequitai - Eng. Navarro/MG, 29km - Lotes 18-27
3. Fazenda Villa Canabrava - Bocaiuva/MG, 7km de Eng. Navarro - Lotes 28-37
4. Fazenda Terra Nova - Bocaiuva/MG, 25km - Lotes 38-45
CONVIDADOS:
- Carmo Agropecuaria (Sandra Marcia do Carmo) - Faz. Alvorada, BR 365 km 104, Jequitai/MG - Lote 46
- Colonial Agropecuaria (Felipe Pinheiro Andrade) - Faz. Gado Manso, Janauba/MG - Lote 47
- Osmar Domingos da Mota - Faz. Bhavnagar, Joaquim Felicio/MG - Lote 48
- Cristiana e Flavio Gutierrez - Haras Morada Nova, Inhauma/MG - Lote 49
- GEO Agronegocios (Gel) - Faz. Caraibas, Jequitai/MG - Lote 50
- Jose Nilson Rabelo (Sany Fonseca Cardoso) - Faz. Atoleiro e Pacui, Ibiai/MG (18km) - Lotes 52-53
- MAP Agropecuaria - Faz. Canivete, Felixlandia/MG - Lote 54
- Orlando Giordani de Moura - Faz. Mata Grande, Bocaiuva/MG - Lote 55
- Regis Lorenzo Guimaraes Cabral - Faz. Sape, Verdelandia/MG - Lotes 56-58
- Sergio Manoel Moreira de Oliveira - Faz. Pau de Raio, Bocaiuva/MG (15km do evento) - Lotes 59-60""",
        "category": "farm_data"
    },
    {
        "content": """PRE-APARTACAO A CAMPO - CLASSIFICACOES TECNICAS DOS LOTES
Dados da planilha de pre-apartacao revelam as classificacoes de qualidade dos lotes:
FAZENDA OLHOS D'AGUA (Lotes 01-17):
- Lote 01 (Bonsmara M): TOP MUITO PESO - Destaque absoluto
- Lote 04 (Bonsmara F): TOP PADRAO BOM
- Lote 05 (Guzonel M): TOP PADRAO
- Lote 09 (Nelore M): TOP PADRAO
- Lote 10 (Nelore M): TOP NOTA 10 - Excepcional
- Lote 11 (Nelore M): TOP PADRAO
- Lote 15 (Tri Cross M): EXCELENTE GANHO PONDERAL
- Lote 16 (Tri Cross F): BOA DE CARCACA
FAZENDA JEQUITAI (Lotes 18-27):
- Lote 18 (Guzonel M): TOP TOP - Melhor classificacao
- Lote 20 (Guzonel M): TOP SUPERIOR, PADRAO MEDIO
- Lote 27 (Guzonel M): SEM PADRAO CARCACA BOA, 3/4 NELORE
FAZENDA VILLA CANABRAVA (Lotes 28-37):
- Lote 28 (Guzonel M): LOTE PADRAO GUZONEL - Referencia
- Lote 31 (Guzonel M): LOTE BEM PADRONIZADO
- Lote 36 (Nelore M): OT PADRAO OT - Top
FAZENDA TERRA NOVA (Lotes 38-45):
- Lote 38 (Nelore M): OT LOTE PADRAO TN - Melhor da fazenda
- Lote 43 (Nelore M): OT MUITO PADRAO
- Lote 45 (Guzonel M): OT PADRAO""",
        "category": "quality_classification"
    },
    {
        "content": """ESTRATEGIA COMERCIAL DO 17o MEGA LEILAO QUALIDADE TOTAL (PROXIMO EVENTO)
Com base nos dados do 16o leilao, a inteligencia para o 17o evento:

PERFIL DOS TOP COMPRADORES A REENGAJAR:
1. Paulo de Tarso (Itapua) - R$ 3,2M+ investido - PRIORIDADE MAXIMA
2. Dr. Sebastiao Cleci Frauches - R$ 2M+ investido - HISTORICO E FIEL
3. Ademilson Rabelo - R$ 1,1M+ investido - CRESCIMENTO CONSISTENTE
4. Hugo Andreani - R$ 644K - POTENCIAL DE CRESCIMENTO
5. Jose Ronaldo Cesar Ireno - R$ 331K em femeas - FORMACAO DE PLANTEL
6. Rogerio Goncalves de Queiroz - R$ 435K em Guzonel - ESPECIALISTA
7. Jaques Rodrigues / Retiro Velho - R$ 584K - VOLUME SIGNIFICATIVO

TENDENCIAS OBSERVADAS:
- Forte demanda por machos (80% das vendas)
- Guzonel e Nelore sao os favoritos
- Cruzamento industrial (Bonsmara/Angus) atrai compradores sofisticados
- Novilhas prenhas de qualidade alcancam premios significativos
- Presenca de frigorificos (Minerva, Norte Carnes, Frizza) valida qualidade
- Compradores de Curvelo muito ativos (familia Ireno)

O 17o leilao tera 5.000 animais (vs 3.339 do 16o) - crescimento de 50% na oferta.
Data: 20 de junho de 2025 (Sabado)
Local: Fazenda Villa Canabrava + Tattersal Dr. Dalton Canabrava, Bocaiuva-MG""",
        "category": "commercial_strategy"
    }
]


async def seed_memories():
    print(f"Conectando ao banco de dados...")
    pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=3)

    async with pool.acquire() as conn:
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

    print(f"Gerando embeddings para {len(MEMORIES)} memorias...")

    # Batch embeddings (OpenAI supports batching)
    contents = [m["content"] for m in MEMORIES]

    # Process in batches of 10
    batch_size = 10
    all_embeddings = []

    for i in range(0, len(contents), batch_size):
        batch = contents[i:i+batch_size]
        print(f"  Batch {i//batch_size + 1}/{(len(contents)-1)//batch_size + 1}...")
        resp = await openai_client.embeddings.create(
            model="text-embedding-3-small",
            input=batch
        )
        for item in resp.data:
            all_embeddings.append(item.embedding)

    print(f"Inserindo {len(MEMORIES)} memorias no banco...")

    async with pool.acquire() as conn:
        # Clear old memories from seed (optional - keep if you want to accumulate)
        await conn.execute("DELETE FROM auction_memories WHERE category IN ('event_overview','financial_info','market_analysis','genetic_insight','buyer_profile','ceremony','vip_attendee','result_award','lot_detail','farm_data','quality_classification','commercial_strategy')")

        for idx, memory in enumerate(MEMORIES):
            emb = all_embeddings[idx]
            emb_str = "[" + ",".join(str(x) for x in emb) + "]"
            metadata = json.dumps({
                "source": "16o_leilao_qualidade_total",
                "type": memory["category"]
            })

            await conn.execute("""
                INSERT INTO auction_memories (content, embedding, category, metadata)
                VALUES ($1, $2::vector, $3, $4::jsonb)
            """, memory["content"], emb_str, memory["category"], metadata)

            print(f"  [{idx+1}/{len(MEMORIES)}] {memory['category']}: {memory['content'][:60]}...")

    await pool.close()
    print(f"\nSUCESSO! {len(MEMORIES)} memorias inseridas na base de dados.")
    print("O Agente 17 agora tem acesso completo ao historico do 16o leilao.")


if __name__ == "__main__":
    asyncio.run(seed_memories())
