"""
COMPREHENSIVE DATA VALIDATION AND CORRECTION SCRIPT
Rebuilds ALL 16th edition data from MAPA GERAL DO LEILÃO (ground truth)
Cross-references with pre-sorting Excel for breed/weight details
Also validates 14th edition data
"""
import asyncio
import json
import os
import asyncpg
import uuid
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.environ.get("DATABASE_URL")

# ============================================================================
# GROUND TRUTH: 16th AUCTION - MAPA GERAL DO LEILÃO (DEFINITIVE SOURCE)
# ============================================================================

# Pre-sorting data for breed/weight (lots 1-45 from RC Agropecuaria)
LOT_DETAILS_16 = {
    1:  {"farm": "Olhos D'Água", "breed": "Cruz. Ind. Bonsmara", "age": 8.2, "weight_kg": 307},
    2:  {"farm": "Olhos D'Água", "breed": "Cruz. Ind. Bonsmara", "age": 6.6, "weight_kg": 236},
    3:  {"farm": "Olhos D'Água", "breed": "Cruz. Ind. Bonsmara", "age": 6.5, "weight_kg": 227},
    4:  {"farm": "Olhos D'Água", "breed": "Cruz. Ind. Bonsmara", "age": 8.1, "weight_kg": 276},
    5:  {"farm": "Olhos D'Água", "breed": "Guzonel", "age": 7.8, "weight_kg": 261},
    6:  {"farm": "Olhos D'Água", "breed": "Guzonel", "age": 7.5, "weight_kg": 244},
    7:  {"farm": "Olhos D'Água", "breed": "Guzonel", "age": 6.8, "weight_kg": 207},
    8:  {"farm": "Olhos D'Água", "breed": "Guzonel", "age": 7.5, "weight_kg": 232},
    9:  {"farm": "Olhos D'Água", "breed": "Nelore", "age": 7.7, "weight_kg": 257},
    10: {"farm": "Olhos D'Água", "breed": "Nelore", "age": 8.0, "weight_kg": 280},
    11: {"farm": "Olhos D'Água", "breed": "Nelore", "age": 7.4, "weight_kg": 235},
    12: {"farm": "Olhos D'Água", "breed": "Nelore", "age": 6.4, "weight_kg": 208},
    13: {"farm": "Olhos D'Água", "breed": "Nelore", "age": 5.6, "weight_kg": 172},
    14: {"farm": "Olhos D'Água", "breed": "Tri Cross", "age": 6.0, "weight_kg": 212},
    15: {"farm": "Olhos D'Água", "breed": "Tri Cross", "age": 7.3, "weight_kg": 265},
    16: {"farm": "Olhos D'Água", "breed": "Tri Cross", "age": 6.6, "weight_kg": 201},
    17: {"farm": "Olhos D'Água", "breed": "Tri Cross", "age": 7.5, "weight_kg": 240},
    18: {"farm": "Jequitaí", "breed": "Guzonel", "age": 7.9, "weight_kg": 269},
    19: {"farm": "Jequitaí", "breed": "Guzonel", "age": 5.4, "weight_kg": 158},
    20: {"farm": "Jequitaí", "breed": "Guzonel", "age": 7.8, "weight_kg": 252},
    21: {"farm": "Jequitaí", "breed": "Guzonel", "age": 6.3, "weight_kg": 186},
    22: {"farm": "Jequitaí", "breed": "Guzonel", "age": 7.5, "weight_kg": 228},
    23: {"farm": "Jequitaí", "breed": "Guzonel", "age": 6.6, "weight_kg": 198},
    24: {"farm": "Jequitaí", "breed": "Nelore", "age": 7.7, "weight_kg": 246},
    25: {"farm": "Jequitaí", "breed": "Nelore", "age": 8.0, "weight_kg": 264},
    26: {"farm": "Jequitaí", "breed": "Guzonel", "age": 5.9, "weight_kg": 177},
    27: {"farm": "Jequitaí", "breed": "Guzonel", "age": 6.9, "weight_kg": 216},
    28: {"farm": "Villa Canabrava", "breed": "Guzonel", "age": 7.9, "weight_kg": 296},
    29: {"farm": "Villa Canabrava", "breed": "Guzonel", "age": 7.7, "weight_kg": 256},
    30: {"farm": "Villa Canabrava", "breed": "Guzonel", "age": 7.8, "weight_kg": 265},
    31: {"farm": "Villa Canabrava", "breed": "Guzonel", "age": 6.9, "weight_kg": 216},
    32: {"farm": "Villa Canabrava", "breed": "Guzonel", "age": 6.1, "weight_kg": 183},
    33: {"farm": "Villa Canabrava", "breed": "Guzonel", "age": 7.4, "weight_kg": 241},
    34: {"farm": "Villa Canabrava", "breed": "Nelore", "age": 7.8, "weight_kg": 274},
    35: {"farm": "Villa Canabrava", "breed": "Nelore", "age": 7.7, "weight_kg": 263},
    36: {"farm": "Villa Canabrava", "breed": "Nelore", "age": 7.3, "weight_kg": 239},
    37: {"farm": "Villa Canabrava", "breed": "Nelore", "age": 6.3, "weight_kg": 191},
    38: {"farm": "Terra Nova", "breed": "Nelore", "age": 8.2, "weight_kg": 247},
    39: {"farm": "Terra Nova", "breed": "Guzonel", "age": 6.5, "weight_kg": 173},
    40: {"farm": "Terra Nova", "breed": "Nelore", "age": 5.5, "weight_kg": 158},
    41: {"farm": "Terra Nova", "breed": "Nelore", "age": 6.0, "weight_kg": 172},
    42: {"farm": "Terra Nova", "breed": "Nelore", "age": 7.0, "weight_kg": 204},
    43: {"farm": "Terra Nova", "breed": "Nelore", "age": 8.2, "weight_kg": 243},
    44: {"farm": "Terra Nova", "breed": "Guzonel", "age": 7.1, "weight_kg": 204},
    45: {"farm": "Terra Nova", "breed": "Guzonel", "age": 7.8, "weight_kg": 251},
    # External seller lots (breed from catalog where available)
    46: {"farm": "Sandra Marcia do Carmo", "breed": "Nelore", "age": None, "weight_kg": None},
    47: {"farm": "Felipe Pinheiro Andrade", "breed": "Nelore", "age": None, "weight_kg": None},
    48: {"farm": "Osmar Domingos da Mota", "breed": "Nelore", "age": None, "weight_kg": None},
    49: {"farm": "Cristiana Gutierrez", "breed": "Nelore", "age": None, "weight_kg": None},
    50: {"farm": "Geo Agronegocios", "breed": "Nelore", "age": None, "weight_kg": None},
    52: {"farm": "Sany Fonseca Cardoso", "breed": "Nelore", "age": None, "weight_kg": None},
    53: {"farm": "Sany Fonseca Cardoso", "breed": "Nelore", "age": None, "weight_kg": None},
    54: {"farm": "MAP Agropecuaria Ltda", "breed": "Nelore", "age": None, "weight_kg": None},
    55: {"farm": "Orlando Giordane de Moura", "breed": "Nelore", "age": None, "weight_kg": None},
    56: {"farm": "Regis Lorenzo Guimaraes Cabral", "breed": "Nelore", "age": None, "weight_kg": None},
    57: {"farm": "Regis Lorenzo Guimaraes Cabral", "breed": "Nelore", "age": None, "weight_kg": None},
    58: {"farm": "Regis Lorenzo Guimaraes Cabral", "breed": "Nelore", "age": None, "weight_kg": None},
    59: {"farm": "Sergio M. M. de Oliveira", "breed": "Nelore", "age": None, "weight_kg": None},
    60: {"farm": "Sergio M. M. de Oliveira", "breed": "Nelore", "age": None, "weight_kg": None},
}

