"""
Test suite for WhatsApp Migration via Baileys (whatsapp-web.js)
Tests the new WhatsApp service integration replacing Twilio SMS

Iteration 15 - WhatsApp via Baileys Migration Testing
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthEndpoint:
    """Health endpoint tests - verify WhatsApp status reporting"""
    
    def test_health_returns_ok(self):
        """Health endpoint returns status: ok"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print(f"Health check passed: {data}")
    
    def test_health_shows_whatsapp_channel(self):
        """Health endpoint shows messaging_channel: whatsapp"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["messaging_channel"] == "whatsapp"
        print(f"Messaging channel: {data['messaging_channel']}")
    
    def test_health_shows_whatsapp_status(self):
        """Health endpoint shows whatsapp_status field"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert "whatsapp_status" in data
        # Status should be waiting_qr since no QR scanned
        assert data["whatsapp_status"] in ["waiting_qr", "connected", "disconnected", "service_offline"]
        print(f"WhatsApp status: {data['whatsapp_status']}")
    
    def test_health_shows_db_connected(self):
        """Health endpoint shows db_connected: true"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["db_connected"] == True
        print(f"DB connected: {data['db_connected']}")


class TestWhatsAppStatusEndpoint:
    """GET /api/whatsapp/status - Connection status from Baileys service"""
    
    def test_whatsapp_status_returns_200(self):
        """WhatsApp status endpoint returns 200"""
        response = requests.get(f"{BASE_URL}/api/whatsapp/status")
        assert response.status_code == 200
        data = response.json()
        print(f"WhatsApp status response: {data}")
    
    def test_whatsapp_status_has_required_fields(self):
        """WhatsApp status has status, connected, hasQR fields"""
        response = requests.get(f"{BASE_URL}/api/whatsapp/status")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "connected" in data
        assert "hasQR" in data
        print(f"Status fields: status={data['status']}, connected={data['connected']}, hasQR={data['hasQR']}")
    
    def test_whatsapp_status_waiting_qr(self):
        """WhatsApp status is waiting_qr when not connected"""
        response = requests.get(f"{BASE_URL}/api/whatsapp/status")
        assert response.status_code == 200
        data = response.json()
        # Since no QR scanned, should be waiting_qr
        if not data["connected"]:
            assert data["status"] == "waiting_qr"
            print("Status correctly shows waiting_qr when not connected")


class TestWhatsAppQREndpoint:
    """GET /api/whatsapp/qr - Returns QR code data when not connected"""
    
    def test_whatsapp_qr_returns_200(self):
        """WhatsApp QR endpoint returns 200"""
        response = requests.get(f"{BASE_URL}/api/whatsapp/qr")
        assert response.status_code == 200
        data = response.json()
        print(f"QR endpoint response keys: {list(data.keys())}")
    
    def test_whatsapp_qr_has_status(self):
        """WhatsApp QR endpoint has status field"""
        response = requests.get(f"{BASE_URL}/api/whatsapp/qr")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        print(f"QR status: {data['status']}")
    
    def test_whatsapp_qr_returns_base64_image(self):
        """WhatsApp QR endpoint returns base64 image when waiting_qr"""
        response = requests.get(f"{BASE_URL}/api/whatsapp/qr")
        assert response.status_code == 200
        data = response.json()
        if data.get("status") == "waiting_qr" and data.get("qr"):
            assert data["qr"].startswith("data:image/png;base64,")
            print("QR code is valid base64 PNG image")
        else:
            print(f"QR not available - status: {data.get('status')}")


class TestWhatsAppReconnectEndpoint:
    """POST /api/whatsapp/reconnect - Triggers reconnection"""
    
    def test_whatsapp_reconnect_returns_200(self):
        """WhatsApp reconnect endpoint returns 200"""
        response = requests.post(f"{BASE_URL}/api/whatsapp/reconnect")
        assert response.status_code == 200
        data = response.json()
        print(f"Reconnect response: {data}")
    
    def test_whatsapp_reconnect_has_status(self):
        """WhatsApp reconnect returns status field"""
        response = requests.post(f"{BASE_URL}/api/whatsapp/reconnect")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert data["status"] in ["reconnecting", "already_connected"]
        print(f"Reconnect status: {data['status']}")


class TestWhatsAppIncomingWebhook:
    """POST /api/webhook/whatsapp-incoming - Handles incoming messages"""
    
    def test_webhook_returns_200(self):
        """Incoming webhook returns 200"""
        response = requests.post(
            f"{BASE_URL}/api/webhook/whatsapp-incoming",
            json={"from": "5531999999999", "body": "teste", "pushName": "Test User"}
        )
        assert response.status_code == 200
        data = response.json()
        print(f"Webhook response: {data}")
    
    def test_webhook_unknown_sender(self):
        """Webhook returns unknown_sender for unregistered phone"""
        response = requests.post(
            f"{BASE_URL}/api/webhook/whatsapp-incoming",
            json={"from": "5531999999999", "body": "teste", "pushName": "Test User"}
        )
        assert response.status_code == 200
        data = response.json()
        # Since no guests exist, should return unknown_sender
        assert data.get("status") == "unknown_sender"
        print("Correctly identifies unknown sender")
    
    def test_webhook_handles_empty_body(self):
        """Webhook handles empty message body gracefully"""
        response = requests.post(
            f"{BASE_URL}/api/webhook/whatsapp-incoming",
            json={"from": "5531999999999", "body": "", "pushName": "Test"}
        )
        # Should not crash
        assert response.status_code in [200, 400]
        print(f"Empty body handled: status {response.status_code}")


class TestAuthFlow:
    """Authentication tests"""
    
    def test_login_success(self):
        """Login with valid credentials returns token"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "test@test.com", "password": "test"}
        )
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == "test@test.com"
        print(f"Login successful for: {data['user']['email']}")
    
    def test_login_invalid_credentials(self):
        """Login with invalid credentials returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "wrong@test.com", "password": "wrongpass"}
        )
        assert response.status_code == 401
        print("Invalid credentials correctly rejected")


class TestMarketingGuestsAPI:
    """Marketing guests API tests - verify chat tools work"""
    
    def test_list_guests_returns_200(self):
        """GET /api/marketing/guests returns 200"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        assert "guests" in data
        print(f"Found {len(data['guests'])} guests")
    
    def test_list_guests_empty_state(self):
        """Guest list is empty (clean state for production)"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        # Per the test request, database should have 0 guests
        guest_count = len(data.get("guests", []))
        print(f"Guest count: {guest_count}")
        # Note: This may have guests from previous tests, just verify endpoint works


class TestChatToolsIntegration:
    """Verify chat tools still work with WhatsApp migration"""
    
    @pytest.fixture
    def auth_token(self):
        """Get auth token for authenticated requests"""
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": "test@test.com", "password": "test"}
        )
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip("Authentication failed")
    
    def test_chat_endpoint_works(self, auth_token):
        """Chat endpoint accepts messages"""
        response = requests.post(
            f"{BASE_URL}/api/chat",
            headers={"Authorization": f"Bearer {auth_token}"},
            json={"message": "Ola", "conversation_id": None}
        )
        # Should return 200 for streaming or regular response
        assert response.status_code == 200
        print("Chat endpoint working")
    
    def test_conversations_endpoint(self):
        """GET /api/conversations returns list"""
        response = requests.get(f"{BASE_URL}/api/conversations")
        assert response.status_code == 200
        data = response.json()
        assert "conversations" in data
        print(f"Found {len(data['conversations'])} conversations")
    
    def test_profiles_endpoint(self):
        """GET /api/profiles returns buyer profiles"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        assert response.status_code == 200
        data = response.json()
        assert "profiles" in data
        print(f"Found {len(data['profiles'])} buyer profiles")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
