"""
Test Marketing/WhatsApp Guest Management Features
Tests for the 17th cattle auction marketing tab with WhatsApp integration.
"""
import pytest
import requests
import os
import uuid
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test phone numbers (unique per test run to avoid conflicts)
TEST_PHONE_SUFFIX = str(int(time.time()))[-6:]
TEST_PHONE_1 = f"38999{TEST_PHONE_SUFFIX}"
TEST_PHONE_2 = f"38998{TEST_PHONE_SUFFIX}"


class TestMarketingGuestsAPI:
    """Tests for Marketing Guest Management endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.created_guest_ids = []
        yield
        # Cleanup: delete test guests
        for guest_id in self.created_guest_ids:
            try:
                self.session.delete(f"{BASE_URL}/api/marketing/guests/{guest_id}")
            except:
                pass
    
    def test_health_check(self):
        """Verify API is healthy and database is connected"""
        response = self.session.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        print("✓ Health check passed - DB connected")
    
    def test_get_guests_empty_or_list(self):
        """GET /api/marketing/guests returns list (may be empty initially)"""
        response = self.session.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        assert "guests" in data
        assert isinstance(data["guests"], list)
        print(f"✓ GET /api/marketing/guests returns {len(data['guests'])} guests")
    
    def test_create_guest_success(self):
        """POST /api/marketing/guests creates guest with AI first message"""
        payload = {
            "name": f"TEST_Joao Silva {TEST_PHONE_SUFFIX}",
            "phone": TEST_PHONE_1
        }
        response = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "id" in data
        assert data["name"] == payload["name"]
        assert "+55" in data["phone"]  # E.164 format with Brazil prefix
        assert "first_message" in data
        assert len(data["first_message"]) > 0  # AI generated message
        
        # Status should be 'erro_envio' since Twilio is trial account
        # or 'convidado' if Twilio worked
        assert data["status"] in ["convidado", "erro_envio"]
        
        self.created_guest_ids.append(data["id"])
        print(f"✓ Created guest: {data['name']} with phone {data['phone']}")
        print(f"  Status: {data['status']}, WhatsApp: {data['whatsapp_status']}")
        print(f"  First message generated: {data['first_message'][:100]}...")
    
    def test_create_guest_duplicate_phone_error(self):
        """POST /api/marketing/guests returns error for duplicate phone"""
        # First create a guest
        payload1 = {
            "name": f"TEST_Maria Santos {TEST_PHONE_SUFFIX}",
            "phone": TEST_PHONE_2
        }
        response1 = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload1)
        assert response1.status_code == 200
        self.created_guest_ids.append(response1.json()["id"])
        
        # Try to create another with same phone
        payload2 = {
            "name": f"TEST_Outro Nome {TEST_PHONE_SUFFIX}",
            "phone": TEST_PHONE_2  # Same phone
        }
        response2 = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload2)
        assert response2.status_code == 409  # Conflict
        
        data = response2.json()
        assert "error" in data
        assert "ja cadastrado" in data["error"].lower() or "already" in data["error"].lower()
        print(f"✓ Duplicate phone correctly rejected: {data['error']}")
    
    def test_create_guest_missing_fields(self):
        """POST /api/marketing/guests returns error for missing fields"""
        # Missing phone
        response = self.session.post(f"{BASE_URL}/api/marketing/guests", json={"name": "Test"})
        assert response.status_code == 400
        
        # Missing name
        response = self.session.post(f"{BASE_URL}/api/marketing/guests", json={"phone": "38999999999"})
        assert response.status_code == 400
        print("✓ Missing fields correctly rejected")
    
    def test_get_guest_by_id(self):
        """GET /api/marketing/guests/{id} returns full guest profile"""
        # First create a guest
        payload = {
            "name": f"TEST_Pedro Oliveira {TEST_PHONE_SUFFIX}",
            "phone": f"31999{TEST_PHONE_SUFFIX}"
        }
        create_response = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload)
        assert create_response.status_code == 200
        guest_id = create_response.json()["id"]
        self.created_guest_ids.append(guest_id)
        
        # Get the guest
        response = self.session.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["id"] == guest_id
        assert data["name"] == payload["name"]
        assert "conversation_history" in data
        assert isinstance(data["conversation_history"], list)
        assert "dossier_data" in data
        assert isinstance(data["dossier_data"], dict)
        
        # Conversation history should have the first AI message
        if len(data["conversation_history"]) > 0:
            first_msg = data["conversation_history"][0]
            assert first_msg["from"] == "agent"
            assert "text" in first_msg
            print(f"✓ Guest has {len(data['conversation_history'])} messages in history")
        
        print(f"✓ GET /api/marketing/guests/{guest_id} returns full profile")
    
    def test_get_guest_not_found(self):
        """GET /api/marketing/guests/{id} returns 404 for non-existent guest"""
        fake_id = str(uuid.uuid4())
        response = self.session.get(f"{BASE_URL}/api/marketing/guests/{fake_id}")
        assert response.status_code == 404
        print("✓ Non-existent guest returns 404")
    
    def test_delete_guest(self):
        """DELETE /api/marketing/guests/{id} deletes a guest"""
        # First create a guest
        payload = {
            "name": f"TEST_ToDelete {TEST_PHONE_SUFFIX}",
            "phone": f"32999{TEST_PHONE_SUFFIX}"
        }
        create_response = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload)
        assert create_response.status_code == 200
        guest_id = create_response.json()["id"]
        
        # Delete the guest
        delete_response = self.session.delete(f"{BASE_URL}/api/marketing/guests/{guest_id}")
        assert delete_response.status_code == 200
        
        # Verify it's deleted
        get_response = self.session.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
        assert get_response.status_code == 404
        print(f"✓ Guest {guest_id} deleted successfully")
    
    def test_send_ai_message(self):
        """POST /api/marketing/guests/{id}/send generates and records AI message"""
        # First create a guest
        payload = {
            "name": f"TEST_AIMessage {TEST_PHONE_SUFFIX}",
            "phone": f"33999{TEST_PHONE_SUFFIX}"
        }
        create_response = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload)
        assert create_response.status_code == 200
        guest_id = create_response.json()["id"]
        self.created_guest_ids.append(guest_id)
        
        # Send AI-generated message (empty body = AI generates)
        send_response = self.session.post(
            f"{BASE_URL}/api/marketing/guests/{guest_id}/send",
            json={}
        )
        assert send_response.status_code == 200
        
        data = send_response.json()
        assert "message" in data
        assert len(data["message"]) > 0
        assert "conversation_length" in data
        
        # Verify message was added to conversation history
        get_response = self.session.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
        guest_data = get_response.json()
        
        # Should have at least 2 messages now (initial + new)
        assert len(guest_data["conversation_history"]) >= 2
        
        # Last message should be from agent
        last_msg = guest_data["conversation_history"][-1]
        assert last_msg["from"] == "agent"
        
        print(f"✓ AI message sent and recorded: {data['message'][:80]}...")
        print(f"  Conversation now has {data['conversation_length']} messages")


class TestWhatsAppWebhook:
    """Tests for WhatsApp webhook endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup test session"""
        self.session = requests.Session()
        self.created_guest_ids = []
        yield
        # Cleanup
        for guest_id in self.created_guest_ids:
            try:
                self.session.delete(f"{BASE_URL}/api/marketing/guests/{guest_id}")
            except:
                pass
    
    def test_webhook_accepts_form_data(self):
        """POST /api/webhook/whatsapp accepts form-encoded data"""
        # Webhook expects form data, not JSON
        form_data = {
            "From": "whatsapp:+5538999999999",
            "Body": "Ola, gostaria de saber mais sobre o leilao",
            "MessageSid": "SM123456789",
            "ProfileName": "Test User"
        }
        response = self.session.post(
            f"{BASE_URL}/api/webhook/whatsapp",
            data=form_data  # form-encoded, not json
        )
        assert response.status_code == 200
        assert "application/xml" in response.headers.get("content-type", "")
        assert "<Response>" in response.text
        print("✓ Webhook accepts form-encoded data and returns XML")
    
    def test_webhook_unknown_number_returns_empty(self):
        """POST /api/webhook/whatsapp for unknown numbers returns empty response"""
        form_data = {
            "From": "whatsapp:+5599999999999",  # Unknown number
            "Body": "Test message",
            "MessageSid": "SM987654321",
            "ProfileName": "Unknown User"
        }
        response = self.session.post(
            f"{BASE_URL}/api/webhook/whatsapp",
            data=form_data
        )
        assert response.status_code == 200
        # Should return empty TwiML response
        assert "<Response></Response>" in response.text or "<Response/>" in response.text
        print("✓ Unknown number returns empty XML response without error")
    
    def test_webhook_empty_body_returns_empty(self):
        """POST /api/webhook/whatsapp with empty body returns empty response"""
        form_data = {
            "From": "whatsapp:+5538999999999",
            "Body": "",  # Empty body
            "MessageSid": "SM111111111"
        }
        response = self.session.post(
            f"{BASE_URL}/api/webhook/whatsapp",
            data=form_data
        )
        assert response.status_code == 200
        assert "<Response>" in response.text
        print("✓ Empty body returns empty XML response")


class TestPhoneFormatting:
    """Tests for phone number E.164 formatting"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.created_guest_ids = []
        yield
        for guest_id in self.created_guest_ids:
            try:
                self.session.delete(f"{BASE_URL}/api/marketing/guests/{guest_id}")
            except:
                pass
    
    def test_phone_without_country_code(self):
        """Phone without +55 gets Brazil prefix added"""
        payload = {
            "name": f"TEST_PhoneFormat1 {TEST_PHONE_SUFFIX}",
            "phone": f"34999{TEST_PHONE_SUFFIX}"  # No country code
        }
        response = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload)
        assert response.status_code == 200
        data = response.json()
        self.created_guest_ids.append(data["id"])
        
        assert data["phone"].startswith("+55")
        print(f"✓ Phone {payload['phone']} formatted to {data['phone']}")
    
    def test_phone_with_55_prefix(self):
        """Phone with 55 prefix gets + added"""
        payload = {
            "name": f"TEST_PhoneFormat2 {TEST_PHONE_SUFFIX}",
            "phone": f"5535999{TEST_PHONE_SUFFIX}"  # Has 55 but no +
        }
        response = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload)
        assert response.status_code == 200
        data = response.json()
        self.created_guest_ids.append(data["id"])
        
        assert data["phone"].startswith("+55")
        assert not data["phone"].startswith("+5555")  # Should not double the 55
        print(f"✓ Phone {payload['phone']} formatted to {data['phone']}")


