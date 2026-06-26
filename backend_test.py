#!/usr/bin/env python3
"""
BAUMA Opportunity Detector - Backend API Test Suite
Tests all backend endpoints with proper authentication and role-based access control
"""

import requests
import json
from datetime import datetime
from typing import Dict, Optional

# Base URL from frontend/.env
BASE_URL = "https://hilux-leads-ai.preview.emergentagent.com/api"

# Test credentials from /app/memory/test_credentials.md
SALES_CREDENTIALS = {
    "email": "ventas@bauma.com",
    "password": "ventas123"
}

CUSTOMER_CREDENTIALS = {
    "email": "cliente@example.com",
    "password": "cliente123"
}

# Test results tracking
test_results = {
    "passed": [],
    "failed": [],
    "warnings": []
}

def log_test(test_name: str, passed: bool, message: str = "", is_warning: bool = False):
    """Log test result"""
    if is_warning:
        test_results["warnings"].append(f"⚠️  {test_name}: {message}")
        print(f"⚠️  WARNING - {test_name}: {message}")
    elif passed:
        test_results["passed"].append(f"✅ {test_name}")
        print(f"✅ PASS - {test_name}")
    else:
        test_results["failed"].append(f"❌ {test_name}: {message}")
        print(f"❌ FAIL - {test_name}: {message}")

def print_section(title: str):
    """Print section header"""
    print(f"\n{'='*80}")
    print(f"  {title}")
    print(f"{'='*80}\n")

# ============= AUTHENTICATION TESTS =============

def test_health_check():
    """Test health check endpoint"""
    print_section("HEALTH CHECK")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "healthy" and data.get("database") == "connected":
                log_test("Health Check", True)
                return True
            else:
                log_test("Health Check", False, f"Unexpected response: {data}")
                return False
        else:
            log_test("Health Check", False, f"Status code: {response.status_code}")
            return False
    except Exception as e:
        log_test("Health Check", False, f"Exception: {str(e)}")
        return False

