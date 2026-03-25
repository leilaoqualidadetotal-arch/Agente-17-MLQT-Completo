"""
Backend API Tests for Agente 17 MLQT - Iteration 8
Tests for database cleanup and data model updates:
- GET /api/profiles returns 34 buyer profiles (not 43)
- Each buyer profile has buyer_type field (pessoa, fazenda, or empresa)
- Profiles like 'Faz. Agropecuária Mariana' have buyer_type='fazenda'
- Profiles like 'Atlas Agropecuaria' have buyer_type='empresa'
- No duplicate profiles exist (no Villa Canabrava, Terra Nova, Olhos D'Água, Jequitaí as buyers)
- 14th edition lots have detailed data: lot_number, quantity, breed, sex, weight_at, price_per_at, total_value, origin_farm
- Diego Mauricio has 7 lots in edition 14 with R$1,165,500 total
- Faz. Agropecuária Mariana has 4 lots in edition 14 with R$1,012,750 total
- PDF export works for a profile and returns valid PDF
- Jaques Rodrigues has Pecuaria Retiro Velho as alias and edition 14 data merged
- Login works with credentials rodrigo@rcagropecuaria.com / qualidade2025
"""
import pytest
import requests
import os
import json

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
EXISTING_EMAIL = "rodrigo@rcagropecuaria.com"
EXISTING_PASSWORD = "qualidade2025"


class TestProfileCount:
    """GET /api/profiles - verify 34 profiles after cleanup"""
    
    def test_profiles_returns_34_buyers(self):
        """GET /api/profiles should return exactly 34 buyers after cleanup"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert "profiles" in data, "Missing 'profiles' key in response"
        profiles = data["profiles"]
        
        profile_count = len(profiles)
        print(f"✓ GET /api/profiles returned {profile_count} buyers")
        
        # Should be exactly 34 after cleanup
        assert profile_count == 34, f"Expected 34 profiles, got {profile_count}"


class TestBuyerTypeField:
    """Verify buyer_type field exists and has correct values"""
    
    def test_all_profiles_have_buyer_type(self):
        """Each profile should have buyer_type field in identity"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        valid_types = ["pessoa", "fazenda", "empresa"]
        profiles_with_type = 0
        
        for p in profiles:
            d = p.get("dossier_data", {})
            identity = d.get("identity", {})
            btype = identity.get("buyer_type")
            if btype:
                profiles_with_type += 1
                assert btype in valid_types, f"Invalid buyer_type '{btype}' for {p['full_name']}"
        
        print(f"✓ {profiles_with_type}/{len(profiles)} profiles have buyer_type field")
        assert profiles_with_type == len(profiles), f"Not all profiles have buyer_type"
    
    def test_mariana_has_fazenda_type(self):
        """Faz. Agropecuária Mariana should have buyer_type='fazenda'"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        mariana = None
        for p in profiles:
            if "mariana" in p["full_name"].lower():
                mariana = p
                break
        
        assert mariana is not None, "Faz. Agropecuária Mariana not found"
        
        d = mariana.get("dossier_data", {})
        identity = d.get("identity", {})
        btype = identity.get("buyer_type")
        
        print(f"✓ Found {mariana['full_name']} with buyer_type: {btype}")
        assert btype == "fazenda", f"Expected buyer_type='fazenda', got '{btype}'"
    
    def test_atlas_has_empresa_type(self):
        """Atlas Agropecuaria should have buyer_type='empresa'"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        atlas = None
        for p in profiles:
            if "atlas" in p["full_name"].lower():
                atlas = p
                break
        
        assert atlas is not None, "Atlas Agropecuaria not found"
        
        d = atlas.get("dossier_data", {})
        identity = d.get("identity", {})
        btype = identity.get("buyer_type")
        
        print(f"✓ Found {atlas['full_name']} with buyer_type: {btype}")
        assert btype == "empresa", f"Expected buyer_type='empresa', got '{btype}'"


