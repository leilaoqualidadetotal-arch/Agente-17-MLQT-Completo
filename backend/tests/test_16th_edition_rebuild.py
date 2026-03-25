"""
Test suite for 16th Edition Data Rebuild (Iteration 9)
Tests the comprehensive data validation from MAPA GERAL DO LEILÃO ground truth
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://agent-platform-67.preview.emergentagent.com')

class TestHealthAndAuth:
    """Health check and authentication tests"""
    
    def test_health_endpoint(self):
        """Test API health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        print("✓ Health endpoint working, DB connected")
    
    def test_login_with_valid_credentials(self):
        """Test login with rodrigo@rcagropecuaria.com / qualidade2025"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "rodrigo@rcagropecuaria.com",
            "password": "qualidade2025"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == "rodrigo@rcagropecuaria.com"
        print(f"✓ Login successful for {data['user']['name']}")


class TestProfilesCount:
    """Test total profiles count"""
    
    def test_profiles_count_is_42(self):
        """GET /api/profiles returns 42 buyer profiles"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        assert response.status_code == 200
        data = response.json()
        profiles = data.get("profiles", [])
        assert len(profiles) == 42, f"Expected 42 profiles, got {len(profiles)}"
        print(f"✓ Total profiles: {len(profiles)}")


class TestPauloTarso16thEdition:
    """Test Paulo de Tarso 16th edition data (BUG FIX verification)"""
    
    def test_paulo_tarso_16th_edition_values(self):
        """Paulo de Tarso 16th edition: R$2,646,400, 11 lots, 830 animals (was R$2,918,400 - BUG FIXED)"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        assert response.status_code == 200
        profiles = response.json().get("profiles", [])
        
        paulo = next((p for p in profiles if "Paulo de Tarso" in p["full_name"]), None)
        assert paulo is not None, "Paulo de Tarso profile not found"
        
        dd = paulo.get("dossier_data", {})
        ed16 = dd.get("editions", {}).get("16", {})
        
        # Verify corrected values
        assert ed16.get("total_invested") == 2646400, f"Expected R$2,646,400, got R${ed16.get('total_invested')}"
        assert ed16.get("total_lots") == 11, f"Expected 11 lots, got {ed16.get('total_lots')}"
        assert ed16.get("total_animals") == 830, f"Expected 830 animals, got {ed16.get('total_animals')}"
        
        print(f"✓ Paulo de Tarso 16th: R${ed16['total_invested']:,}, {ed16['total_lots']} lots, {ed16['total_animals']} animals")
    
    def test_paulo_tarso_has_both_editions(self):
        """Paulo de Tarso has both 14th and 16th editions"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        paulo = next((p for p in profiles if "Paulo de Tarso" in p["full_name"]), None)
        
        eds = paulo.get("editions_participated", [])
        assert 14 in eds, "Paulo de Tarso should have 14th edition"
        assert 16 in eds, "Paulo de Tarso should have 16th edition"
        print(f"✓ Paulo de Tarso editions: {eds}")