def test_login(credentials: Dict[str, str], role_name: str) -> Optional[str]:
    """Test login and return access token"""
    try:
        response = requests.post(
            f"{BASE_URL}/auth/login",
            json=credentials,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data and "user" in data:
                token = data["access_token"]
                user = data["user"]
                log_test(f"Login - {role_name}", True)
                print(f"   User: {user.get('name')} ({user.get('email')}) - Role: {user.get('role')}")
                return token
            else:
                log_test(f"Login - {role_name}", False, "Missing access_token or user in response")
                return None
        else:
            log_test(f"Login - {role_name}", False, f"Status: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        log_test(f"Login - {role_name}", False, f"Exception: {str(e)}")
        return None

def test_register_new_user():
    """Test user registration with new user"""
    try:
        new_user = {
            "email": f"test_{datetime.now().timestamp()}@example.com",
            "password": "testpass123",
            "name": "Test User",
            "role": "customer"
        }
        
        response = requests.post(
            f"{BASE_URL}/auth/register",
            json=new_user,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if "access_token" in data and "user" in data:
                log_test("Register New User", True)
                return True
            else:
                log_test("Register New User", False, "Missing access_token or user in response")
                return False
        else:
            log_test("Register New User", False, f"Status: {response.status_code}, Response: {response.text}")
            return False
    except Exception as e:
        log_test("Register New User", False, f"Exception: {str(e)}")
        return False

def test_get_me(token: str, role_name: str):
    """Test get current user endpoint"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{BASE_URL}/auth/me",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            user = response.json()
            if "email" in user and "role" in user:
                log_test(f"Get Me - {role_name}", True)
                return True
            else:
                log_test(f"Get Me - {role_name}", False, "Missing user fields")
                return False
        else:
            log_test(f"Get Me - {role_name}", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        log_test(f"Get Me - {role_name}", False, f"Exception: {str(e)}")
        return False

# ============= OPPORTUNITIES TESTS =============

def test_get_opportunities(token: str):
    """Test get all opportunities"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{BASE_URL}/opportunities",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            opportunities = response.json()
            if isinstance(opportunities, list):
                log_test("Get All Opportunities", True)
                print(f"   Found {len(opportunities)} opportunities")
                return opportunities
            else:
                log_test("Get All Opportunities", False, "Response is not a list")
                return []
        else:
            log_test("Get All Opportunities", False, f"Status: {response.status_code}")
            return []
    except Exception as e:
        log_test("Get All Opportunities", False, f"Exception: {str(e)}")
        return []

def test_get_opportunities_with_filters(token: str):
    """Test get opportunities with filters"""
    filters = [
        ("model_year_range", "2011-2015"),
        ("model_year_range", "2016-present"),
        ("status", "new"),
        ("source", "mercadolibre")
    ]
    
    for filter_name, filter_value in filters:
        try:
            headers = {"Authorization": f"Bearer {token}"}
            response = requests.get(
                f"{BASE_URL}/opportunities",
                headers=headers,
                params={filter_name: filter_value},
                timeout=10
            )
            
            if response.status_code == 200:
                opportunities = response.json()
                log_test(f"Filter Opportunities - {filter_name}={filter_value}", True)
                print(f"   Found {len(opportunities)} opportunities")
            else:
                log_test(f"Filter Opportunities - {filter_name}={filter_value}", False, f"Status: {response.status_code}")
        except Exception as e:
            log_test(f"Filter Opportunities - {filter_name}={filter_value}", False, f"Exception: {str(e)}")

def test_get_opportunity_by_id(token: str, opportunity_id: str):
    """Test get single opportunity by ID"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{BASE_URL}/opportunities/{opportunity_id}",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            opportunity = response.json()
            if "id" in opportunity and opportunity["id"] == opportunity_id:
                log_test("Get Opportunity by ID", True)
                return True
            else:
                log_test("Get Opportunity by ID", False, "ID mismatch")
                return False
        else:
            log_test("Get Opportunity by ID", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        log_test("Get Opportunity by ID", False, f"Exception: {str(e)}")
        return False

def test_update_opportunity(token: str, opportunity_id: str):
    """Test update opportunity status"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        update_data = {"status": "contacted"}
        
        response = requests.patch(
            f"{BASE_URL}/opportunities/{opportunity_id}",
            headers=headers,
            json=update_data,
            timeout=10
        )
        
        if response.status_code == 200:
            opportunity = response.json()
            if opportunity.get("status") == "contacted":
                log_test("Update Opportunity Status", True)
                return True
            else:
                log_test("Update Opportunity Status", False, "Status not updated")
                return False
        else:
            log_test("Update Opportunity Status", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        log_test("Update Opportunity Status", False, f"Exception: {str(e)}")
        return False

# ============= PARTS CATALOG TESTS =============

def test_get_parts():
    """Test get all parts (no auth required)"""
    try:
        response = requests.get(f"{BASE_URL}/parts", timeout=10)
        
        if response.status_code == 200:
            parts = response.json()
            if isinstance(parts, list):
                log_test("Get All Parts", True)
                print(f"   Found {len(parts)} parts")
                return parts
            else:
                log_test("Get All Parts", False, "Response is not a list")
                return []
        else:
            log_test("Get All Parts", False, f"Status: {response.status_code}")
            return []
    except Exception as e:
        log_test("Get All Parts", False, f"Exception: {str(e)}")
        return []

def test_get_parts_with_filters():
    """Test get parts with filters"""
    filters = [
        ("model_year_range", "2011-2015"),
        ("model_year_range", "2016-present"),
        ("in_stock", "true")
    ]
    
    for filter_name, filter_value in filters:
        try:
            response = requests.get(
                f"{BASE_URL}/parts",
                params={filter_name: filter_value},
                timeout=10
            )
            
            if response.status_code == 200:
                parts = response.json()
                log_test(f"Filter Parts - {filter_name}={filter_value}", True)
                print(f"   Found {len(parts)} parts")
            else:
                log_test(f"Filter Parts - {filter_name}={filter_value}", False, f"Status: {response.status_code}")
        except Exception as e:
            log_test(f"Filter Parts - {filter_name}={filter_value}", False, f"Exception: {str(e)}")

def test_get_part_by_id(part_id: str):
    """Test get single part by ID"""
    try:
        response = requests.get(f"{BASE_URL}/parts/{part_id}", timeout=10)
        
        if response.status_code == 200:
            part = response.json()
            if "id" in part and part["id"] == part_id:
                log_test("Get Part by ID", True)
                return True
            else:
                log_test("Get Part by ID", False, "ID mismatch")
                return False
        else:
            log_test("Get Part by ID", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        log_test("Get Part by ID", False, f"Exception: {str(e)}")
        return False

# ============= CUSTOMER INQUIRIES TESTS =============

def test_create_inquiry():
    """Test create customer inquiry (no auth required)"""
    try:
        inquiry_data = {
            "customer_name": "Juan Pérez",
            "customer_email": "juan.perez@example.com",
            "customer_phone": "+54 9 11 1234-5678",
            "part_requested": "Filtro de Aceite",
            "model_year": "2014",
            "message": "Necesito un filtro de aceite para mi Hilux 2014. ¿Tienen disponible?"
        }
        
        response = requests.post(
            f"{BASE_URL}/inquiries",
            json=inquiry_data,
            timeout=10
        )
        
        if response.status_code == 200:
            inquiry = response.json()
            if "id" in inquiry and inquiry.get("status") == "pending":
                log_test("Create Customer Inquiry", True)
                return inquiry["id"]
            else:
                log_test("Create Customer Inquiry", False, "Missing id or incorrect status")
                return None
        else:
            log_test("Create Customer Inquiry", False, f"Status: {response.status_code}, Response: {response.text}")
            return None
    except Exception as e:
        log_test("Create Customer Inquiry", False, f"Exception: {str(e)}")
        return None

def test_get_inquiries(token: str):
    """Test get all inquiries (sales team only)"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{BASE_URL}/inquiries",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            inquiries = response.json()
            if isinstance(inquiries, list):
                log_test("Get All Inquiries (Sales Team)", True)
                print(f"   Found {len(inquiries)} inquiries")
                return inquiries
            else:
                log_test("Get All Inquiries (Sales Team)", False, "Response is not a list")
                return []
        else:
            log_test("Get All Inquiries (Sales Team)", False, f"Status: {response.status_code}")
            return []
    except Exception as e:
        log_test("Get All Inquiries (Sales Team)", False, f"Exception: {str(e)}")
        return []

def test_update_inquiry(token: str, inquiry_id: str):
    """Test update inquiry status (sales team only)"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        
        response = requests.patch(
            f"{BASE_URL}/inquiries/{inquiry_id}",
            headers=headers,
            params={"status": "responded"},
            timeout=10
        )
        
        if response.status_code == 200:
            inquiry = response.json()
            if inquiry.get("status") == "responded":
                log_test("Update Inquiry Status (Sales Team)", True)
                return True
            else:
                log_test("Update Inquiry Status (Sales Team)", False, "Status not updated")
                return False
        else:
            log_test("Update Inquiry Status (Sales Team)", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        log_test("Update Inquiry Status (Sales Team)", False, f"Exception: {str(e)}")
        return False

def test_customer_cannot_access_inquiries(token: str):
    """Test that customer cannot access inquiries list"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{BASE_URL}/inquiries",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 403:
            log_test("RBAC - Customer Cannot Access Inquiries", True)
            return True
        else:
            log_test("RBAC - Customer Cannot Access Inquiries", False, f"Expected 403, got {response.status_code}")
            return False
    except Exception as e:
        log_test("RBAC - Customer Cannot Access Inquiries", False, f"Exception: {str(e)}")
        return False

# ============= DASHBOARD STATS TESTS =============

def test_dashboard_stats(token: str, role_name: str):
    """Test dashboard stats endpoint"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{BASE_URL}/stats/dashboard",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            stats = response.json()
            required_fields = ["total_opportunities", "new_opportunities", "contacted", "converted", "total_inquiries", "pending_inquiries", "by_model_year"]
            
            if all(field in stats for field in required_fields):
                log_test(f"Dashboard Stats - {role_name}", True)
                print(f"   Total Opportunities: {stats['total_opportunities']}")
                print(f"   Total Inquiries: {stats['total_inquiries']}")
                return True
            else:
                log_test(f"Dashboard Stats - {role_name}", False, "Missing required fields")
                return False
        else:
            log_test(f"Dashboard Stats - {role_name}", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        log_test(f"Dashboard Stats - {role_name}", False, f"Exception: {str(e)}")
        return False

# ============= SCRAPING TESTS =============

def test_trigger_scraping(token: str):
    """Test trigger scraping endpoint (sales team only)"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.post(
            f"{BASE_URL}/scraping/trigger",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if "message" in data:
                log_test("Trigger Scraping (Sales Team)", True, is_warning=False)
                log_test("Scraping Logic", False, "Scraping endpoint is PLACEHOLDER - actual scraping not implemented (Phase 2)", is_warning=True)
                return True
            else:
                log_test("Trigger Scraping (Sales Team)", False, "Missing message in response")
                return False
        else:
            log_test("Trigger Scraping (Sales Team)", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        log_test("Trigger Scraping (Sales Team)", False, f"Exception: {str(e)}")
        return False

def test_get_scraping_logs(token: str):
    """Test get scraping logs endpoint (sales team only)"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(
            f"{BASE_URL}/scraping/logs",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 200:
            logs = response.json()
            if isinstance(logs, list):
                log_test("Get Scraping Logs (Sales Team)", True)
                print(f"   Found {len(logs)} scraping logs")
                return True
            else:
                log_test("Get Scraping Logs (Sales Team)", False, "Response is not a list")
                return False
        else:
            log_test("Get Scraping Logs (Sales Team)", False, f"Status: {response.status_code}")
            return False
    except Exception as e:
        log_test("Get Scraping Logs (Sales Team)", False, f"Exception: {str(e)}")
        return False

def test_customer_cannot_trigger_scraping(token: str):
    """Test that customer cannot trigger scraping"""
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.post(
            f"{BASE_URL}/scraping/trigger",
            headers=headers,
            timeout=10
        )
        
        if response.status_code == 403:
            log_test("RBAC - Customer Cannot Trigger Scraping", True)
            return True
        else:
            log_test("RBAC - Customer Cannot Trigger Scraping", False, f"Expected 403, got {response.status_code}")
            return False
    except Exception as e:
        log_test("RBAC - Customer Cannot Trigger Scraping", False, f"Exception: {str(e)}")
        return False

# ============= MAIN TEST RUNNER =============

def run_all_tests():
    """Run all backend API tests"""
    print("\n" + "="*80)
    print("  BAUMA OPPORTUNITY DETECTOR - BACKEND API TEST SUITE")
    print("="*80)
    print(f"  Base URL: {BASE_URL}")
    print(f"  Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    # 1. Health Check
    if not test_health_check():
        print("\n❌ CRITICAL: Health check failed. Cannot proceed with tests.")
        return
    
    # 2. Authentication Tests
    print_section("AUTHENTICATION TESTS")
    
    # Test registration
    test_register_new_user()
    
    # Test login for both roles
    sales_token = test_login(SALES_CREDENTIALS, "Sales Team")
    customer_token = test_login(CUSTOMER_CREDENTIALS, "Customer")
    
    if not sales_token or not customer_token:
        print("\n❌ CRITICAL: Login failed. Cannot proceed with authenticated tests.")
        return
    
    # Test get me
    test_get_me(sales_token, "Sales Team")
    test_get_me(customer_token, "Customer")
    
    # 3. Opportunities Tests (Sales Team)
    print_section("OPPORTUNITIES API TESTS (Sales Team)")
    opportunities = test_get_opportunities(sales_token)
    test_get_opportunities_with_filters(sales_token)
    
    if opportunities and len(opportunities) > 0:
        opportunity_id = opportunities[0]["id"]
        test_get_opportunity_by_id(sales_token, opportunity_id)
        test_update_opportunity(sales_token, opportunity_id)
    else:
        log_test("Opportunity Tests", False, "No opportunities found in database", is_warning=True)
    
    # 4. Parts Catalog Tests
    print_section("PARTS CATALOG API TESTS")
    parts = test_get_parts()
    test_get_parts_with_filters()
    
    if parts and len(parts) > 0:
        part_id = parts[0]["id"]
        test_get_part_by_id(part_id)
    else:
        log_test("Parts Tests", False, "No parts found in database", is_warning=True)
    
    # 5. Customer Inquiries Tests
    print_section("CUSTOMER INQUIRIES API TESTS")
    inquiry_id = test_create_inquiry()
    inquiries = test_get_inquiries(sales_token)
    
    if inquiry_id:
        test_update_inquiry(sales_token, inquiry_id)
    elif inquiries and len(inquiries) > 0:
        test_update_inquiry(sales_token, inquiries[0]["id"])
    
    # Test RBAC
    test_customer_cannot_access_inquiries(customer_token)
    
    # 6. Dashboard Stats Tests
    print_section("DASHBOARD STATS API TESTS")
    test_dashboard_stats(sales_token, "Sales Team")
    test_dashboard_stats(customer_token, "Customer")
    
    # 7. Scraping Tests
    print_section("SCRAPING API TESTS (Sales Team)")
    test_trigger_scraping(sales_token)
    test_get_scraping_logs(sales_token)
    test_customer_cannot_trigger_scraping(customer_token)
    
    # Print Summary
    print_section("TEST SUMMARY")
    print(f"✅ Passed: {len(test_results['passed'])}")
    print(f"❌ Failed: {len(test_results['failed'])}")
    print(f"⚠️  Warnings: {len(test_results['warnings'])}")
    
    if test_results['failed']:
        print("\n❌ FAILED TESTS:")
        for failure in test_results['failed']:
            print(f"  {failure}")
    
    if test_results['warnings']:
        print("\n⚠️  WARNINGS:")
        for warning in test_results['warnings']:
            print(f"  {warning}")
    
    print("\n" + "="*80)
    if len(test_results['failed']) == 0:
        print("  ✅ ALL CRITICAL TESTS PASSED!")
    else:
        print(f"  ❌ {len(test_results['failed'])} TEST(S) FAILED")
    print("="*80 + "\n")
    
    return len(test_results['failed']) == 0

if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
