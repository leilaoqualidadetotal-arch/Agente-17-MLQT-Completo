"""
Backend API Tests for Agente 17 MLQT
Tests: Health, Memories, Profiles, and Chat (SSE streaming) endpoints
"""
import pytest
import requests
import os
import json
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthEndpoint:
    """Health check endpoint tests"""
    
    def test_health_returns_ok(self):
        """GET /api/health should return status ok"""
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["agent"] == "Agente 17 MLQT"
        print(f"✓ Health check passed: {data}")
    
    def test_health_db_connected(self):
        """GET /api/health should show db_connected: true"""
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert data["db_connected"] == True
        print(f"✓ Database connected: {data['db_connected']}")


class TestMemoriesEndpoint:
    """Memories endpoint tests - verifies seeded data"""
    
    def test_memories_returns_list(self):
        """GET /api/memories should return list of memories"""
        response = requests.get(f"{BASE_URL}/api/memories", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "memories" in data
        assert isinstance(data["memories"], list)
        print(f"✓ Memories endpoint returned {len(data['memories'])} memories")
    
    def test_memories_has_24_entries(self):
        """GET /api/memories should have 24 seeded entries"""
        response = requests.get(f"{BASE_URL}/api/memories", timeout=10)
        assert response.status_code == 200
        data = response.json()
        memories = data.get("memories", [])
        assert len(memories) == 24, f"Expected 24 memories, got {len(memories)}"
        print(f"✓ Correct number of seeded memories: {len(memories)}")
    
    def test_memories_have_required_fields(self):
        """Each memory should have id, content, category, metadata, created_at"""
        response = requests.get(f"{BASE_URL}/api/memories", timeout=10)
        assert response.status_code == 200
        data = response.json()
        memories = data.get("memories", [])
        
        for memory in memories[:5]:  # Check first 5
            assert "id" in memory
            assert "content" in memory
            assert "category" in memory
            assert "metadata" in memory
            assert "created_at" in memory
        print(f"✓ Memory structure validated")
    
    def test_memories_contain_16th_auction_data(self):
        """Memories should contain 16th auction data"""
        response = requests.get(f"{BASE_URL}/api/memories", timeout=10)
        assert response.status_code == 200
        data = response.json()
        memories = data.get("memories", [])
        
        # Check for key categories
        categories = [m["category"] for m in memories]
        assert "buyer_profile" in categories, "Missing buyer_profile category"
        assert "lot_detail" in categories, "Missing lot_detail category"
        assert "event_overview" in categories, "Missing event_overview category"
        print(f"✓ 16th auction data categories present: {set(categories)}")


class TestProfilesEndpoint:
    """Profiles endpoint tests"""
    
    def test_profiles_returns_list(self):
        """GET /api/profiles should return list of profiles"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "profiles" in data
        assert isinstance(data["profiles"], list)
        print(f"✓ Profiles endpoint returned {len(data['profiles'])} profiles")


class TestChatEndpoint:
    """Chat endpoint tests with SSE streaming"""
    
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
    
    def test_chat_accepts_messages(self):
        """POST /api/chat should accept messages and return SSE stream"""
        payload = {
            "messages": [
                {"role": "user", "content": "Ola, quem e voce?"}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=60
        )
        
        assert response.status_code == 200
        assert "text/event-stream" in response.headers.get("content-type", "")
        
        result = self.parse_sse_response(response)
        assert len(result["events"]) > 0, "No SSE events received"
        assert any(e.get("type") == "done" for e in result["events"]), "Missing 'done' event"
        print(f"✓ Chat endpoint accepted message, received {len(result['events'])} events")
        print(f"  Response preview: {result['full_text'][:200]}...")
    
    def test_chat_16th_auction_buyer_question(self):
        """POST /api/chat asking about 16th auction buyer should trigger recallMemory"""
        payload = {
            "messages": [
                {"role": "user", "content": "Quem foi o maior comprador do 16o leilao?"}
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
        
        # Should use recallMemory tool
        assert "recallMemory" in result["tools_used"], f"Expected recallMemory tool, got: {result['tools_used']}"
        
        # Response should mention Paulo de Tarso
        full_text_lower = result["full_text"].lower()
        assert "paulo" in full_text_lower or "tarso" in full_text_lower, \
            f"Expected Paulo de Tarso in response, got: {result['full_text'][:500]}"
        
        print(f"✓ 16th auction buyer question answered correctly")
        print(f"  Tools used: {result['tools_used']}")
        print(f"  Response preview: {result['full_text'][:300]}...")
    
    def test_chat_lot_details_question(self):
        """POST /api/chat asking about specific lot should return correct data"""
        payload = {
            "messages": [
                {"role": "user", "content": "Detalhes do lote 01 do 16o leilao"}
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
        
        # Should use recallMemory tool
        assert "recallMemory" in result["tools_used"], f"Expected recallMemory tool, got: {result['tools_used']}"
        
        # Response should contain lot 01 details (Tricross Bonsmara, 307kg, Gabriel Sales)
        full_text_lower = result["full_text"].lower()
        has_lot_info = any([
            "bonsmara" in full_text_lower,
            "tricross" in full_text_lower,
            "307" in result["full_text"],
            "gabriel" in full_text_lower
        ])
        
        assert has_lot_info, f"Expected lot 01 details in response, got: {result['full_text'][:500]}"
        
        print(f"✓ Lot details question answered correctly")
        print(f"  Tools used: {result['tools_used']}")
        print(f"  Response preview: {result['full_text'][:300]}...")
    
    def test_chat_rc_agropecuaria_question(self):
        """POST /api/chat asking about RC Agropecuaria should work without errors"""
        payload = {
            "messages": [
                {"role": "user", "content": "Me fale sobre a RC Agropecuaria"}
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
        
        # Should have some response
        assert len(result["full_text"]) > 50, "Response too short"
        
        # Should not have error events
        error_events = [e for e in result["events"] if e.get("type") == "error"]
        assert len(error_events) == 0, f"Got error events: {error_events}"
        
        # Response should mention RC Agropecuaria or Rodrigo Canabrava
        full_text_lower = result["full_text"].lower()
        has_rc_info = any([
            "rc agropecuaria" in full_text_lower,
            "rodrigo" in full_text_lower,
            "canabrava" in full_text_lower,
            "bocaiuva" in full_text_lower
        ])
        
        assert has_rc_info, f"Expected RC Agropecuaria info in response"
        
        print(f"✓ RC Agropecuaria question answered correctly")
        print(f"  Tools used: {result['tools_used']}")
        print(f"  Response preview: {result['full_text'][:300]}...")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