class TestDrSebastiao16thEdition:
    """Test Dr. Sebastiao 16th edition data (BUG FIX verification)"""
    
    def test_dr_sebastiao_16th_edition_values(self):
        """Dr. Sebastiao 16th edition: R$1,947,400, 11 lots, 495 animals (was 565 animals - BUG FIXED)"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        sebastiao = next((p for p in profiles if "Sebastiao" in p["full_name"]), None)
        assert sebastiao is not None, "Dr. Sebastiao profile not found"
        
        dd = sebastiao.get("dossier_data", {})
        ed16 = dd.get("editions", {}).get("16", {})
        
        assert ed16.get("total_invested") == 1947400, f"Expected R$1,947,400, got R${ed16.get('total_invested')}"
        assert ed16.get("total_lots") == 11, f"Expected 11 lots, got {ed16.get('total_lots')}"
        assert ed16.get("total_animals") == 495, f"Expected 495 animals, got {ed16.get('total_animals')}"
        
        print(f"✓ Dr. Sebastiao 16th: R${ed16['total_invested']:,}, {ed16['total_lots']} lots, {ed16['total_animals']} animals")


class TestHugoAndreani16thEdition:
    """Test Hugo Andreani 16th edition data (BUG FIX verification)"""
    
    def test_hugo_andreani_16th_edition_values(self):
        """Hugo Andreani 16th edition: R$324,000, 1 lot, 100 animals (was R$644,000 - BUG FIXED)"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        hugo = next((p for p in profiles if "Hugo Andreani" in p["full_name"]), None)
        assert hugo is not None, "Hugo Andreani profile not found"
        
        dd = hugo.get("dossier_data", {})
        ed16 = dd.get("editions", {}).get("16", {})
        
        assert ed16.get("total_invested") == 324000, f"Expected R$324,000, got R${ed16.get('total_invested')}"
        assert ed16.get("total_lots") == 1, f"Expected 1 lot, got {ed16.get('total_lots')}"
        assert ed16.get("total_animals") == 100, f"Expected 100 animals, got {ed16.get('total_animals')}"
        
        print(f"✓ Hugo Andreani 16th: R${ed16['total_invested']:,}, {ed16['total_lots']} lot, {ed16['total_animals']} animals")


class TestDiegoMauricioBothEditions:
    """Test Diego Mauricio has both 14th and 16th editions"""
    
    def test_diego_mauricio_14th_edition(self):
        """Diego Mauricio has 14th edition: R$1,165,500"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        diego = next((p for p in profiles if "Diego Mauricio" in p["full_name"]), None)
        assert diego is not None, "Diego Mauricio profile not found"
        
        dd = diego.get("dossier_data", {})
        ed14 = dd.get("editions", {}).get("14", {})
        
        assert ed14.get("total_invested") == 1165500, f"Expected R$1,165,500, got R${ed14.get('total_invested')}"
        print(f"✓ Diego Mauricio 14th: R${ed14['total_invested']:,}")
    
    def test_diego_mauricio_16th_edition(self):
        """Diego Mauricio has 16th edition: R$309,200"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        diego = next((p for p in profiles if "Diego Mauricio" in p["full_name"]), None)
        dd = diego.get("dossier_data", {})
        ed16 = dd.get("editions", {}).get("16", {})
        
        assert ed16.get("total_invested") == 309200, f"Expected R$309,200, got R${ed16.get('total_invested')}"
        print(f"✓ Diego Mauricio 16th: R${ed16['total_invested']:,}")


class TestJaquesRodriguesBothEditions:
    """Test Jaques Rodrigues has both 14th and 16th editions"""
    
    def test_jaques_rodrigues_14th_edition(self):
        """Jaques Rodrigues has 14th edition: R$451,500"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        jaques = next((p for p in profiles if "Jaques Rodrigues" in p["full_name"]), None)
        assert jaques is not None, "Jaques Rodrigues profile not found"
        
        dd = jaques.get("dossier_data", {})
        ed14 = dd.get("editions", {}).get("14", {})
        
        assert ed14.get("total_invested") == 451500, f"Expected R$451,500, got R${ed14.get('total_invested')}"
        print(f"✓ Jaques Rodrigues 14th: R${ed14['total_invested']:,}")
    
    def test_jaques_rodrigues_16th_edition(self):
        """Jaques Rodrigues has 16th edition: R$584,000"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        jaques = next((p for p in profiles if "Jaques Rodrigues" in p["full_name"]), None)
        dd = jaques.get("dossier_data", {})
        ed16 = dd.get("editions", {}).get("16", {})
        
        assert ed16.get("total_invested") == 584000, f"Expected R$584,000, got R${ed16.get('total_invested')}"
        print(f"✓ Jaques Rodrigues 16th: R${ed16['total_invested']:,}")