class TestGuestDossierStructure:
    """Tests for guest dossier data structure"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        self.session = requests.Session()
        self.session.headers.update({"Content-Type": "application/json"})
        self.created_guest_ids = []
        yield
        for guest_id in self.created_guest_ids:
            try:
                self.session.delete(f"{BASE_URL}/api/marketing/guests/{guest_id}")
            except:
                pass
    
    def test_initial_dossier_structure(self):
        """New guest has proper initial dossier structure"""
        payload = {
            "name": f"TEST_DossierStruct {TEST_PHONE_SUFFIX}",
            "phone": f"36999{TEST_PHONE_SUFFIX}"
        }
        response = self.session.post(f"{BASE_URL}/api/marketing/guests", json=payload)
        assert response.status_code == 200
        guest_id = response.json()["id"]
        self.created_guest_ids.append(guest_id)
        
        # Get full guest data
        get_response = self.session.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
        data = get_response.json()
        
        dossier = data["dossier_data"]
        
        # Check expected fields exist
        expected_fields = [
            "nome", "telefone", "atividade_principal", "propriedades",
            "rebanho_estimado", "racas_interesse", "regiao",
            "participacao_leiloes_anteriores", "interesse_compra",
            "capacidade_investimento", "perfil_resumo", "nivel_interesse"
        ]
        
        for field in expected_fields:
            assert field in dossier, f"Missing field: {field}"
        
        assert dossier["nivel_interesse"] == "indefinido"
        assert isinstance(dossier["propriedades"], list)
        assert isinstance(dossier["racas_interesse"], list)
        
        print(f"✓ Dossier has all expected fields: {list(dossier.keys())}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
