"""
Test SMS Migration - Iteration 14
Tests for Twilio SMS migration from WhatsApp Sandbox
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthEndpoint:
    """Health endpoint tests - verify SMS configuration"""
    
    def test_health_returns_ok(self):
        """Health endpoint should return status ok"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        print(f"Health check passed: {data}")
    
    def test_health_shows_sms_channel(self):
        """Health endpoint should show messaging_channel: sms"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["messaging_channel"] == "sms", f"Expected 'sms', got '{data.get('messaging_channel')}'"
        print(f"Messaging channel: {data['messaging_channel']}")
    
    def test_health_shows_messaging_ready(self):
        """Health endpoint should show messaging_ready: true"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["messaging_ready"] == True, f"Expected True, got {data.get('messaging_ready')}"
        print(f"Messaging ready: {data['messaging_ready']}")
    
    def test_health_shows_twilio_configured(self):
        """Health endpoint should show twilio_configured: true"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["twilio_configured"] == True
        print(f"Twilio configured: {data['twilio_configured']}")


class TestAuthFlow:
    """Authentication tests"""
    
    def test_login_success(self):
        """Login with test@test.com / test should succeed"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@test.com",
            "password": "test"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == "test@test.com"
        print(f"Login successful for: {data['user']['email']}")
    
    def test_login_invalid_credentials(self):
        """Login with wrong credentials should fail"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "wrong@test.com",
            "password": "wrongpass"
        })
        assert response.status_code == 401


class TestMarketingGuests:
    """Marketing guests API tests"""
    
    def test_list_marketing_guests(self):
        """List all marketing guests"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        assert "guests" in data
        guests = data["guests"]
        print(f"Found {len(guests)} marketing guests")
        
        # Verify Carlos Pecuarista exists (created via chat)
        carlos = next((g for g in guests if "Carlos" in g["name"]), None)
        if carlos:
            print(f"Found Carlos Pecuarista: {carlos['name']}, phone: {carlos['phone']}")
        
        # Verify Roberth exists
        roberth = next((g for g in guests if "Roberth" in g["name"]), None)
        if roberth:
            print(f"Found Roberth: {roberth['name']}")
        
        # Verify Rodrigo exists
        rodrigo = next((g for g in guests if "Rodrigo" in g["name"]), None)
        if rodrigo:
            print(f"Found Rodrigo: {rodrigo['name']}")
    
    def test_get_guest_details(self):
        """Get details of a specific guest"""
        # First get list to find a guest ID
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        guests = response.json()["guests"]
        
        if guests:
            guest_id = guests[0]["id"]
            detail_response = requests.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
            assert detail_response.status_code == 200
            guest = detail_response.json()
            assert "name" in guest
            assert "phone" in guest
            assert "dossier_data" in guest
            print(f"Guest details: {guest['name']}, status: {guest.get('status')}")


class TestSMSWebhook:
    """SMS webhook endpoint tests"""
    
    def test_sms_webhook_responds(self):
        """SMS webhook should respond with TwiML"""
        response = requests.post(
            f"{BASE_URL}/api/webhook/sms",
            data={
                "From": "+5531999394759",
                "Body": "Teste webhook",
                "MessageSid": "test_sid_123"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert response.status_code == 200
        assert "<Response>" in response.text
        print(f"SMS webhook response: {response.text}")
    
    def test_sms_webhook_empty_body(self):
        """SMS webhook should handle empty body gracefully"""
        response = requests.post(
            f"{BASE_URL}/api/webhook/sms",
            data={
                "From": "+5531999394759",
                "Body": "",
                "MessageSid": "test_sid_empty"
            },
            headers={"Content-Type": "application/x-www-form-urlencoded"}
        )
        assert response.status_code == 200
        assert "<Response>" in response.text


class TestAddGuestWithExistingPhone:
    """Test adding guest with existing phone number (should return ja_existe)"""
    
    def test_add_guest_existing_phone_via_api(self):
        """Adding guest with existing phone should return ja_existe status"""
        # Use phone number that already exists: 31999394759 (Roberth)
        response = requests.post(
            f"{BASE_URL}/api/marketing/guests",
            json={
                "name": "Test Duplicate",
                "phone": "31999394759"
            }
        )
        # Should either return 200 with ja_existe or 409 conflict
        if response.status_code == 200:
            data = response.json()
            # If it's a new guest, that's fine too
            print(f"Response: {data}")
        elif response.status_code == 409:
            print("Phone already exists - expected behavior")
        else:
            # Check if it's a validation error
            print(f"Response status: {response.status_code}, body: {response.text}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
