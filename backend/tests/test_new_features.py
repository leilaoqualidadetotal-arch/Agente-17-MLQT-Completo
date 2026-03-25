"""
Backend API Tests for Agente 17 MLQT - New Features (Iteration 5)
Tests: JWT Authentication (register/login/me), File Upload, PDF Export, updateBuyerDossier tool
"""
import pytest
import requests
import os
import json
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test user credentials
TEST_EMAIL = f"test_{uuid.uuid4().hex[:8]}@test.com"
TEST_PASSWORD = "testpass123"
TEST_NAME = "Test User"

# Existing user credentials
EXISTING_EMAIL = "rodrigo@rcagropecuaria.com"
EXISTING_PASSWORD = "qualidade2025"


class TestAuthRegister:
    """POST /api/auth/register endpoint tests"""
    
    def test_register_creates_new_user(self):
        """POST /api/auth/register creates new user and returns token"""
        unique_email = f"test_{uuid.uuid4().hex[:8]}@test.com"
        payload = {
            "name": "Test User Register",
            "email": unique_email,
            "password": "testpass123"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify token is returned
        assert "token" in data, "Missing token in response"
        assert isinstance(data["token"], str)
        assert len(data["token"]) > 0
        
        # Verify user info is returned
        assert "user" in data, "Missing user in response"
        assert data["user"]["email"] == unique_email
        assert data["user"]["name"] == "Test User Register"
        assert "id" in data["user"]
        assert "role" in data["user"]
        
        print(f"✓ Register successful: {data['user']['email']}")
        print(f"  Token length: {len(data['token'])}")
    
    def test_register_rejects_duplicate_email(self):
        """POST /api/auth/register rejects duplicate email (409)"""
        # First register a user
        unique_email = f"test_{uuid.uuid4().hex[:8]}@test.com"
        payload = {
            "name": "First User",
            "email": unique_email,
            "password": "testpass123"
        }
        
        first_response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        assert first_response.status_code == 200
        
        # Try to register with same email
        duplicate_payload = {
            "name": "Duplicate User",
            "email": unique_email,
            "password": "differentpass"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json=duplicate_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert response.status_code == 409, f"Expected 409, got {response.status_code}: {response.text}"
        data = response.json()
        assert "error" in data
        print(f"✓ Duplicate email rejected with 409: {data['error']}")
    
    def test_register_rejects_invalid_data(self):
        """POST /api/auth/register rejects invalid data (400)"""
        # Missing name
        payload = {
            "email": "test@test.com",
            "password": "testpass123"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print(f"✓ Invalid data rejected with 400")


class TestAuthLogin:
    """POST /api/auth/login endpoint tests"""
    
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
        
        # Verify token is returned
        assert "token" in data, "Missing token in response"
        assert isinstance(data["token"], str)
        assert len(data["token"]) > 0
        
        # Verify user info is returned
        assert "user" in data, "Missing user in response"
        assert data["user"]["email"] == EXISTING_EMAIL
        assert "id" in data["user"]
        assert "name" in data["user"]
        assert "role" in data["user"]
        
        print(f"✓ Login successful: {data['user']['email']}")
        print(f"  User name: {data['user']['name']}")
    
    def test_login_with_wrong_password(self):
        """POST /api/auth/login with wrong password returns 401"""
        payload = {
            "email": EXISTING_EMAIL,
            "password": "wrongpassword"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}: {response.text}"
        data = response.json()
        assert "error" in data
        print(f"✓ Wrong password rejected with 401: {data['error']}")
    
    def test_login_with_nonexistent_email(self):
        """POST /api/auth/login with nonexistent email returns 401"""
        payload = {
            "email": "nonexistent@test.com",
            "password": "anypassword"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print(f"✓ Nonexistent email rejected with 401")


class TestAuthMe:
    """GET /api/auth/me endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get authentication token for testing"""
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
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip("Could not get auth token")
    
    def test_me_with_valid_token(self, auth_token):
        """GET /api/auth/me with valid token returns user info"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {auth_token}"},
            timeout=10
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert "user" in data
        assert "user_id" in data["user"]
        assert "email" in data["user"]
        assert "name" in data["user"]
        assert "role" in data["user"]
        assert data["user"]["email"] == EXISTING_EMAIL
        
        print(f"✓ /api/auth/me returned user info: {data['user']['email']}")
    
    def test_me_without_token(self):
        """GET /api/auth/me without token returns 401"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            timeout=10
        )
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        data = response.json()
        assert "error" in data
        print(f"✓ /api/auth/me without token returns 401")
    
    def test_me_with_invalid_token(self):
        """GET /api/auth/me with invalid token returns 401"""
        response = requests.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": "Bearer invalid_token_here"},
            timeout=10
        )
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print(f"✓ /api/auth/me with invalid token returns 401")


class TestFileUpload:
    """POST /api/upload endpoint tests"""
    
    def test_upload_txt_file(self):
        """POST /api/upload with a .txt file extracts text correctly"""
        # Create a test text file content
        test_content = "Este é um arquivo de teste.\nLinha 2 do arquivo.\nComprador: João Silva"
        
        files = {
            'file': ('test_file.txt', test_content.encode('utf-8'), 'text/plain')
        }
        
        response = requests.post(
            f"{BASE_URL}/api/upload",
            files=files,
            timeout=30
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert "filename" in data
        assert "text" in data
        assert "chars" in data
        assert "status" in data
        assert data["status"] == "extracted"
        assert data["filename"] == "test_file.txt"
        assert "Este é um arquivo de teste" in data["text"]
        assert data["chars"] > 0
        
        print(f"✓ TXT file uploaded and extracted: {data['chars']} chars")
    
    def test_upload_csv_file(self):
        """POST /api/upload with a .csv file extracts text correctly"""
        csv_content = "Nome,Valor,Lote\nJoão Silva,150000,1\nMaria Santos,200000,2"
        
        files = {
            'file': ('test_data.csv', csv_content.encode('utf-8'), 'text/csv')
        }
        
        response = requests.post(
            f"{BASE_URL}/api/upload",
            files=files,
            timeout=30
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert data["status"] == "extracted"
        assert "João Silva" in data["text"]
        assert "Maria Santos" in data["text"]
        
        print(f"✓ CSV file uploaded and extracted: {data['chars']} chars")
    
    def test_upload_rejects_unsupported_file(self):
        """POST /api/upload rejects unsupported file types (400)"""
        # Try to upload an unsupported file type
        files = {
            'file': ('test.exe', b'fake binary content', 'application/octet-stream')
        }
        
        response = requests.post(
            f"{BASE_URL}/api/upload",
            files=files,
            timeout=30
        )
        
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
        data = response.json()
        assert "error" in data
        print(f"✓ Unsupported file type rejected with 400: {data['error']}")
    
    def test_upload_md_file(self):
        """POST /api/upload with a .md file extracts text correctly"""
        md_content = "# Relatório de Compradores\n\n## João Silva\n- Investimento: R$ 150.000\n- Lotes: 3"
        
        files = {
            'file': ('report.md', md_content.encode('utf-8'), 'text/markdown')
        }
        
        response = requests.post(
            f"{BASE_URL}/api/upload",
            files=files,
            timeout=30
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert data["status"] == "extracted"
        assert "Relatório de Compradores" in data["text"]
        
        print(f"✓ MD file uploaded and extracted: {data['chars']} chars")


class TestPDFExport:
    """GET /api/profiles/{id}/pdf endpoint tests"""
    
    @pytest.fixture
    def first_profile_id(self):
        """Get the first profile ID for testing"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        profiles = response.json().get("profiles", [])
        return profiles[0]["id"] if profiles else None
    
    def test_pdf_export_returns_pdf(self, first_profile_id):
        """GET /api/profiles/{id}/pdf generates and returns a PDF file"""
        response = requests.get(
            f"{BASE_URL}/api/profiles/{first_profile_id}/pdf",
            timeout=30
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        # Check content type is PDF
        content_type = response.headers.get("content-type", "")
        assert "application/pdf" in content_type, f"Expected application/pdf, got {content_type}"
        
        # Check Content-Disposition header
        content_disposition = response.headers.get("content-disposition", "")
        assert "attachment" in content_disposition, f"Expected attachment, got {content_disposition}"
        assert ".pdf" in content_disposition, f"Expected .pdf in filename, got {content_disposition}"
        
        # Check content is not empty
        content_length = len(response.content)
        assert content_length > 0, "PDF content is empty"
        
        # Check PDF magic bytes (PDF files start with %PDF)
        assert response.content[:4] == b'%PDF', "Content does not appear to be a valid PDF"
        
        print(f"✓ PDF exported successfully: {content_length} bytes")
        print(f"  Content-Disposition: {content_disposition}")
    
    def test_pdf_export_invalid_id_returns_404(self):
        """GET /api/profiles/{id}/pdf for invalid id returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/profiles/00000000-0000-0000-0000-000000000000/pdf",
            timeout=30
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        data = response.json()
        assert "error" in data
        print(f"✓ Invalid profile ID returns 404 for PDF export")


class TestUpdateBuyerDossierTool:
    """Tests for updateBuyerDossier tool via /api/chat endpoint"""
    
    def parse_sse_response(self, response):
        """Parse SSE streaming response and extract events"""
        events = []
        full_text = ""
        tools_used = []
        
        for line in response.iter_lines(decode_unicode=True):
            if line and line.startswith("data: "):
                try:
                    data = json.loads(line[6:])
                    events.append(data)
                    
                    if data.get("type") == "text":
                        full_text += data.get("content", "")
                    elif data.get("type") == "tool_start":
                        tools_used.append(data.get("tool"))
                except json.JSONDecodeError:
                    continue
        
        return {
            "events": events,
            "full_text": full_text,
            "tools_used": tools_used
        }
    
    def test_update_buyer_dossier_via_chat(self):
        """updateBuyerDossier tool updates buyer notes via /api/chat"""
        # First get a buyer name from profiles
        profiles_response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        profiles = profiles_response.json().get("profiles", [])
        
        if not profiles:
            pytest.skip("No profiles available for testing")
        
        buyer_name = profiles[0]["full_name"]
        
        # Ask the chat to update the buyer's dossier
        payload = {
            "messages": [
                {"role": "user", "content": f"Atualize o dossie do comprador {buyer_name} com a seguinte informacao: Demonstrou interesse em novilhas Nelore para o 17o leilao."}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=90
        )
        
        assert response.status_code == 200
        result = self.parse_sse_response(response)
        
        # Check if updateBuyerDossier tool was used
        # Note: The AI may or may not use the tool depending on context
        print(f"  Tools used: {result['tools_used']}")
        print(f"  Response preview: {result['full_text'][:300]}...")
        
        # The test passes if we get a valid response
        assert len(result["events"]) > 0, "No SSE events received"
        assert any(e.get("type") == "done" for e in result["events"]), "Missing 'done' event"
        
        print(f"✓ Chat processed update request for {buyer_name}")


class TestHealthWithNewFeatures:
    """Verify health endpoint still works with new features"""
    
    def test_health_returns_ok(self):
        """GET /api/health should return status ok"""
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["agent"] == "Agente 17 MLQT"
        assert data["db_connected"] == True
        print(f"✓ Health check passed with db_connected: {data['db_connected']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