class TestNoDuplicates:
    """Verify no duplicate profiles exist"""
    
    def test_no_farm_names_as_buyers(self):
        """Farm names (Villa Canabrava, Terra Nova, Olhos D'Água, Jequitaí) should not be buyer profiles"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        farm_names = ["villa canabrava", "terra nova", "olhos d", "jequitai", "jequitaí"]
        
        for farm in farm_names:
            matches = [p["full_name"] for p in profiles if farm in p["full_name"].lower()]
            print(f"  Checking for '{farm}': {matches if matches else 'None found'}")
            assert len(matches) == 0, f"Found farm name as buyer: {matches}"
        
        print("✓ No farm names found as buyer profiles")
    
    def test_no_duplicate_paulo_tarso(self):
        """Only one Paulo de Tarso profile should exist"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        paulo_matches = [p["full_name"] for p in profiles if "paulo" in p["full_name"].lower() and "tarso" in p["full_name"].lower()]
        
        print(f"✓ Paulo de Tarso matches: {paulo_matches}")
        assert len(paulo_matches) == 1, f"Expected 1 Paulo de Tarso, found {len(paulo_matches)}: {paulo_matches}"
    
    def test_no_duplicate_hugo(self):
        """Only one Hugo profile should exist"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        hugo_matches = [p["full_name"] for p in profiles if "hugo" in p["full_name"].lower()]
        
        print(f"✓ Hugo matches: {hugo_matches}")
        assert len(hugo_matches) == 1, f"Expected 1 Hugo, found {len(hugo_matches)}: {hugo_matches}"


class TestEdition14LotData:
    """Verify 14th edition lots have detailed data"""
    
    def test_diego_mauricio_edition14_lots(self):
        """Diego Mauricio should have 7 lots in edition 14 with R$1,165,500 total"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        diego = None
        for p in profiles:
            if "diego" in p["full_name"].lower() and "mauricio" in p["full_name"].lower():
                diego = p
                break
        
        assert diego is not None, "Diego Mauricio not found"
        
        d = diego.get("dossier_data", {})
        editions = d.get("editions", {})
        
        assert "14" in editions, "Edition 14 not found for Diego Mauricio"
        
        ed14 = editions["14"]
        lots = ed14.get("lots", [])
        total_invested = ed14.get("total_invested", 0)
        
        print(f"✓ Diego Mauricio edition 14: {len(lots)} lots, R$ {total_invested:,.0f}")
        
        assert len(lots) == 7, f"Expected 7 lots, got {len(lots)}"
        assert total_invested == 1165500, f"Expected R$ 1,165,500, got R$ {total_invested:,.0f}"
        
        # Verify lot structure
        for lot in lots:
            assert "lot_number" in lot, f"Missing lot_number in lot: {lot}"
            assert "quantity" in lot, f"Missing quantity in lot: {lot}"
            assert "breed" in lot, f"Missing breed in lot: {lot}"
            assert "origin_farm" in lot, f"Missing origin_farm in lot: {lot}"
    
    def test_mariana_edition14_lots(self):
        """Faz. Agropecuária Mariana should have 4 lots in edition 14 with R$1,012,750 total"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        mariana = None
        for p in profiles:
            if "mariana" in p["full_name"].lower():
                mariana = p
                break
        
        assert mariana is not None, "Faz. Agropecuária Mariana not found"
        
        d = mariana.get("dossier_data", {})
        editions = d.get("editions", {})
        
        assert "14" in editions, "Edition 14 not found for Mariana"
        
        ed14 = editions["14"]
        lots = ed14.get("lots", [])
        total_invested = ed14.get("total_invested", 0)
        
        print(f"✓ Mariana edition 14: {len(lots)} lots, R$ {total_invested:,.0f}")
        
        assert len(lots) == 4, f"Expected 4 lots, got {len(lots)}"
        assert total_invested == 1012750, f"Expected R$ 1,012,750, got R$ {total_invested:,.0f}"


class TestJaquesRodrigues:
    """Verify Jaques Rodrigues has Pecuaria Retiro Velho as alias"""
    
    def test_jaques_has_retiro_velho_alias(self):
        """Jaques Rodrigues should have Pecuaria Retiro Velho as alias"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        jaques = None
        for p in profiles:
            if "jaques" in p["full_name"].lower():
                jaques = p
                break
        
        assert jaques is not None, "Jaques Rodrigues not found"
        
        d = jaques.get("dossier_data", {})
        identity = d.get("identity", {})
        aliases = identity.get("aliases", [])
        
        print(f"✓ Jaques Rodrigues aliases: {aliases}")
        
        has_retiro_velho = any("retiro velho" in a.lower() for a in aliases)
        assert has_retiro_velho, f"Expected 'Pecuaria Retiro Velho' in aliases, got {aliases}"
    
    def test_jaques_has_edition14_data(self):
        """Jaques Rodrigues should have edition 14 data merged"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        jaques = None
        for p in profiles:
            if "jaques" in p["full_name"].lower():
                jaques = p
                break
        
        assert jaques is not None, "Jaques Rodrigues not found"
        
        editions = jaques.get("editions_participated", [])
        
        print(f"✓ Jaques Rodrigues editions: {editions}")
        
        assert 14 in editions, f"Expected edition 14 in {editions}"


class TestPDFExport:
    """GET /api/profiles/{id}/pdf - verify PDF export works"""
    
    def test_pdf_export_returns_valid_pdf(self):
        """GET /api/profiles/{id}/pdf should return valid PDF"""
        # Get first profile
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        profiles = response.json().get("profiles", [])
        
        if not profiles:
            pytest.skip("No profiles available")
        
        profile_id = profiles[0]["id"]
        
        response = requests.get(
            f"{BASE_URL}/api/profiles/{profile_id}/pdf",
            timeout=30
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        content_type = response.headers.get("content-type", "")
        assert "application/pdf" in content_type, f"Expected PDF, got {content_type}"
        
        # Check PDF magic bytes
        assert response.content[:4] == b'%PDF', "Content is not a valid PDF"
        
        print(f"✓ PDF export works: {len(response.content)} bytes")


class TestAuthLogin:
    """POST /api/auth/login - verify login works"""
    
    def test_login_with_valid_credentials(self):
        """POST /api/auth/login with valid credentials returns token"""
        payload = {
            "email": EXISTING_EMAIL,
            "password": EXISTING_PASSWORD
        }
        
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert "token" in data, "Missing token in response"
        assert "user" in data, "Missing user in response"
        assert data["user"]["email"] == EXISTING_EMAIL
        
        print(f"✓ Login successful: {data['user']['email']}")


class TestHealthCheck:
    """GET /api/health - verify system health"""
    
    def test_health_returns_ok(self):
        """GET /api/health should return status ok"""
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        
        print(f"✓ Health check passed: db_connected={data['db_connected']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
