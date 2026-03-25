"""
Seed Buyers - Popula todos os compradores do 16o Leilao com dados estruturados
"""
import os
import json
import asyncio
import asyncpg
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.environ.get("DATABASE_URL")

BUYERS = [
    {
        "full_name": "Paulo de Tarso Pereira Davi",
        "dossier_data": {
            "identification": {
                "companies": ["Agropecuaria Itapua", "Distrinorte"],
                "farms": [],
                "location": "",
                "role": "Pecuarista / Empresario"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 2918400,
                "total_lots": 12,
                "total_animals": 930,
                "preferred_breeds": ["Nelore", "Guzonel", "Tri Cross"],
                "preferred_type": "Machos para recria/engorda",
                "lots": [
                    {"lot": 7, "qty": 100, "breed": "Nelore", "weight_kg": 200, "price_installment": 800, "total": 320000},
                    {"lot": 8, "qty": 70, "breed": "Guzonel", "weight_kg": 232, "price_installment": 870, "total": 243600},
                    {"lot": 10, "qty": 30, "breed": "Nelore", "weight_kg": 280, "price_installment": 1200, "total": 144000},
                    {"lot": 12, "qty": 100, "breed": "Nelore", "weight_kg": 208, "price_installment": 790, "total": 316000},
                    {"lot": 13, "qty": 100, "breed": "Nelore", "weight_kg": 172, "price_installment": 660, "total": 264000},
                    {"lot": 14, "qty": 100, "breed": "Tri Cross", "weight_kg": 212, "price_installment": 780, "total": 312000},
                    {"lot": 23, "qty": 100, "breed": "Guzonel", "weight_kg": 198, "price_installment": 780, "total": 312000},
                    {"lot": 32, "qty": 100, "breed": "Guzonel", "weight_kg": 183, "price_installment": 680, "total": 272000},
                    {"lot": 34, "qty": 30, "breed": "Nelore", "weight_kg": 274, "price_installment": 1040, "total": 124800},
                    {"lot": 41, "qty": 100, "breed": "Nelore", "weight_kg": 172, "price_installment": 660, "total": 264000},
                    {"lot": 42, "qty": 70, "breed": "Nelore", "weight_kg": 204, "price_installment": 810, "total": 229600},
                    {"lot": 43, "qty": 30, "breed": "Nelore", "weight_kg": 243, "price_installment": 970, "total": 116400}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Alto volume",
                "growth_trend": "Forte - maior comprador em valor nominal",
                "capacity": "Capacidade de absorver 900+ animais por leilao",
                "avg_price_per_animal": 3137,
                "notes": "Elogiou a valorizacao do Norte de Minas. Afirma que a genetica de Rodrigo Canabrava proporciona ganhos de 8 a 9 arrobas/ano vs 5-6 do gado comum."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": ["Maior comprador (valor nominal) - Premio: Mula preta 'Naomi' (filha do jumento Maab Uberabao)"],
                "memorial": "Tera placa no memorial na 17a edicao",
                "loyalty": "Alto"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Dr. Sebastiao Cleci Frauches",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": [],
                "location": "",
                "role": "Pioneiro regional / Grande pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 1947400,
                "total_lots": 11,
                "total_animals": 565,
                "preferred_breeds": ["Guzonel", "Nelore"],
                "preferred_type": "Machos de alta qualidade",
                "lots": [
                    {"lot": 6, "qty": 30, "breed": "Guzonel", "weight_kg": 244, "price_installment": 920, "total": 110400},
                    {"lot": 9, "qty": 30, "breed": "Nelore", "weight_kg": 257, "price_installment": 1000, "total": 120000},
                    {"lot": 18, "qty": 30, "breed": "Guzonel", "weight_kg": 269, "price_installment": 1010, "total": 121200},
                    {"lot": 22, "qty": 100, "breed": "Guzonel", "weight_kg": 228, "price_installment": 880, "total": 352000},
                    {"lot": 24, "qty": 30, "breed": "Nelore", "weight_kg": 246, "price_installment": 980, "total": 117600},
                    {"lot": 28, "qty": 30, "breed": "Guzonel", "weight_kg": 308, "price_installment": 1210, "total": 145200},
                    {"lot": 29, "qty": 30, "breed": "Guzonel", "weight_kg": 256, "price_installment": 1000, "total": 132000},
                    {"lot": 33, "qty": 100, "breed": "Guzonel", "weight_kg": 241, "price_installment": 950, "total": 380000},
                    {"lot": 35, "qty": 30, "breed": "Nelore", "weight_kg": 263, "price_installment": 1050, "total": 126000},
                    {"lot": 45, "qty": 50, "breed": "Guzonel", "weight_kg": 251, "price_installment": 980, "total": 196000},
                    {"lot": 47, "qty": 35, "breed": "Nelore", "weight_kg": 254, "price_installment": 1050, "total": 147000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Alto volume - Premium",
                "growth_trend": "Consistente e fiel",
                "capacity": "500+ animais por leilao",
                "avg_price_per_animal": 3447,
                "notes": "Primeiro comprador na inauguracao do tatersal em 2024. Comprou o PRIMEIRO e o ULTIMO lote do 16o leilao. Representado por equipe de confianca: Juarez Flavio (52 anos de trabalho), Aristides Orlando (48 anos), Leo."
            },
            "event_engagement": {
                "editions": ["15o (inauguracao tatersal)", "16o Leilao Qualidade Total"],
                "awards": ["Placa comemorativa no memorial da Canabrava", "Pioneiro regional"],
                "memorial": "Homenageado como pioneiro - placa no memorial",
                "loyalty": "Maximo - historico e fiel"
            },
            "web_profile": None,
            "notes": ["Leonardo (Faz. Santa Angela) o definiu como figura paterna e mestre que dedica seu tempo a formacao de pessoas."]
        }
    },
    {
        "full_name": "Ademilson Rabelo",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": [],
                "location": "",
                "role": "Pecuarista visionario"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 1146400,
                "total_lots": 4,
                "total_animals": 300,
                "preferred_breeds": ["Nelore", "Guzonel"],
                "preferred_type": "Machos alto volume",
                "lots": [
                    {"lot": 5, "qty": 30, "breed": "Guzonel", "weight_kg": 261, "price_installment": 1000, "total": 120000},
                    {"lot": 36, "qty": 100, "breed": "Nelore", "weight_kg": 239, "price_installment": 1000, "total": 400000},
                    {"lot": 46, "qty": 70, "breed": "Nelore", "weight_kg": 238, "price_installment": 880, "total": 246400},
                    {"lot": 52, "qty": 100, "breed": "Nelore", "weight_kg": 0, "price_installment": 950, "total": 380000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Alto volume",
                "growth_trend": "Crescimento consistente entre edicoes",
                "capacity": "300+ animais por leilao",
                "avg_price_per_animal": 3821,
                "notes": "Maior investidor do 15o Leilao. Forte preferencia por Nelore. Disputou diversos lotes. Pecuarista visionario com visao de longo prazo."
            },
            "event_engagement": {
                "editions": ["15o Leilao (maior investidor)", "16o Leilao Qualidade Total"],
                "awards": ["Homenageado como pecuarista visionario", "Placa comemorativa no memorial"],
                "memorial": "Placa no memorial da Canabrava",
                "loyalty": "Alto - investidor consistente"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Gabriel Claudio de Sales",
        "dossier_data": {
            "identification": {
                "companies": ["G Agropecuaria", "Gessales Agropecuaria"],
                "farms": ["Fazenda Novo Horizonte"],
                "location": "",
                "role": "Pecuarista - Cruzamento Industrial"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 422800,
                "total_lots": 3,
                "total_animals": 110,
                "preferred_breeds": ["Tricross Bonsmara", "Cruz. Bonsmara"],
                "preferred_type": "Machos premium e femeas para reproducao",
                "lots": [
                    {"lot": 1, "qty": 30, "breed": "Tricross Bonsmara", "weight_kg": 307, "price_installment": 1180, "total": 141600},
                    {"lot": 3, "qty": 30, "breed": "Cruz. Bonsmara", "weight_kg": 227, "price_installment": 860, "total": 103200},
                    {"lot": 4, "qty": 50, "breed": "Tricross", "weight_kg": 276, "price_installment": 890, "total": 178000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Sofisticado - Cruzamento Industrial",
                "growth_trend": "Estavel",
                "capacity": "100+ animais",
                "avg_price_per_animal": 3844,
                "notes": "Forte interesse em Bonsmara/Tricross. Investiu em machos premium (Lote 01: 10 arrobas aos 7 meses!) e femeas para reproducao. Valoriza alto rendimento de carcaca."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": ["Comprou o lote destaque do leilao (Lote 01 - Tricross Bonsmara 307kg)"]
        }
    },
    {
        "full_name": "Hugo Andreani",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": ["Fazenda Sao Paulo"],
                "location": "",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 644000,
                "total_lots": 2,
                "total_animals": 200,
                "preferred_breeds": ["Guzonel"],
                "preferred_type": "Machos Guzonel alto volume",
                "lots": [
                    {"lot": 27, "qty": 100, "breed": "Guzonel", "weight_kg": 216, "price_installment": 800, "total": 320000},
                    {"lot": 31, "qty": 100, "breed": "Guzonel", "weight_kg": 216, "price_installment": 810, "total": 324000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Alto volume - Especialista Guzonel",
                "growth_trend": "Potencial de crescimento",
                "capacity": "200+ animais",
                "avg_price_per_animal": 3220,
                "notes": "Focado exclusivamente em Guzonel. Preferencia por lotes grandes (100 animais) de peso medio. Disputou lotes com Dr. Cleci."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Jose Ronaldo Cesar Ireno",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": [],
                "location": "Curvelo-MG",
                "role": "Pecuarista - Formacao de Plantel"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 331080,
                "total_lots": 3,
                "total_animals": 105,
                "preferred_breeds": ["Nelore"],
                "preferred_type": "Femeas para reproducao",
                "lots": [
                    {"lot": 48, "qty": 28, "breed": "Nelore", "weight_kg": 291, "price_installment": 910, "total": 101920},
                    {"lot": 56, "qty": 50, "breed": "Nelore", "weight_kg": 254, "price_installment": 730, "total": 146000},
                    {"lot": 57, "qty": 27, "breed": "Nelore", "weight_kg": 307, "price_installment": 770, "total": 83160}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Estrategico - Formacao de plantel",
                "growth_trend": "Estavel",
                "capacity": "100+ femeas",
                "avg_price_per_animal": 3153,
                "notes": "Forte interesse em femeas Nelore para reproducao. Comprador de Curvelo. Foco em formacao de plantel."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": ["Possivel parente de Afranio Cesar Ireno (tambem de Curvelo)"]
        }
    },
    {
        "full_name": "Afranio Cesar Ireno",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": [],
                "location": "Curvelo-MG",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 126000,
                "total_lots": 1,
                "total_animals": 30,
                "preferred_breeds": ["Nelore"],
                "preferred_type": "Machos",
                "lots": [
                    {"lot": 38, "qty": 30, "breed": "Nelore", "weight_kg": 247, "price_installment": 1050, "total": 126000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Medio - Seletivo",
                "growth_trend": "Ativo disputador",
                "capacity": "30-50 animais",
                "avg_price_per_animal": 4200,
                "notes": "Disputa lotes de alta qualidade. Disputou Lote 24 (penultimo lance) e Lote 28 ate R$ 1.200 (perdeu para Dr. Cleci)."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": ["Possivel parente de Jose Ronaldo Cesar Ireno"]
        }
    },
    {
        "full_name": "Diego Mauricio Menezes Benine",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": ["Fazenda Santa Cecilia"],
                "location": "Carneirinhos-MG",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 309200,
                "total_lots": 2,
                "total_animals": 80,
                "preferred_breeds": ["Cruz. Bonsmara", "Tri Cross"],
                "preferred_type": "Cruzamento industrial",
                "lots": [
                    {"lot": 2, "qty": 30, "breed": "Cruz. Bonsmara", "weight_kg": 236, "price_installment": 960, "total": 115200},
                    {"lot": 15, "qty": 50, "breed": "Tri Cross", "weight_kg": 265, "price_installment": 960, "total": 194000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Especialista Cruzamento Industrial",
                "growth_trend": "Estavel",
                "capacity": "80+ animais",
                "avg_price_per_animal": 3865,
                "notes": "Interesse exclusivo em cruzamento industrial (Bonsmara/Tri Cross)."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Warley Vianey Gomes Maia",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": ["Fazenda Aroeira"],
                "location": "Curvelo-MG",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 177600,
                "total_lots": 1,
                "total_animals": 30,
                "preferred_breeds": ["Nelore"],
                "preferred_type": "Femeas prenhas premium",
                "lots": [
                    {"lot": 50, "qty": 30, "breed": "Nelore prenhas", "weight_kg": 397, "price_installment": 1480, "total": 177600}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Premium - Reprodutoras",
                "growth_trend": "Seletivo",
                "capacity": "30 animais (foco em qualidade)",
                "avg_price_per_animal": 5920,
                "notes": "Comprou o UNICO lote de novilhas prenhas do leilao. Investimento premium em femeas com prenhezes confirmadas de Nelore PO (100-200 dias)."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Rogerio Goncalves de Queiroz",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": ["Fazenda Baixa Verde"],
                "location": "Francisco Sa-MG",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 435200,
                "total_lots": 2,
                "total_animals": 130,
                "preferred_breeds": ["Guzonel"],
                "preferred_type": "Machos Guzonel",
                "lots": [
                    {"lot": 20, "qty": 30, "breed": "Guzonel", "weight_kg": 252, "price_installment": 960, "total": 115200},
                    {"lot": 27, "qty": 100, "breed": "Guzonel", "weight_kg": 216, "price_installment": 800, "total": 320000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Especialista Guzonel",
                "growth_trend": "Estavel",
                "capacity": "130+ animais",
                "avg_price_per_animal": 3348,
                "notes": "Focado exclusivamente em Guzonel."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Marcelo Cunha Farah",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": ["Fazenda Vaca Preta"],
                "location": "Uberaba-MG",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 438000,
                "total_lots": 2,
                "total_animals": 150,
                "preferred_breeds": ["Tricross"],
                "preferred_type": "Femeas Tricross",
                "lots": [
                    {"lot": 4, "qty": 50, "breed": "Tricross", "weight_kg": 276, "price_installment": 890, "total": 178000},
                    {"lot": 16, "qty": 100, "breed": "Tri Cross", "weight_kg": 201, "price_installment": 650, "total": 260000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Especialista Femeas",
                "growth_trend": "Estavel",
                "capacity": "150+ femeas",
                "avg_price_per_animal": 2920,
                "notes": "Forte interesse em femeas Tricross para formacao de plantel."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Jaques Rodrigues",
        "dossier_data": {
            "identification": {
                "companies": ["Pecuaria Retiro Velho"],
                "farms": [],
                "location": "",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 584000,
                "total_lots": 2,
                "total_animals": 200,
                "preferred_breeds": ["Guzonel", "Nelore"],
                "preferred_type": "Machos alto volume",
                "lots": [
                    {"lot": 26, "qty": 100, "breed": "Guzonel", "weight_kg": 177, "price_installment": 690, "total": 276000},
                    {"lot": 44, "qty": 100, "breed": "Guzonel", "weight_kg": 204, "price_installment": 770, "total": 308000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Alto volume",
                "growth_trend": "Significativo",
                "capacity": "200+ animais",
                "avg_price_per_animal": 2920,
                "notes": "Volume significativo em Guzonel."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Junco Agropastoril",
        "dossier_data": {
            "identification": {
                "companies": ["Junco Agropastoril"],
                "farms": [],
                "location": "",
                "role": "Empresa Agropecuaria"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 568000,
                "total_lots": 2,
                "total_animals": 200,
                "preferred_breeds": ["Nelore", "Guzonel"],
                "preferred_type": "Machos alto volume",
                "lots": [
                    {"lot": 37, "qty": 100, "breed": "Nelore", "weight_kg": 191, "price_installment": 740, "total": 296000},
                    {"lot": 32, "qty": 100, "breed": "Guzonel", "weight_kg": 183, "price_installment": 680, "total": 272000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Corporativo - Alto volume",
                "growth_trend": "Estavel",
                "capacity": "200+ animais",
                "avg_price_per_animal": 2840,
                "notes": "Empresa com foco em volume."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Paulo Cesar Rabelo",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": ["Fazenda Capao da Ema"],
                "location": "",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 488000,
                "total_lots": 2,
                "total_animals": 130,
                "preferred_breeds": ["Nelore"],
                "preferred_type": "Machos",
                "lots": [
                    {"lot": 6, "qty": 100, "breed": "Guzonel", "weight_kg": 244, "price_installment": 920, "total": 368000},
                    {"lot": 25, "qty": 30, "breed": "Nelore", "weight_kg": 264, "price_installment": 1000, "total": 120000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Medio-Alto volume",
                "growth_trend": "Estavel",
                "capacity": "130+ animais",
                "avg_price_per_animal": 3754,
                "notes": ""
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Pedro Salvo",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": [],
                "location": "",
                "role": "Pecuarista - 4a geracao de produtores rurais"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 81600,
                "total_lots": 1,
                "total_animals": 30,
                "preferred_breeds": ["Guzonel"],
                "preferred_type": "Femeas",
                "lots": [
                    {"lot": 21, "qty": 30, "breed": "Guzonel", "weight_kg": 186, "price_installment": 680, "total": 81600}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Familiar - Sucessao",
                "growth_trend": "Potencial de crescimento (jovem)",
                "capacity": "30 animais",
                "avg_price_per_animal": 2720,
                "notes": "Representa a 4a geracao de produtores (bisavo, avo, pai Toninho e ele)."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "Destaque: sucessao familiar",
                "loyalty": "Novo - Potencial alto (tradicao familiar)"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Joao Batista Gomes Torres",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": ["Fazenda Mata Verde"],
                "location": "Bocaiuva-MG",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 127400,
                "total_lots": 1,
                "total_animals": 35,
                "preferred_breeds": ["Nelore"],
                "preferred_type": "Femeas",
                "lots": [
                    {"lot": 55, "qty": 35, "breed": "Nelore", "weight_kg": 245, "price_installment": 900, "total": 127400}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Local - Bocaiuva",
                "growth_trend": "Estavel",
                "capacity": "35 animais",
                "avg_price_per_animal": 3640,
                "notes": ""
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Jose Geraldo de Almeida Junior",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": ["Fazenda Lagaao"],
                "location": "Bocaiuva-MG",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 260000,
                "total_lots": 1,
                "total_animals": 100,
                "preferred_breeds": ["Nelore"],
                "preferred_type": "Machos",
                "lots": [
                    {"lot": 53, "qty": 100, "breed": "Nelore", "weight_kg": 190, "price_installment": 650, "total": 260000}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Alto volume - Custo-beneficio",
                "growth_trend": "Estavel",
                "capacity": "100 animais",
                "avg_price_per_animal": 2600,
                "notes": "Foco em volume com bom custo-beneficio."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Antonio Francisco de Miranda",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": [],
                "location": "",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 118800,
                "total_lots": 1,
                "total_animals": 30,
                "preferred_breeds": ["F1 Angus"],
                "preferred_type": "Machos F1",
                "lots": [
                    {"lot": 49, "qty": 30, "breed": "F1 Angus", "weight_kg": 300, "price_installment": 990, "total": 118800}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Especialista Angus",
                "growth_trend": "Estavel",
                "capacity": "30 animais",
                "avg_price_per_animal": 3960,
                "notes": "Interesse em cruzamento Angus."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    },
    {
        "full_name": "Geraldo Jose Melo Filho",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": [],
                "location": "",
                "role": "Pecuarista / Especialista Genetico"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 69600,
                "total_lots": 1,
                "total_animals": 30,
                "preferred_breeds": ["Guzonel"],
                "preferred_type": "Femeas",
                "lots": [
                    {"lot": 19, "qty": 30, "breed": "Guzonel", "weight_kg": 158, "price_installment": 580, "total": 69600}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Tecnico/Especialista",
                "growth_trend": "Estavel",
                "capacity": "30 animais",
                "avg_price_per_animal": 2320,
                "notes": "Elogiou o cruzamento Guzonel do Dr. Rodrigo como 'o resumo do que as racas zebuinas podem produzir no Brasil'. Figura tecnica respeitada."
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": ["Citado como Dr. Geraldo Melo no contexto tecnico-genetico"]
        }
    },
    {
        "full_name": "Andre Nascimento",
        "dossier_data": {
            "identification": {
                "companies": [],
                "farms": [],
                "location": "Para de Minas-MG",
                "role": "Pecuarista"
            },
            "purchase_history": {
                "event": "16o Leilao Qualidade Total",
                "total_invested": 87600,
                "total_lots": 1,
                "total_animals": 30,
                "preferred_breeds": ["Tri Cross"],
                "preferred_type": "Femeas",
                "lots": [
                    {"lot": 17, "qty": 30, "breed": "Tri Cross", "weight_kg": 240, "price_installment": 730, "total": 87600}
                ]
            },
            "potential_analysis": {
                "buyer_type": "Medio",
                "growth_trend": "Estavel",
                "capacity": "30 animais",
                "avg_price_per_animal": 2920,
                "notes": ""
            },
            "event_engagement": {
                "editions": ["16o Leilao Qualidade Total"],
                "awards": [],
                "memorial": "",
                "loyalty": "Novo"
            },
            "web_profile": None,
            "notes": []
        }
    }
]


async def seed_buyers():
    print("Conectando ao banco de dados...")
    pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=3)

    async with pool.acquire() as conn:
        # Clear existing seeded buyers
        await conn.execute("DELETE FROM buyer_profiles")

        for buyer in BUYERS:
            await conn.execute("""
                INSERT INTO buyer_profiles (full_name, dossier_data, last_search)
                VALUES ($1, $2::jsonb, NOW())
                ON CONFLICT (full_name) DO UPDATE SET dossier_data = $2::jsonb, last_search = NOW()
            """, buyer["full_name"], json.dumps(buyer["dossier_data"]))
            total = buyer["dossier_data"]["purchase_history"]["total_invested"]
            print(f"  {buyer['full_name']} - R$ {total:,.0f}")

    await pool.close()
    print(f"\nSUCESSO! {len(BUYERS)} compradores inseridos.")


if __name__ == "__main__":
    asyncio.run(seed_buyers())
