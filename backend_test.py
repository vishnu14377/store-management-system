import requests
import sys
import json
from datetime import datetime
import time

class LiquorStoreAPITester:
    def __init__(self, base_url="https://example.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.token = None
        self.user_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.created_items = {
            'employees': [],
            'inventory': [],
            'customers': [],
            'sales': []
        }

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if self.token:
            test_headers['Authorization'] = f'Bearer {self.token}'
        
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    if isinstance(response_data, dict) and len(str(response_data)) < 500:
                        print(f"   Response: {response_data}")
                    elif isinstance(response_data, list):
                        print(f"   Response: List with {len(response_data)} items")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_employee_registration(self):
        """Test employee registration"""
        timestamp = datetime.now().strftime('%H%M%S')
        admin_data = {
            "username": f"admin_{timestamp}",
            "password": "AdminPass123!",
            "role": "admin"
        }
        
        success, response = self.run_test(
            "Employee Registration (Admin)",
            "POST",
            "auth/register",
            200,
            data=admin_data
        )
        
        if success and 'id' in response:
            self.created_items['employees'].append(response['id'])
            return admin_data
        return None

    def test_employee_login(self, username, password):
        """Test employee login"""
        login_data = {"username": username, "password": password}
        
        success, response = self.run_test(
            "Employee Login",
            "POST",
            "auth/login",
            200,
            data=login_data
        )
        
        if success and 'access_token' in response:
            self.token = response['access_token']
            self.user_id = response.get('user_id')
            print(f"   🔑 Token acquired for user: {username}")
            return True
        return False

    def test_inventory_operations(self):
        """Test inventory CRUD operations"""
        # Test GET inventory (should work even if empty)
        success, inventory_list = self.run_test(
            "Get Inventory List",
            "GET",
            "inventory",
            200
        )
        
        # Test POST - Create inventory item
        new_item = {
            "brand": "Test Whiskey",
            "size_ml": 750,
            "type": "whiskey",
            "quantity": 50,
            "reorder_level": 10,
            "price": 29.99
        }
        
        success, response = self.run_test(
            "Create Inventory Item",
            "POST",
            "inventory",
            200,
            data=new_item
        )
        
        item_id = None
        if success and 'id' in response:
            item_id = response['id']
            self.created_items['inventory'].append(item_id)
            
            # Test PUT - Update inventory item
            update_data = {"quantity": 45, "price": 31.99}
            self.run_test(
                "Update Inventory Item",
                "PUT",
                f"inventory/{item_id}",
                200,
                data=update_data
            )
        
        return item_id

    def test_customer_operations(self):
        """Test customer management"""
        # Test GET customers
        success, customers = self.run_test(
            "Get Customers List",
            "GET",
            "customers",
            200
        )
        
        # Test POST - Create customer
        timestamp = datetime.now().strftime('%H%M%S')
        customer_data = {
            "mobile_number": f"555{timestamp}",
            "name": "Test Customer"
        }
        
        success, response = self.run_test(
            "Create Customer",
            "POST",
            "customers",
            200,
            data=customer_data
        )
        
        if success and 'id' in response:
            customer_id = response['id']
            mobile = customer_data['mobile_number']
            self.created_items['customers'].append(customer_id)
            
            # Test GET customer by mobile
            self.run_test(
                "Get Customer by Mobile",
                "GET",
                f"customers/{mobile}",
                200
            )
            
            return customer_id, mobile
        
        return None, None

    def test_sales_operations(self, inventory_id, customer_mobile):
        """Test sales processing"""
        if not inventory_id:
            print("⚠️  Skipping sales test - no inventory item available")
            return None
            
        # Create a sale
        sale_data = {
            "customer_mobile": customer_mobile,
            "items": [
                {
                    "inventory_id": inventory_id,
                    "quantity": 2,
                    "price": 29.99
                }
            ],
            "points_to_redeem": 0
        }
        
        success, response = self.run_test(
            "Create Sale",
            "POST",
            "sales",
            200,
            data=sale_data
        )
        
        sale_id = None
        if success and 'sale_id' in response:
            sale_id = response['sale_id']
            self.created_items['sales'].append(sale_id)
        
        # Test GET sales
        self.run_test(
            "Get Sales List",
            "GET",
            "sales",
            200
        )
        
        return sale_id

    def test_analytics_operations(self):
        """Test analytics endpoints"""
        categories = ['beer', 'wine', 'whiskey', 'vodka']
        
        for category in categories:
            self.run_test(
                f"Get Top Sellers - {category}",
                "GET",
                f"analytics/top-sellers/{category}",
                200
            )
            
            self.run_test(
                f"Get Worst Sellers - {category}",
                "GET",
                f"analytics/worst-sellers/{category}",
                200
            )

    def test_dashboard_stats(self):
        """Test dashboard statistics"""
        self.run_test(
            "Get Dashboard Stats",
            "GET",
            "dashboard/stats",
            200
        )

    def test_alerts_operations(self):
        """Test stock alerts"""
        # Get alerts
        success, alerts = self.run_test(
            "Get Stock Alerts",
            "GET",
            "alerts",
            200
        )
        
        # If there are alerts, try to resolve one
        if success and isinstance(alerts, list) and len(alerts) > 0:
            alert_id = alerts[0].get('id')
            if alert_id:
                self.run_test(
                    "Resolve Stock Alert",
                    "PUT",
                    f"alerts/{alert_id}/resolve",
                    200
                )

    def test_invoice_processing(self):
        """Test invoice processing endpoint"""
        # Create a simple test file content
        test_file_content = b"Test file content for invoice processing"
        
        # Note: This is a simplified test - in reality we'd need actual PDF/Excel files
        print(f"\n🔍 Testing Invoice Processing...")
        print("   ⚠️  Note: This endpoint requires actual file upload, testing basic connectivity")
        
        try:
            url = f"{self.api_url}/invoices/process"
            headers = {}
            if self.token:
                headers['Authorization'] = f'Bearer {self.token}'
            
            # Test with empty request to see if endpoint exists
            response = requests.post(url, headers=headers)
            
            if response.status_code == 422:  # Validation error expected without file
                print("✅ Invoice endpoint accessible (validation error expected without file)")
                self.tests_passed += 1
            else:
                print(f"⚠️  Invoice endpoint returned: {response.status_code}")
            
            self.tests_run += 1
            
        except Exception as e:
            print(f"❌ Invoice processing test failed: {str(e)}")
            self.tests_run += 1

def main():
    print("🚀 Starting Liquor Store Management System API Tests")
    print("=" * 60)
    
    tester = LiquorStoreAPITester()
    
    # Test 1: Login with existing admin_2025 credentials
    print("\n📝 AUTHENTICATION TESTS")
    print("Testing with existing admin credentials: admin_2025/admin123")
    
    if not tester.test_employee_login("admin_2025", "admin123"):
        print("❌ Admin login failed. Let's try creating the admin user first...")
        
        # Try to register the admin user
        admin_data = {
            "username": "admin_2025",
            "password": "admin123",
            "role": "admin"
        }
        
        success, response = tester.run_test(
            "Create Admin User (admin_2025)",
            "POST",
            "auth/register",
            200,
            data=admin_data
        )
        
        if success:
            # Now try to login again
            if not tester.test_employee_login("admin_2025", "admin123"):
                print("❌ Admin login still failed after registration")
                return 1
        else:
            print("❌ Failed to create admin user, stopping tests")
            return 1
    
    # Test 3: Inventory Operations
    print("\n📦 INVENTORY TESTS")
    inventory_id = tester.test_inventory_operations()
    
    # Test 4: Customer Operations
    print("\n👥 CUSTOMER TESTS")
    customer_id, customer_mobile = tester.test_customer_operations()
    
    # Test 5: Sales Operations
    print("\n💰 SALES TESTS")
    sale_id = tester.test_sales_operations(inventory_id, customer_mobile)
    
    # Test 6: Analytics
    print("\n📊 ANALYTICS TESTS")
    tester.test_analytics_operations()
    
    # Test 7: Dashboard Stats
    print("\n📈 DASHBOARD TESTS")
    tester.test_dashboard_stats()
    
    # Test 8: Alerts
    print("\n🚨 ALERTS TESTS")
    tester.test_alerts_operations()
    
    # Test 9: Invoice Processing
    print("\n📄 INVOICE PROCESSING TESTS")
    tester.test_invoice_processing()
    
    # Print final results
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Total tests run: {tester.tests_run}")
    print(f"Tests passed: {tester.tests_passed}")
    print(f"Tests failed: {tester.tests_run - tester.tests_passed}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run*100):.1f}%")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("⚠️  Some tests failed. Check the details above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())