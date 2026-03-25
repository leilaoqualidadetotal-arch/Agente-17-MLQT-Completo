"""
Comprehensive dossier cleanup and reorganization script.
Fixes: duplicates, farm-as-buyer entries, and re-populates 14th auction data.
"""
import asyncio
import json
import os
import asyncpg
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.environ.get("DATABASE_URL")

# ===== GROUND TRUTH: 14th Auction Fechamento (lot-by-lot) =====
AUCTION_14_LOTS = [
    {"lot": 1, "buyer": "FAZ. AGROPECUÁRIA MARIANA", "breed": "GUZONEL 3/4 NELORE", "sex": "M", "weight_at": 6.62, "price_at": 465, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "JEQUITAÍ"},
    {"lot": 2, "buyer": "G & O AGRONEGOCIOS", "breed": "GUZONEL", "sex": "M", "weight_at": 6.23, "price_at": 450, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "JEQUITAÍ"},
    {"lot": 3, "buyer": "DIEGO MAURICIO", "breed": "GUZONEL", "sex": "M", "weight_at": 6.44, "price_at": 480, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "JEQUITAÍ"},
    {"lot": 4, "buyer": "FELIPE RAMOS AMORIM", "breed": "GUZONEL", "sex": "M", "weight_at": 5.78, "price_at": 445, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "JEQUITAÍ"},
    {"lot": 5, "buyer": "DIEGO MAURICIO", "breed": "GUZONEL", "sex": "M", "weight_at": 7.32, "price_at": 570, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "JEQUITAÍ"},
    {"lot": 6, "buyer": "VITOR MANUEL SALVADOR", "breed": "GUZONEL", "sex": "F", "weight_at": 5.30, "price_at": 360, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "JEQUITAÍ"},
    {"lot": 7, "buyer": "DIEGO MAURICIO", "breed": "TRICROSS", "sex": "F", "weight_at": 5.89, "price_at": 305, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 8, "buyer": "DIEGO MAURICIO", "breed": "GUZONEL", "sex": "M", "weight_at": 6.95, "price_at": 500, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 9, "buyer": "ATLAS AGROPECUARIA", "breed": "GUZONEL 3/4 NELORE", "sex": "M", "weight_at": 7.00, "price_at": 480, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 10, "buyer": "DIEGO MAURICIO", "breed": "GUZONEL", "sex": "M", "weight_at": 6.19, "price_at": 460, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 11, "buyer": "FELIPE RAMOS AMORIM", "breed": "TRICROSS", "sex": "M", "weight_at": 8.16, "price_at": 580, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 12, "buyer": "DIEGO MAURICIO", "breed": "TRICROSS", "sex": "M", "weight_at": 6.53, "price_at": 500, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 13, "buyer": "PECUARIA RETIRO VELHO", "breed": "GUZONEL", "sex": "M", "weight_at": 5.57, "price_at": 425, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 14, "buyer": "FABIO DE FREITAS ANDRADE", "breed": "TRICROSS", "sex": "F", "weight_at": 7.15, "price_at": 380, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 15, "buyer": "FELIPE RAMOS AMORIM", "breed": "GUZONEL 3/4 NELORE", "sex": "M", "weight_at": 7.90, "price_at": 620, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 16, "buyer": "GENESCO APARECIDO DE OLIVEIRA", "breed": "GUZONEL 3/4 NELORE", "sex": "M", "weight_at": 6.88, "price_at": 470, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "OLHOS D'ÁGUA"},
    {"lot": 17, "buyer": "MATHEUS HENRIQUE ROCHA", "breed": "NELORE", "sex": "F", "weight_at": 5.41, "price_at": 380, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "TERRA NOVA"},
    {"lot": 18, "buyer": "HUGO ANDREANY ROCHA", "breed": "GUZONEL", "sex": "M", "weight_at": 5.94, "price_at": 455, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "TERRA NOVA"},
    {"lot": 19, "buyer": "PECUARIA RETIRO VELHO", "breed": "NELORE", "sex": "M", "weight_at": 6.22, "price_at": 445, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "TERRA NOVA"},
    {"lot": 20, "buyer": "PECUARIA RETIRO VELHO", "breed": "GUZONEL", "sex": "M", "weight_at": 5.00, "price_at": 420, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "TERRA NOVA"},
    {"lot": 21, "buyer": "LUCIANO AFONSO O. BICALHO", "breed": "NELORE", "sex": "M", "weight_at": 7.34, "price_at": 505, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "TERRA NOVA"},
    {"lot": 22, "buyer": "FABIO DE FREITAS ANDRADE", "breed": "GUZONEL", "sex": "M", "weight_at": 11.64, "price_at": 680, "qty": 75, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "VILLA CANABRAVA"},
    {"lot": 23, "buyer": "FABIO DE FREITAS ANDRADE", "breed": "GUZONEL 3/4 NELORE", "sex": "M", "weight_at": 11.16, "price_at": 630, "qty": 75, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "VILLA CANABRAVA"},
    {"lot": 24, "buyer": "DIEGO MAURICIO", "breed": "GUZONEL", "sex": "M", "weight_at": 7.23, "price_at": 515, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "VILLA CANABRAVA"},
    {"lot": 25, "buyer": "FELIPE RAMOS AMORIM", "breed": "GUZONEL", "sex": "M", "weight_at": 6.54, "price_at": 470, "qty": 70, "seller_farm": "RODRIGO CANABRAVA", "origin_farm": "VILLA CANABRAVA"},
    {"lot": 26, "buyer": "MATHEUS HENRIQUE ROCHA", "breed": "NELORE", "sex": "F", "weight_at": 11.70, "price_at": 710, "qty": 150, "seller_farm": "G & O AGRONEGOCIOS", "origin_farm": "G & O AGRONEGOCIOS"},
    {"lot": 29, "buyer": "JOÃO FABIO DIAS", "breed": "NELORE", "sex": "M", "weight_at": 6.43, "price_at": 430, "qty": 70, "seller_farm": "MARCOS PAIXÃO", "origin_farm": "MARCOS PAIXÃO"},
    {"lot": 30, "buyer": "MAURICIO TOLEDO", "breed": "NELORE", "sex": "M", "weight_at": 7.30, "price_at": 470, "qty": 70, "seller_farm": "MARCOS PAIXÃO", "origin_farm": "MARCOS PAIXÃO"},
    {"lot": 31, "buyer": "PAULO DE TARSO PEREIRA DAVID", "breed": "NELORE", "sex": "M", "weight_at": 6.67, "price_at": 460, "qty": 70, "seller_farm": "IZAIS GONÇALVES DIAS", "origin_farm": "IZAIS GONÇALVES DIAS"},
    {"lot": 32, "buyer": "ATLAS AGROPECUARIA", "breed": "NELORE", "sex": "M", "weight_at": 10.60, "price_at": 585, "qty": 70, "seller_farm": "IZAIS GONÇALVES DIAS", "origin_farm": "IZAIS GONÇALVES DIAS"},
    {"lot": 33, "buyer": "MAURICIO TOLEDO", "breed": "NELORE", "sex": "M", "weight_at": 6.87, "price_at": 445, "qty": 70, "seller_farm": "NENILDO BEZERRA GOMES", "origin_farm": "NENILDO BEZERRA GOMES"},
    {"lot": 34, "buyer": "GRISOLINO CASSIA BORGES JR", "breed": "NELORE", "sex": "M", "weight_at": 5.97, "price_at": 405, "qty": 70, "seller_farm": "FLORESTA EMPREEND.", "origin_farm": "FLORESTA EMPREEND."},
    {"lot": 35, "buyer": "GRISOLINO CASSIA BORGES JR", "breed": "NELORE", "sex": "M", "weight_at": 6.63, "price_at": 420, "qty": 70, "seller_farm": "LUIS GUILHERME N. ALVIM", "origin_farm": "LUIS GUILHERME N. ALVIM"},
    {"lot": 36, "buyer": "RODRIGO CANABRAVA", "breed": "NELORE", "sex": "F", "weight_at": 5.93, "price_at": 330, "qty": 70, "seller_farm": "LUIS GUILHERME N. ALVIM", "origin_farm": "LUIS GUILHERME N. ALVIM"},
    {"lot": 37, "buyer": "FAZ. AGROPECUÁRIA MARIANA", "breed": "NELORE", "sex": "M", "weight_at": 8.93, "price_at": 570, "qty": 70, "seller_farm": "ATLAS AGROPECUARIA", "origin_farm": "ATLAS AGROPECUARIA"},
    {"lot": 38, "buyer": "FAZ. AGROPECUÁRIA MARIANA", "breed": "NELORE", "sex": "M", "weight_at": 8.90, "price_at": 560, "qty": 70, "seller_farm": "ATLAS AGROPECUARIA", "origin_farm": "ATLAS AGROPECUARIA"},
    {"lot": 39, "buyer": "FAZ. AGROPECUÁRIA MARIANA", "breed": "NELORE", "sex": "M", "weight_at": 9.07, "price_at": 570, "qty": 70, "seller_farm": "ATLAS AGROPECUARIA", "origin_farm": "ATLAS AGROPECUARIA"},
    {"lot": 40, "buyer": "JOSE OTÁVIO DOS SANTOS", "breed": "NELORE", "sex": "M", "weight_at": 6.73, "price_at": 450, "qty": 70, "seller_farm": "ISABEL VALADARES R.", "origin_farm": "ISABEL VALADARES R."},
    {"lot": 41, "buyer": "FELIPE RAMOS AMORIM", "breed": "NELORE/GUZONEL", "sex": "M", "weight_at": 6.77, "price_at": 450, "qty": 70, "seller_farm": "SERGIO M. M. DE OLIVEIRA", "origin_farm": "SERGIO M. M. DE OLIVEIRA"},
    {"lot": 42, "buyer": "PAULO DE TARSO PEREIRA DAVID", "breed": "NELORE", "sex": "M", "weight_at": 6.93, "price_at": 460, "qty": 70, "seller_farm": "IZAIS GONÇALVES DIAS", "origin_farm": "IZAIS GONÇALVES DIAS"},
]

