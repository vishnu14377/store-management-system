#!/usr/bin/env python3
"""
Comprehensive API test suite for SpiritStock SQLite system
"""
import asyncio
import aiohttp
import json
import os
from datetime import datetime

# Backend API URL
BACKEND_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://example.com')
API_URL = f"{BACKEND_URL}/api"

class APITester:
    def __init__(self):
        self.session = None
        self.admin_token = None
        self.test_results = []
        
    async def start_session(self):
        self.session = aiohttp.ClientSession()
        
    async def close_session(self):
        if self.session:
            await self.session.close()
    
    async def test_request(self, method: str, endpoint: str, data=None, headers=None, test_name=""):
        """Make API request and log results"""
        try:
            url = f"{API_URL}{endpoint}"
            
            if headers is None:
                headers = {}
            
            if self.admin_token:
                headers['Authorization'] = f'Bearer {self.admin_token}'
            
            async with self.session.request(method, url, json=data, headers=headers) as response:
                response_data = await response.text()
                try:
                    response_json = json.loads(response_data)
                except:
                    response_json = response_data
                
                success = 200 <= response.status < 300
                self.test_results.append({
                    'test': test_name or f"{method} {endpoint}",
                    'success': success,
                    'status': response.status,
                    'response': response_json if success else f"Error {response.status}: {response_data}"
                })
                
                if success:
                    print(f"✅ {test_name or f'{method} {endpoint}'}")
                else:
                    print(f"❌ {test_name or f'{method} {endpoint}'} - Status: {response.status}")
                
                return success, response_json, response.status
                
        except Exception as e:
            self.test_results.append({
                'test': test_name or f"{method} {endpoint}",
                'success': False,
                'status': 'ERROR',
                'response': str(e)
            })
            print(f"❌ {test_name or f'{method} {endpoint}'} - Error: {e}")
            return False, str(e), 'ERROR'

    async def run_comprehensive_tests(self):
        print("🚀 Starting SpiritStock SQLite API Tests")
        print("=" * 50)
        
        # Test 1: Employee Registration
        success, response, _ = await self.test_request(
            "POST", "/auth/register",
            {"username": "test_admin_sqlite", "password": "TestPass123!", "role": "admin"},
            test_name="Employee Registration"
        )
        
        # Test 2: Employee Login
        success, response, _ = await self.test_request(
            "POST", "/auth/login",
            {"username": "admin_2025", "password": "admin123"},
            test_name="Admin Login"
        )
        
        if success and 'access_token' in response:
            self.admin_token = response['access_token']
            print(f"🔑 Admin token obtained: {self.admin_token[:20]}...")
        
        # Test 3: Get Dashboard Stats
        await self.test_request("GET", "/dashboard/stats", test_name="Dashboard Statistics")
        
        # Test 4: Get Inventory
        success, inventory_data, _ = await self.test_request("GET", "/inventory", test_name="Get Inventory List")
        
        # Test 5: Add New Inventory Item
        new_item_data = {
            "brand": "Test SQLite Beer",
            "size_ml": 355,
            "type": "beer",
            "quantity": 50,
            "reorder_level": 10,
            "price": 4.99
        }
        success, new_item, _ = await self.test_request(
            "POST", "/inventory", new_item_data, test_name="Add New Inventory Item"
        )
        
        # Test 6: Get Customers
        await self.test_request("GET", "/customers", test_name="Get Customers List")
        
        # Test 7: Create Customer
        customer_data = {"mobile_number": "5551111111", "name": "SQLite Test Customer"}
        await self.test_request("POST", "/customers", customer_data, test_name="Create New Customer")
        
        # Test 8: Get Customer by Mobile
        await self.test_request("GET", "/customers/5551111111", test_name="Get Customer by Mobile")
        
        # Test 9: Process Sale
        if success and new_item and 'id' in new_item:
            sale_data = {
                "customer_mobile": "5551111111",
                "items": [
                    {
                        "inventory_id": new_item['id'],
                        "quantity": 2,
                        "price": 4.99
                    }
                ],
                "points_to_redeem": 0
            }
            await self.test_request("POST", "/sales", sale_data, test_name="Process Sale Transaction")
        
        # Test 10: Get Sales History
        await self.test_request("GET", "/sales", test_name="Get Sales History")
        
        # Test 11: Get Stock Alerts
        await self.test_request("GET", "/alerts", test_name="Get Stock Alerts")
        
        # Test 12: Analytics - Top Sellers
        await self.test_request("GET", "/analytics/top-sellers/beer", test_name="Analytics - Top Beer Sellers")
        
        # Test 13: Analytics - Worst Sellers  
        await self.test_request("GET", "/analytics/worst-sellers/beer", test_name="Analytics - Worst Beer Sellers")
        
        # Test 14: Analytics - Other Categories
        await self.test_request("GET", "/analytics/top-sellers/whiskey", test_name="Analytics - Top Whiskey Sellers")
        await self.test_request("GET", "/analytics/top-sellers/vodka", test_name="Analytics - Top Vodka Sellers")
        await self.test_request("GET", "/analytics/top-sellers/wine", test_name="Analytics - Top Wine Sellers")
        
        # Print final results
        print("\n" + "=" * 50)
        print("📊 TEST RESULTS SUMMARY")
        print("=" * 50)
        
        passed = sum(1 for test in self.test_results if test['success'])
        total = len(self.test_results)
        
        print(f"Tests passed: {passed}")
        print(f"Tests failed: {total - passed}")
        print(f"Success rate: {(passed/total)*100:.1f}%")
        
        if passed == total:
            print("🎉 All tests passed! SQLite conversion successful!")
        else:
            print("\n❌ Failed tests:")
            for test in self.test_results:
                if not test['success']:
                    print(f"  - {test['test']}: {test['response']}")
        
        return passed == total

async def main():
    tester = APITester()
    await tester.start_session()
    
    try:
        success = await tester.run_comprehensive_tests()
        return success
    finally:
        await tester.close_session()

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)