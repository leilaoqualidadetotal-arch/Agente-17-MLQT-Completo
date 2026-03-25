#!/usr/bin/env python3
"""
Backend API Testing for Agente 17 MLQT - Market Intelligence Chat Application
Tests all endpoints: health, chat, memories, profiles
"""

import requests
import json
import sys
import time
from datetime import datetime

class Agente17APITester:
    def __init__(self, base_url="https://ba80aea6-67e5-428d-a74b-37282bd4d055.preview.emergentagent.com"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.failed_tests = []
        self.passed_tests = []

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            self.passed_tests.append(name)
            print(f"✅ {name} - PASSED")
        else:
            self.failed_tests.append({"test": name, "details": details})
            print(f"❌ {name} - FAILED: {details}")

    def test_health_endpoint(self):
        """Test GET /api/health endpoint"""
        print("\n🔍 Testing Health Endpoint...")
        try:
            response = requests.get(f"{self.base_url}/api/health", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # Check required fields
                if data.get("status") == "ok" and "db_connected" in data:
                    if data.get("db_connected") is True:
                        self.log_test("Health endpoint returns status ok and db_connected true", True)
                        return True
                    else:
                        self.log_test("Health endpoint", False, f"db_connected is {data.get('db_connected')}, expected True")
                        return False
                else:
                    self.log_test("Health endpoint", False, f"Missing required fields. Response: {data}")
                    return False
            else:
                self.log_test("Health endpoint", False, f"Status code {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Health endpoint", False, f"Request failed: {str(e)}")
            return False

    def test_chat_endpoint_basic(self):
        """Test POST /api/chat endpoint basic functionality"""
        print("\n🔍 Testing Chat Endpoint Basic...")
        try:
            payload = {
                "messages": [
                    {"role": "user", "content": "Ola, como voce pode me ajudar?"}
                ]
            }
            
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30,
                stream=True
            )
            
            if response.status_code == 200:
                # Check if it's SSE stream
                content_type = response.headers.get('content-type', '')
                if 'text/event-stream' in content_type:
                    # Read first few chunks to verify streaming
                    chunks_received = 0
                    text_chunks = 0
                    
                    for line in response.iter_lines(decode_unicode=True):
                        if line.startswith('data: '):
                            chunks_received += 1
                            try:
                                data = json.loads(line[6:])  # Remove 'data: ' prefix
                                if data.get('type') == 'text':
                                    text_chunks += 1
                                elif data.get('type') == 'done':
                                    break
                            except json.JSONDecodeError:
                                continue
                        
                        # Stop after reasonable number of chunks
                        if chunks_received > 10:
                            break
                    
                    if text_chunks > 0:
                        self.log_test("Chat endpoint accepts messages and returns streaming SSE response", True)
                        return True
                    else:
                        self.log_test("Chat endpoint", False, "No text chunks received in SSE stream")
                        return False
                else:
                    self.log_test("Chat endpoint", False, f"Wrong content type: {content_type}")
                    return False
            else:
                self.log_test("Chat endpoint", False, f"Status code {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Chat endpoint", False, f"Request failed: {str(e)}")
            return False

    def test_chat_tool_calling(self):
        """Test chat endpoint with tool calling"""
        print("\n🔍 Testing Chat Tool Calling...")
        try:
            # Test market trends tool
            payload = {
                "messages": [
                    {"role": "user", "content": "Como esta o mercado do boi gordo em MG hoje?"}
                ]
            }
            
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=60,
                stream=True
            )
            
            if response.status_code == 200:
                tool_start_found = False
                tool_end_found = False
                market_tool_used = False
                
                for line in response.iter_lines(decode_unicode=True):
                    if line.startswith('data: '):
                        try:
                            data = json.loads(line[6:])
                            if data.get('type') == 'tool_start':
                                tool_start_found = True
                                if data.get('tool') == 'getMarketTrends':
                                    market_tool_used = True
                            elif data.get('type') == 'tool_end':
                                tool_end_found = True
                            elif data.get('type') == 'done':
                                break
                        except json.JSONDecodeError:
                            continue
                
                if tool_start_found and tool_end_found and market_tool_used:
                    self.log_test("Chat endpoint properly handles tool calling (getMarketTrends)", True)
                    return True
                else:
                    self.log_test("Chat tool calling", False, f"Tool events not found. Start: {tool_start_found}, End: {tool_end_found}, Market: {market_tool_used}")
                    return False
            else:
                self.log_test("Chat tool calling", False, f"Status code {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Chat tool calling", False, f"Request failed: {str(e)}")
            return False

    def test_memories_endpoint(self):
        """Test GET /api/memories endpoint"""
        print("\n🔍 Testing Memories Endpoint...")
        try:
            response = requests.get(f"{self.base_url}/api/memories", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "memories" in data:
                    self.log_test("GET /api/memories endpoint returns memories list", True)
                    return True
                else:
                    self.log_test("Memories endpoint", False, f"Missing 'memories' field. Response: {data}")
                    return False
            else:
                self.log_test("Memories endpoint", False, f"Status code {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Memories endpoint", False, f"Request failed: {str(e)}")
            return False

    def test_profiles_endpoint(self):
        """Test GET /api/profiles endpoint"""
        print("\n🔍 Testing Profiles Endpoint...")
        try:
            response = requests.get(f"{self.base_url}/api/profiles", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if "profiles" in data:
                    self.log_test("GET /api/profiles endpoint returns profiles list", True)
                    return True
                else:
                    self.log_test("Profiles endpoint", False, f"Missing 'profiles' field. Response: {data}")
                    return False
            else:
                self.log_test("Profiles endpoint", False, f"Status code {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Profiles endpoint", False, f"Request failed: {str(e)}")
            return False

    def test_buyer_dossier_tool(self):
        """Test generateBuyerDossier tool through chat"""
        print("\n🔍 Testing Buyer Dossier Tool...")
        try:
            payload = {
                "messages": [
                    {"role": "user", "content": "Gere um dossie para o comprador João Silva"}
                ]
            }
            
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=60,
                stream=True
            )
            
            if response.status_code == 200:
                dossier_tool_used = False
                
                for line in response.iter_lines(decode_unicode=True):
                    if line.startswith('data: '):
                        try:
                            data = json.loads(line[6:])
                            if data.get('type') == 'tool_start' and data.get('tool') == 'generateBuyerDossier':
                                dossier_tool_used = True
                            elif data.get('type') == 'done':
                                break
                        except json.JSONDecodeError:
                            continue
                
                if dossier_tool_used:
                    self.log_test("Chat endpoint properly handles generateBuyerDossier tool", True)
                    return True
                else:
                    self.log_test("Buyer dossier tool", False, "generateBuyerDossier tool not triggered")
                    return False
            else:
                self.log_test("Buyer dossier tool", False, f"Status code {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Buyer dossier tool", False, f"Request failed: {str(e)}")
            return False

    def test_web_search_tool(self):
        """Test searchWeb tool through chat"""
        print("\n🔍 Testing Web Search Tool...")
        try:
            payload = {
                "messages": [
                    {"role": "user", "content": "Pesquise informações sobre leilões de gado em Minas Gerais"}
                ]
            }
            
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=60,
                stream=True
            )
            
            if response.status_code == 200:
                search_tool_used = False
                
                for line in response.iter_lines(decode_unicode=True):
                    if line.startswith('data: '):
                        try:
                            data = json.loads(line[6:])
                            if data.get('type') == 'tool_start' and data.get('tool') == 'searchWeb':
                                search_tool_used = True
                            elif data.get('type') == 'done':
                                break
                        except json.JSONDecodeError:
                            continue
                
                if search_tool_used:
                    self.log_test("Chat endpoint properly handles searchWeb tool", True)
                    return True
                else:
                    self.log_test("Web search tool", False, "searchWeb tool not triggered")
                    return False
            else:
                self.log_test("Web search tool", False, f"Status code {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Web search tool", False, f"Request failed: {str(e)}")
            return False

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting Agente 17 MLQT Backend API Tests")
        print(f"🎯 Testing against: {self.base_url}")
        print("=" * 60)
        
        # Test basic endpoints first
        self.test_health_endpoint()
        self.test_memories_endpoint()
        self.test_profiles_endpoint()
        
        # Test chat functionality
        self.test_chat_endpoint_basic()
        
        # Test tool calling (these may take longer)
        self.test_chat_tool_calling()
        self.test_buyer_dossier_tool()
        self.test_web_search_tool()
        
        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        
        if self.failed_tests:
            print("\n❌ Failed Tests:")
            for test in self.failed_tests:
                print(f"  - {test['test']}: {test['details']}")
        
        if self.passed_tests:
            print("\n✅ Passed Tests:")
            for test in self.passed_tests:
                print(f"  - {test}")
        
        return self.tests_passed == self.tests_run

def main():
    tester = Agente17APITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())