# Buyer totals from the Compradores PDF (ground truth)
BUYER_TOTALS_14 = {
    "DIEGO MAURICIO": 1165500,
    "FAZ. AGROPECUÁRIA MARIANA": 1012750,
    "FELIPE RAMOS AMORIM": 875250,
    "ATLAS AGROPECUARIA": 665250,
    "FABIO DE FREITAS ANDRADE": 624250,
    "PAULO DE TARSO PEREIRA DAVID": 460000,
    "PECUARIA RETIRO VELHO": 451500,
    "GRISOLINO CASSIA BORGES JR": 309750,
    "MATHEUS HENRIQUE ROCHA": 239500,
    "MAURICIO TOLEDO": 228750,
    "JOSE OTÁVIO DOS SANTOS": 202500,
    "LUCIANO AFONSO O. BICALHO": 176750,
    "RODRIGO CANABRAVA": 165000,
    "GENESCO APARECIDO DE OLIVEIRA": 164500,
    "HUGO ANDREANY ROCHA": 159250,
    "G & O AGRONEGOCIOS": 157500,
    "VITOR MANUEL SALVADOR": 126000,
    "JOÃO FABIO DIAS": 107500,
}

# IDs of profiles to DELETE (farm names that are NOT buyers)
DELETE_IDS = [
    "9d5c1d25-6acc-49cd-91cc-f9a8581e6c10",  # Villa Canabrava
    "8a86df53-e624-4e9f-9a9b-29f4bbbd348a",  # Terra Nova
    "0bf9b3c0-93d5-48bd-b0a5-51150dcdcba6",  # Olhos D'Agua
    "19d7a331-e94b-4c3d-a8c2-043cd1349b48",  # Jequitai
    "f2fc1a14-2c41-4d63-a038-1d7728919c1f",  # Fazenda Agropecuaria Mariana (duplicate of Faz.)
    "f2dacfe8-e424-4b08-b541-d9c1a4863bec",  # Paulo de Tarso Pereira David (duplicate)
    "d19d2ec0-0bcf-48d7-9903-618759323584",  # Jose Otavio dos Santos (duplicate with accent)
    "069caa1f-4724-4184-86f3-3c3d070cfdaf",  # Hugo Andreany Rocha (duplicate of Hugo Andreani)
    "4c1cad9d-b8b9-4c3d-abb3-a099a189acef",  # Pecuaria Retiro Velho (already alias of Jaques Rodrigues)
]