class TestNo17thEdition:
    """Test that no profile has 17th edition data (empty edition removed)"""
    
    def test_no_profile_has_17th_edition(self):
        """No profile has 17th edition data"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        profiles_with_17th = []
        for p in profiles:
            dd = p.get("dossier_data", {})
            editions = dd.get("editions", {})
            if "17" in editions:
                profiles_with_17th.append(p["full_name"])
        
        assert len(profiles_with_17th) == 0, f"Profiles with 17th edition: {profiles_with_17th}"
        print("✓ No profiles have 17th edition data")


class TestDeletedProfiles:
    """Test that bad data profiles were deleted"""
    
    def test_andre_nascimento_deleted(self):
        """No profile named 'Andre Nascimento' exists (deleted - was bad data)"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        andre = next((p for p in profiles if "Andre Nascimento" in p["full_name"]), None)
        assert andre is None, "Andre Nascimento profile should have been deleted"
        print("✓ Andre Nascimento profile deleted (was bad data)")


class TestNewProfiles:
    """Test that new profiles were created from MAPA GERAL"""
    
    def test_cassio_eduardo_exists(self):
        """Cassio Eduardo de Oliveira profile exists"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        cassio = next((p for p in profiles if "Cassio Eduardo" in p["full_name"]), None)
        assert cassio is not None, "Cassio Eduardo de Oliveira profile not found"
        print(f"✓ Cassio Eduardo de Oliveira exists")
    
    def test_euripedes_jose_exists(self):
        """Euripedes Jose da Silva profile exists"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        euripedes = next((p for p in profiles if "Euripedes Jose" in p["full_name"]), None)
        assert euripedes is not None, "Euripedes Jose da Silva profile not found"
        print(f"✓ Euripedes Jose da Silva exists")
    
    def test_sandra_marcia_exists(self):
        """Sandra Marcia do Carmo profile exists"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        sandra = next((p for p in profiles if "Sandra Marcia" in p["full_name"]), None)
        assert sandra is not None, "Sandra Marcia do Carmo profile not found"
        print(f"✓ Sandra Marcia do Carmo exists")


class TestLotDetails:
    """Test that lot details include required fields"""
    
    def test_16th_edition_lot_fields(self):
        """Lot details include: lot_number, quantity, breed, sex, weight_kg, age_months, total_value, origin_farm, seller"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        
        paulo = next((p for p in profiles if "Paulo de Tarso" in p["full_name"]), None)
        dd = paulo.get("dossier_data", {})
        ed16 = dd.get("editions", {}).get("16", {})
        lots = ed16.get("lots", [])
        
        assert len(lots) > 0, "No lots found"
        lot = lots[0]
        
        required_fields = ["lot_number", "quantity", "breed", "sex", "weight_kg", "age_months", "total_value", "origin_farm", "seller"]
        for field in required_fields:
            assert field in lot, f"Missing field: {field}"
        
        print(f"✓ Lot fields present: {list(lot.keys())}")


class TestPDFExport:
    """Test PDF export functionality"""
    
    def test_pdf_export_returns_valid_pdf(self):
        """PDF export works correctly for profiles with detailed 16th edition lot data"""
        # Get Paulo de Tarso's profile ID
        response = requests.get(f"{BASE_URL}/api/profiles")
        profiles = response.json().get("profiles", [])
        paulo = next((p for p in profiles if "Paulo de Tarso" in p["full_name"]), None)
        
        # Request PDF
        pdf_response = requests.get(f"{BASE_URL}/api/profiles/{paulo['id']}/pdf")
        assert pdf_response.status_code == 200, f"PDF export failed: {pdf_response.status_code}"
        
        # Check content type
        content_type = pdf_response.headers.get("content-type", "")
        assert "pdf" in content_type.lower(), f"Expected PDF content type, got {content_type}"
        
        # Check PDF magic bytes
        content = pdf_response.content
        assert content[:4] == b'%PDF', "Response is not a valid PDF"
        
        print(f"✓ PDF export working, size: {len(content)} bytes")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