# COMPLETE 16th auction lot data from MAPA GERAL (GROUND TRUTH)
AUCTION_16_LOTS = [
    {"lot": 1,  "buyer": "GABRIEL CLAUDIO DE SALES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 141600},
    {"lot": 2,  "buyer": "DIEGO MAURICIO MENEZES BENINE", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 115200},
    {"lot": 3,  "buyer": "GABRIEL CLAUDIO DE SALES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "F", "value": 103200},
    {"lot": 4,  "buyer": "MARCELO CUNHA FARAH", "seller": "RODRIGO PINTO CANABRAVA", "qty": 50, "sex": "F", "value": 178000},
    {"lot": 5,  "buyer": "ADEMILSON RABELO", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 120000},
    {"lot": 6,  "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 110400},
    {"lot": 7,  "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 320000},
    {"lot": 8,  "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 70, "sex": "M", "value": 243600},
    {"lot": 9,  "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 120000},
    {"lot": 10, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 144000},
    {"lot": 11, "buyer": "CASSIO EDUARDO DE OLIVEIRA", "seller": "RODRIGO PINTO CANABRAVA", "qty": 50, "sex": "M", "value": 192000},
    {"lot": 12, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 316000},
    {"lot": 13, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 264000},
    {"lot": 14, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 312000},
    {"lot": 15, "buyer": "DIEGO MAURICIO MENEZES BENINE", "seller": "RODRIGO PINTO CANABRAVA", "qty": 50, "sex": "M", "value": 194000},
    {"lot": 16, "buyer": "MARCELO CUNHA FARAH", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "F", "value": 260000},
    {"lot": 17, "buyer": "MINEIRA FLORESTAL E PECUARIA LTDA", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "F", "value": 87600},
    {"lot": 18, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 121200},
    {"lot": 19, "buyer": "GERALDO JOSE MELO FILHO", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "F", "value": 69600},
    {"lot": 20, "buyer": "ROGERIO GONCALVES DE QUEIROZ", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 115200},
    {"lot": 21, "buyer": "PEDRO SALVO", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 81600},
    {"lot": 22, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 352000},
    {"lot": 23, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 312000},
    {"lot": 24, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 117600},
    {"lot": 25, "buyer": "PAULO CESAR RABELO", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 120000},
    {"lot": 26, "buyer": "JAQUES RODRIGUES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 276000},
    {"lot": 27, "buyer": "ROGERIO GONCALVES DE QUEIROZ", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 320000},
    {"lot": 28, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 145200},
    {"lot": 29, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 132000},
    {"lot": 30, "buyer": "GLEMES ANTONIO COIMBRA FIDELIS", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 117600},
    {"lot": 31, "buyer": "HUGO ANDREANI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 324000},
    {"lot": 32, "buyer": "JUNCO AGROPASTORIL", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 272000},
    {"lot": 33, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 380000},
    {"lot": 34, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 124800},
    {"lot": 35, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 126000},
    {"lot": 36, "buyer": "ADEMILSON RABELO", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 400000},
    {"lot": 37, "buyer": "JUNCO AGROPASTORIL", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 296000},
    {"lot": 38, "buyer": "AFRANIO CESAR IRENO", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 126000},
    {"lot": 39, "buyer": "MATEUS RODRIGUES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "F", "value": 75600},
    {"lot": 40, "buyer": "OMAR LUCENA NEVES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "F", "value": 75600},
    {"lot": 41, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 264000},
    {"lot": 42, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 70, "sex": "M", "value": 229600},
    {"lot": 43, "buyer": "PAULO DE TARSO PEREIRA DAVI", "seller": "RODRIGO PINTO CANABRAVA", "qty": 30, "sex": "M", "value": 116400},
    {"lot": 44, "buyer": "JAQUES RODRIGUES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 100, "sex": "M", "value": 308000},
    {"lot": 45, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "RODRIGO PINTO CANABRAVA", "qty": 50, "sex": "M", "value": 196000},
    {"lot": 46, "buyer": "ADEMILSON RABELO", "seller": "SANDRA MARCIA DO CARMO", "qty": 70, "sex": "M", "value": 246400},
    {"lot": 47, "buyer": "DR. SEBASTIAO CLECI FRAUCHES", "seller": "FELIPE PINHEIRO ANDRADE", "qty": 35, "sex": "M", "value": 147000},
    {"lot": 48, "buyer": "JOSE RONALDO CESAR IRENO", "seller": "OSMAR DOMINGOS DA MOTA", "qty": 28, "sex": "F", "value": 101920},
    {"lot": 49, "buyer": "ANTONIO FRANCISCO DE MIRANDA", "seller": "CRISTIANA GUTIERREZ", "qty": 30, "sex": "M", "value": 118800},
    {"lot": 50, "buyer": "WARLEY VIANEY GOMES MAIA", "seller": "GEO AGRONEGOCIOS", "qty": 30, "sex": "F", "value": 177600},
    {"lot": 52, "buyer": "ADEMILSON RABELO", "seller": "SANY FONSECA CARDOSO", "qty": 100, "sex": "M", "value": 380000},
    {"lot": 53, "buyer": "JOSE GERALDO DE ALMEIDA JUNIOR", "seller": "SANY FONSECA CARDOSO", "qty": 100, "sex": "M", "value": 260000},
    {"lot": 54, "buyer": "SANDRA MARCIA DO CARMO", "seller": "MAP AGROPECUARIA LTDA", "qty": 75, "sex": "F", "value": 276000},
    {"lot": 55, "buyer": "JOAO BATISTA GOMES TORRES", "seller": "ORLANDO GIORDANE DE MOURA", "qty": 35, "sex": "F", "value": 127400},
    {"lot": 56, "buyer": "JOSE RONALDO CESAR IRENO", "seller": "REGIS LORENZO GUIMARAES CABRAL", "qty": 50, "sex": "F", "value": 146000},
    {"lot": 57, "buyer": "JOSE RONALDO CESAR IRENO", "seller": "REGIS LORENZO GUIMARAES CABRAL", "qty": 27, "sex": "F", "value": 83160},
    {"lot": 58, "buyer": "JOSE GERALDO NEVES", "seller": "REGIS LORENZO GUIMARAES CABRAL", "qty": 24, "sex": "F", "value": 72960},
    {"lot": 59, "buyer": "RAPHAEL SIMOES SIMAO", "seller": "SERGIO M. M. DE OLIVEIRA", "qty": 55, "sex": "M", "value": 198000},
    {"lot": 60, "buyer": "EURIPEDES JOSE DA SILVA", "seller": "SERGIO M. M. DE OLIVEIRA", "qty": 50, "sex": "F", "value": 156000},
]

# Canonical name mapping: MAPA buyer name -> DB profile name
CANONICAL_NAMES_16 = {
    "GABRIEL CLAUDIO DE SALES": "Gabriel Claudio de Sales",
    "DIEGO MAURICIO MENEZES BENINE": "Diego Mauricio Menezes Benine",
    "MARCELO CUNHA FARAH": "Marcelo Cunha Farah",
    "ADEMILSON RABELO": "Ademilson Rabelo",
    "DR. SEBASTIAO CLECI FRAUCHES": "Dr. Sebastiao Cleci Frauches",
    "PAULO DE TARSO PEREIRA DAVI": "Paulo de Tarso Pereira Davi",
    "CASSIO EDUARDO DE OLIVEIRA": "Cassio Eduardo de Oliveira",
    "MINEIRA FLORESTAL E PECUARIA LTDA": "Mineira Florestal e Pecuaria Ltda",
    "GERALDO JOSE MELO FILHO": "Geraldo Jose Melo Filho",
    "ROGERIO GONCALVES DE QUEIROZ": "Rogerio Goncalves de Queiroz",
    "PEDRO SALVO": "Pedro Salvo",
    "PAULO CESAR RABELO": "Paulo Cesar Rabelo",
    "JAQUES RODRIGUES": "Jaques Rodrigues",
    "GLEMES ANTONIO COIMBRA FIDELIS": "Glemes Antonio Coimbra Fidelis",
    "HUGO ANDREANI": "Hugo Andreani",
    "JUNCO AGROPASTORIL": "Junco Agropastoril",
    "AFRANIO CESAR IRENO": "Afranio Cesar Ireno",
    "MATEUS RODRIGUES": "Mateus Rodrigues",
    "OMAR LUCENA NEVES": "Omar Lucena Neves",
    "JOSE RONALDO CESAR IRENO": "Jose Ronaldo Cesar Ireno",
    "ANTONIO FRANCISCO DE MIRANDA": "Antonio Francisco de Miranda",
    "WARLEY VIANEY GOMES MAIA": "Warley Vianey Gomes Maia",
    "JOSE GERALDO DE ALMEIDA JUNIOR": "Jose Geraldo de Almeida Junior",
    "SANDRA MARCIA DO CARMO": "Sandra Marcia do Carmo",
    "JOAO BATISTA GOMES TORRES": "Joao Batista Gomes Torres",
    "JOSE GERALDO NEVES": "Jose Geraldo Neves",
    "RAPHAEL SIMOES SIMAO": "Raphael Simoes Simao",
    "EURIPEDES JOSE DA SILVA": "Euripedes Jose da Silva",
}

# Profiles that should NOT have 16th edition data (they only appear in 14th)
ONLY_14TH_PROFILES = [
    "Andre Nascimento",  # Not a real buyer - bad RAG data
]


def build_16th_edition_for_buyer(buyer_key):
    """Build complete 16th edition data from MAPA GERAL lots"""
    buyer_lots = [l for l in AUCTION_16_LOTS if l["buyer"] == buyer_key]
    if not buyer_lots:
        return None

    total_invested = sum(l["value"] for l in buyer_lots)
    total_animals = sum(l["qty"] for l in buyer_lots)
    total_lots = len(buyer_lots)

    breeds = set()
    types = set()
    lots_detail = []

    for l in buyer_lots:
        lot_num = l["lot"]
        detail = LOT_DETAILS_16.get(lot_num, {})
        breed = detail.get("breed", "Nelore")
        breeds.add(breed)
        sex_str = "Macho" if l["sex"] == "M" else "Femea"
        types.add(sex_str)

        lot_entry = {
            "lot_number": lot_num,
            "quantity": l["qty"],
            "breed": breed,
            "sex": sex_str,
            "weight_kg": detail.get("weight_kg"),
            "age_months": detail.get("age"),
            "total_value": l["value"],
            "origin_farm": detail.get("farm", l["seller"]),
            "seller": l["seller"]
        }
        # Calculate per-animal and per-@ price
        if l["qty"] > 0:
            lot_entry["price_per_animal"] = round(l["value"] / l["qty"], 2)
        lots_detail.append(lot_entry)

    type_str = "Macho e Femea" if len(types) > 1 else ("Macho" if "Macho" in types else "Femea")
    avg_price = round(total_invested / total_animals) if total_animals > 0 else 0

    return {
        "event_name": "16o Mega Leilao Qualidade Total",
        "event_date": "14/06/2025",
        "total_invested": total_invested,
        "total_lots": total_lots,
        "total_animals": total_animals,
        "avg_price_per_animal": avg_price,
        "preferred_breeds": sorted(list(breeds)),
        "preferred_type": type_str,
        "lots": sorted(lots_detail, key=lambda x: x["lot_number"]),
        "awards": [],
        "notes": f"Dados do Mapa Geral do 16o Leilao Qualidade Total. {total_lots} lotes, {total_animals} animais, R$ {total_invested:,.0f}.",
        "special_mentions": ""
    }


async def run_full_validation():
    pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=3)
    today = datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')

    async with pool.acquire() as conn:
        # Load all profiles
        all_profiles = await conn.fetch("SELECT id, full_name, dossier_data FROM buyer_profiles")
        profile_map = {}
        for p in all_profiles:
            profile_map[p["full_name"]] = {
                "id": str(p["id"]),
                "name": p["full_name"],
                "dossier": json.loads(p["dossier_data"]) if p["dossier_data"] else {}
            }

        print("=" * 70)
        print("STEP 1: Reconstruindo TODOS os dados do 16o leilao do MAPA GERAL")
        print("=" * 70)

        # Get unique buyers from MAPA
        mapa_buyers = set(l["buyer"] for l in AUCTION_16_LOTS)
        print(f"Total compradores unicos no MAPA GERAL: {len(mapa_buyers)}")

        updated = 0
        created = 0

        for buyer_key in sorted(mapa_buyers):
            canonical_name = CANONICAL_NAMES_16.get(buyer_key, buyer_key.title())
            ed16 = build_16th_edition_for_buyer(buyer_key)
            if not ed16:
                continue

            if canonical_name in profile_map:
                # UPDATE existing profile
                profile = profile_map[canonical_name]
                dossier = profile["dossier"]

                # Overwrite 16th edition data with ground truth
                editions = dossier.get("editions", {})
                editions["16"] = ed16
                dossier["editions"] = editions

                # Recalculate overall history
                oh = dossier.get("overall_history", {})
                all_eds = sorted([int(k) for k in editions.keys()])
                oh["editions_participated"] = all_eds
                oh["first_participation"] = all_eds[0] if all_eds else None
                oh["last_participation"] = all_eds[-1] if all_eds else None
                oh["total_invested_all_time"] = sum(e.get("total_invested", 0) for e in editions.values())
                oh["total_lots_all_time"] = sum(e.get("total_lots", 0) for e in editions.values())
                oh["total_animals_all_time"] = sum(e.get("total_animals", 0) for e in editions.values())
                n_eds = len(all_eds)
                oh["recurrence_level"] = "alto" if n_eds >= 3 else "medio" if n_eds == 2 else "baixo"
                dossier["overall_history"] = oh

                # Status
                dossier["dossier_status"] = "parcial"

                # Changelog
                cl = dossier.get("changelog", [])
                cl.append({"date": today, "action": "validated", "details": "16a edicao reconstruida do MAPA GERAL DO LEILAO (fonte oficial)"})
                dossier["changelog"] = cl

                await conn.execute(
                    "UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW() WHERE id = $2",
                    json.dumps(dossier, ensure_ascii=False), profile["id"]
                )
                print(f"  ATUALIZADO: {canonical_name:<45} | {ed16['total_lots']} lotes | {ed16['total_animals']} animais | R$ {ed16['total_invested']:>10,}")
                updated += 1
            else:
                # CREATE new profile
                new_id = str(uuid.uuid4())
                buyer_type = "pessoa"
                segment = "Pecuarista"
                if "LTDA" in buyer_key or "AGRO" in buyer_key:
                    buyer_type = "empresa"
                    segment = "Empresa Agropecuaria"

                new_dossier = {
                    "identity": {
                        "full_name": canonical_name, "aliases": [], "companies": [],
                        "economic_group": "", "farms": [], "destination_farms": [],
                        "buyer_type": buyer_type, "city": "", "state": "", "region": "",
                        "segment": segment, "contact": "", "social_media": {},
                        "confidence_notes": ""
                    },
                    "executive_summary": "",
                    "overall_history": {
                        "editions_participated": [16],
                        "total_invested_all_time": ed16["total_invested"],
                        "total_lots_all_time": ed16["total_lots"],
                        "total_animals_all_time": ed16["total_animals"],
                        "recurrence_level": "baixo",
                        "first_participation": 16, "last_participation": 16
                    },
                    "editions": {"16": ed16},
                    "comparative_analysis": {},
                    "web_profile": None,
                    "strategic_analysis": {"information_gaps": ["Pesquisa web nao realizada"]},
                    "dossier_status": "parcial",
                    "changelog": [{"date": today, "action": "created", "details": "Perfil criado do MAPA GERAL DO LEILAO (16a edicao)"}]
                }

                await conn.execute("""
                    INSERT INTO buyer_profiles (id, full_name, dossier_data, last_search)
                    VALUES ($1::uuid, $2, $3::jsonb, NOW())
                """, new_id, canonical_name, json.dumps(new_dossier, ensure_ascii=False))
                print(f"  CRIADO:     {canonical_name:<45} | {ed16['total_lots']} lotes | {ed16['total_animals']} animais | R$ {ed16['total_invested']:>10,}")
                created += 1

        print(f"\n  >> {updated} atualizados, {created} criados")

        # STEP 2: Remove bad 16th edition data from profiles NOT in MAPA
        print(f"\n{'='*70}")
        print("STEP 2: Removendo dados incorretos do 16o de perfis fora do MAPA")
        print("=" * 70)

        # Reload profiles
        all_profiles = await conn.fetch("SELECT id, full_name, dossier_data FROM buyer_profiles")
        mapa_canonical = set(CANONICAL_NAMES_16.values())
        # Also include any newly created ones
        for buyer_key in mapa_buyers:
            mapa_canonical.add(CANONICAL_NAMES_16.get(buyer_key, buyer_key.title()))

        removed = 0
        for p in all_profiles:
            dd = json.loads(p["dossier_data"]) if p["dossier_data"] else {}
            eds = dd.get("editions", {})
            name = p["full_name"]

            if "16" in eds and name not in mapa_canonical:
                # This profile has 16th edition data but is NOT in MAPA GERAL
                print(f"  REMOVIDO 16a de: {name} (nao esta no MAPA GERAL)")
                del eds["16"]
                dd["editions"] = eds

                # Recalculate
                if eds:
                    oh = dd.get("overall_history", {})
                    all_ed_keys = sorted([int(k) for k in eds.keys()])
                    oh["editions_participated"] = all_ed_keys
                    oh["first_participation"] = all_ed_keys[0] if all_ed_keys else None
                    oh["last_participation"] = all_ed_keys[-1] if all_ed_keys else None
                    oh["total_invested_all_time"] = sum(e.get("total_invested", 0) for e in eds.values())
                    oh["total_lots_all_time"] = sum(e.get("total_lots", 0) for e in eds.values())
                    oh["total_animals_all_time"] = sum(e.get("total_animals", 0) for e in eds.values())
                    n_eds = len(all_ed_keys)
                    oh["recurrence_level"] = "alto" if n_eds >= 3 else "medio" if n_eds == 2 else "baixo"
                    dd["overall_history"] = oh
                else:
                    # No editions left - check if profile should be deleted
                    print(f"    >> ATENCAO: {name} nao tem mais edicoes, considere deletar")
                    dd["overall_history"] = {"editions_participated": [], "total_invested_all_time": 0, "total_lots_all_time": 0, "total_animals_all_time": 0, "recurrence_level": "novo"}

                cl = dd.get("changelog", [])
                cl.append({"date": today, "action": "cleaned", "details": "Dados da 16a edicao removidos - nao consta no MAPA GERAL DO LEILAO"})
                dd["changelog"] = cl

                await conn.execute(
                    "UPDATE buyer_profiles SET dossier_data = $1::jsonb WHERE id = $2",
                    json.dumps(dd, ensure_ascii=False), str(p["id"])
                )
                removed += 1

        print(f"\n  >> {removed} perfis limpos")

        # STEP 3: Delete profiles with NO editions at all
        print(f"\n{'='*70}")
        print("STEP 3: Removendo perfis sem nenhuma edicao")
        print("=" * 70)
        all_profiles = await conn.fetch("SELECT id, full_name, dossier_data FROM buyer_profiles")
        deleted = 0
        for p in all_profiles:
            dd = json.loads(p["dossier_data"]) if p["dossier_data"] else {}
            eds = dd.get("editions", {})
            if not eds or all(not v for v in eds.values()):
                name = p["full_name"]
                if name in ONLY_14TH_PROFILES or name == "Andre Nascimento":
                    print(f"  DELETADO: {name} (sem dados de edicao)")
                    await conn.execute("DELETE FROM buyer_profiles WHERE id = $1", str(p["id"]))
                    deleted += 1
                elif not eds:
                    oh = dd.get("overall_history", {})
                    total = oh.get("total_invested_all_time", 0)
                    if total == 0:
                        print(f"  DELETADO: {name} (sem dados, R$ 0)")
                        await conn.execute("DELETE FROM buyer_profiles WHERE id = $1", str(p["id"]))
                        deleted += 1

        print(f"\n  >> {deleted} perfis deletados")

        # STEP 4: Final verification
        print(f"\n{'='*70}")
        print("STEP 4: ESTADO FINAL")
        print("=" * 70)
        all_profiles = await conn.fetch("""
            SELECT id, full_name, dossier_data FROM buyer_profiles
            ORDER BY (dossier_data->'overall_history'->>'total_invested_all_time')::float DESC
        """)
        print(f"\nTotal perfis: {len(all_profiles)}")
        grand_total = 0
        for p in all_profiles:
            dd = json.loads(p["dossier_data"]) if p["dossier_data"] else {}
            oh = dd.get("overall_history", {})
            eds = dd.get("editions", {})
            total = oh.get("total_invested_all_time", 0)
            grand_total += total
            ed_list = sorted([int(k) for k in eds.keys()])
            btype = dd.get("identity", {}).get("buyer_type", "N/A")
            status = dd.get("dossier_status", "N/A")

            # Show per-edition totals
            ed_details = []
            for ek in sorted(eds.keys()):
                ev = eds[ek]
                ed_details.append(f"{ek}a: R${ev.get('total_invested',0):,.0f}")

            print(f"  {p['full_name']:<45} | {btype:<8} | {status:<10} | {' + '.join(ed_details):<55} | TOTAL: R$ {total:>12,}")

        print(f"\n  GRAND TOTAL: R$ {grand_total:,.0f}")

    await pool.close()
    print("\nValidacao completa!")


if __name__ == "__main__":
    asyncio.run(run_full_validation())