# Canonical name mapping for 14th auction buyers -> existing profile IDs
BUYER_TO_PROFILE = {
    "DIEGO MAURICIO": "909949a4-b0dc-4ed1-ac6d-4f49b56d9c96",  # Diego Mauricio Menezes Benine
    "FAZ. AGROPECUÁRIA MARIANA": "f059e444-333e-4c53-9585-a0e0fceaacdb",  # Faz. Agropecuaria Mariana
    "FELIPE RAMOS AMORIM": "796b8064-e5ad-4a99-aea3-e9c36f5e0442",
    "ATLAS AGROPECUARIA": "1ba96609-120a-4277-a9a4-297cb77e8967",
    "FABIO DE FREITAS ANDRADE": "a40f1b2f-81fb-42b2-87a5-362b85fa0908",
    "PAULO DE TARSO PEREIRA DAVID": "9d447fbc-2871-4776-9c9b-0d992c88b66b",  # Paulo de Tarso Pereira Davi
    "PECUARIA RETIRO VELHO": "39c42f80-b452-451d-9711-5285e93a9d46",  # Jaques Rodrigues
    "GRISOLINO CASSIA BORGES JR": "78da2a5b-8067-4afa-be1b-38494ba2069f",
    "MATHEUS HENRIQUE ROCHA": "0d9fbcfb-3342-4d39-bf13-79246027aae7",
    "MAURICIO TOLEDO": "26ab6d50-b6f3-45e1-b383-ebdd8946cb8a",
    "JOSE OTÁVIO DOS SANTOS": "c86274d9-9646-4288-9994-12e7fa82ac76",
    "LUCIANO AFONSO O. BICALHO": "911eb4c3-f71d-49fa-96aa-1210a0ff17d7",
    "RODRIGO CANABRAVA": "dd883303-778b-4dc1-ae0c-78f3e9c7c5ed",
    "GENESCO APARECIDO DE OLIVEIRA": "0b22b5ba-087d-4957-b213-b74f24f2eac6",
    "HUGO ANDREANY ROCHA": "ec637c15-ce40-484b-b7a6-6f3ab0478d12",  # Hugo Andreani
    "G & O AGRONEGOCIOS": "a57b6fab-0cfc-4dc2-8d95-011dc291dfde",
    "VITOR MANUEL SALVADOR": "d9ccda3e-f382-412e-9eab-57fee055c610",
    "JOÃO FABIO DIAS": "45cf2160-8b2e-4080-85e2-d136520220f2",
}

# Type classification for each buyer profile
BUYER_TYPE = {
    "DIEGO MAURICIO": "pessoa",
    "FAZ. AGROPECUÁRIA MARIANA": "fazenda",
    "FELIPE RAMOS AMORIM": "pessoa",
    "ATLAS AGROPECUARIA": "empresa",
    "FABIO DE FREITAS ANDRADE": "pessoa",
    "PAULO DE TARSO PEREIRA DAVID": "pessoa",
    "PECUARIA RETIRO VELHO": "empresa",
    "GRISOLINO CASSIA BORGES JR": "pessoa",
    "MATHEUS HENRIQUE ROCHA": "pessoa",
    "MAURICIO TOLEDO": "pessoa",
    "JOSE OTÁVIO DOS SANTOS": "pessoa",
    "LUCIANO AFONSO O. BICALHO": "pessoa",
    "RODRIGO CANABRAVA": "pessoa",
    "GENESCO APARECIDO DE OLIVEIRA": "pessoa",
    "HUGO ANDREANY ROCHA": "pessoa",
    "G & O AGRONEGOCIOS": "empresa",
    "VITOR MANUEL SALVADOR": "pessoa",
    "JOÃO FABIO DIAS": "pessoa",
}


def build_edition_14_data(buyer_name):
    """Build complete 14th edition data for a buyer from lot-by-lot data."""
    buyer_lots = [l for l in AUCTION_14_LOTS if l["buyer"] == buyer_name]
    if not buyer_lots:
        return None

    total_invested = BUYER_TOTALS_14.get(buyer_name, 0)
    total_lots = len(buyer_lots)
    total_animals = sum(l["qty"] for l in buyer_lots)
    breeds = list(set(l["breed"] for l in buyer_lots))
    types = list(set(l["sex"] for l in buyer_lots))
    type_str = "Macho e Femea" if len(types) > 1 else ("Macho" if "M" in types else "Femea")

    lots_detail = []
    for l in buyer_lots:
        value_total = l["price_at"] * l["qty"]
        lots_detail.append({
            "lot_number": l["lot"],
            "breed": l["breed"],
            "sex": "Macho" if l["sex"] == "M" else "Femea",
            "quantity": l["qty"],
            "weight_at": l["weight_at"],
            "price_per_at": l["price_at"],
            "total_value": value_total,
            "origin_farm": l["origin_farm"],
            "seller": l["seller_farm"]
        })

    avg_price = int(total_invested / total_animals) if total_animals > 0 else 0

    return {
        "event_name": "14o Mega Leilao Qualidade Total",
        "event_date": "2024",
        "total_invested": total_invested,
        "total_lots": total_lots,
        "total_animals": total_animals,
        "avg_price_per_animal": avg_price,
        "preferred_breeds": breeds,
        "preferred_type": type_str,
        "lots": lots_detail,
        "awards": [],
        "notes": f"Dados extraidos do Fechamento 14o Leilao Qualidade Total. {total_lots} lotes, {total_animals} animais, total R$ {total_invested:,.0f}.",
        "special_mentions": ""
    }


async def run_cleanup():
    pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=3)
    today = datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')

    async with pool.acquire() as conn:
        # STEP 1: Delete non-buyer profiles and duplicates
        print("=" * 60)
        print("STEP 1: Deletando perfis incorretos e duplicatas...")
        for del_id in DELETE_IDS:
            row = await conn.fetchrow("SELECT full_name FROM buyer_profiles WHERE id = $1", del_id)
            if row:
                await conn.execute("DELETE FROM buyer_profiles WHERE id = $1", del_id)
                print(f"  DELETADO: {row['full_name']} ({del_id})")
            else:
                print(f"  SKIP: ID {del_id} nao encontrado")

        # STEP 2: Rebuild 14th edition data for all buyers
        print("\n" + "=" * 60)
        print("STEP 2: Reconstruindo dados do 14o leilao com lotes detalhados...")

        for buyer_name, profile_id in BUYER_TO_PROFILE.items():
            row = await conn.fetchrow(
                "SELECT id, full_name, dossier_data FROM buyer_profiles WHERE id = $1", profile_id
            )
            if not row:
                print(f"  SKIP: {buyer_name} - perfil {profile_id} nao encontrado")
                continue

            dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}

            # Ensure v2 structure
            if "identity" not in dossier:
                dossier = {
                    "identity": {"full_name": row["full_name"], "aliases": [], "companies": [], "economic_group": "", "farms": [], "city": "", "state": "", "region": "", "segment": "Pecuarista", "contact": "", "social_media": {}, "confidence_notes": ""},
                    "executive_summary": "",
                    "overall_history": {"editions_participated": [], "total_invested_all_time": 0, "total_lots_all_time": 0, "total_animals_all_time": 0, "recurrence_level": "novo", "first_participation": None, "last_participation": None},
                    "editions": {},
                    "comparative_analysis": {},
                    "web_profile": None,
                    "strategic_analysis": {"information_gaps": ["Pesquisa web nao realizada"]},
                    "dossier_status": "incompleto",
                    "changelog": []
                }

            identity = dossier.get("identity", {})

            # Set buyer type in identity
            btype = BUYER_TYPE.get(buyer_name, "pessoa")
            identity["buyer_type"] = btype
            if btype == "fazenda":
                identity["segment"] = "Fazenda/Propriedade Rural"
                # Add as farm too
                farms = identity.get("farms", [])
                if buyer_name not in farms:
                    farms.append(buyer_name)
                identity["farms"] = farms
            elif btype == "empresa":
                identity["segment"] = "Empresa Agropecuaria"
                companies = identity.get("companies", [])
                if buyer_name not in companies:
                    companies.append(buyer_name)
                identity["companies"] = companies

            # Handle specific alias merges
            if buyer_name == "PAULO DE TARSO PEREIRA DAVID":
                aliases = identity.get("aliases", [])
                if "Paulo de Tarso Pereira David" not in aliases:
                    aliases.append("Paulo de Tarso Pereira David")
                identity["aliases"] = aliases
            elif buyer_name == "HUGO ANDREANY ROCHA":
                aliases = identity.get("aliases", [])
                for a in ["Hugo Andreany Rocha", "Hugo Andreani"]:
                    if a not in aliases:
                        aliases.append(a)
                identity["aliases"] = aliases
            elif buyer_name == "PECUARIA RETIRO VELHO":
                aliases = identity.get("aliases", [])
                if "Pecuaria Retiro Velho" not in aliases:
                    aliases.append("Pecuaria Retiro Velho")
                identity["aliases"] = aliases

            dossier["identity"] = identity

            # Build and set 14th edition data
            ed_14 = build_edition_14_data(buyer_name)
            if ed_14:
                editions = dossier.get("editions", {})
                editions["14"] = ed_14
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

            # Update status
            has_lots = any(e.get("lots") for e in dossier.get("editions", {}).values())
            has_invested = any(e.get("total_invested", 0) > 0 for e in dossier.get("editions", {}).values())
            has_web = dossier.get("web_profile") is not None
            if has_lots and has_web:
                dossier["dossier_status"] = "enriquecido"
            elif has_lots or has_invested:
                dossier["dossier_status"] = "parcial"

            # Add changelog entry
            changelog = dossier.get("changelog", [])
            changelog.append({
                "date": today,
                "action": "reorganized",
                "details": f"Dossie reorganizado: dados do 14o leilao reconstruidos com detalhes de lotes do Fechamento oficial"
            })
            dossier["changelog"] = changelog

            await conn.execute(
                "UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW() WHERE id = $2",
                json.dumps(dossier, ensure_ascii=False), profile_id
            )
            ed_keys = list(dossier.get("editions", {}).keys())
            total = dossier.get("overall_history", {}).get("total_invested_all_time", 0)
            print(f"  ATUALIZADO: {row['full_name']} | Edicoes: {ed_keys} | Total: R$ {total:,.0f}")

        # STEP 3: Verify final state
        print("\n" + "=" * 60)
        print("STEP 3: Estado final dos perfis...")
        rows = await conn.fetch("SELECT id, full_name, dossier_data FROM buyer_profiles ORDER BY (dossier_data->'overall_history'->>'total_invested_all_time')::float DESC")
        print(f"\nTotal perfis: {len(rows)}")
        for r in rows:
            dd = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
            eds = list(dd.get("editions", {}).keys())
            total = dd.get("overall_history", {}).get("total_invested_all_time", 0)
            status = dd.get("dossier_status", "N/A")
            btype = dd.get("identity", {}).get("buyer_type", "N/A")
            print(f"  {r['full_name']:<45} | Tipo: {btype:<10} | Eds: {eds} | R$ {total:>12,.0f} | {status}")

    await pool.close()
    print("\nLimpeza concluida com sucesso!")


if __name__ == "__main__":
    asyncio.run(run_cleanup())
