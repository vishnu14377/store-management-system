#!/usr/bin/env python3
"""
Script to populate the database with sample data via API calls
"""
import requests
import random
import json

API_BASE = "https://example.com/api"

def get_auth_token():
    """Get authentication token"""
    login_data = {
        "username": "admin_2025",
        "password": "admin123"
    }
    
    response = requests.post(f"{API_BASE}/auth/login", json=login_data)
    if response.status_code == 200:
        return response.json()["access_token"]
    else:
        print("Failed to login, creating admin user first...")
        # Create admin user
        register_data = {
            "username": "admin_2025",
            "password": "admin123",
            "role": "admin"
        }
        
        reg_response = requests.post(f"{API_BASE}/auth/register", json=register_data)
        if reg_response.status_code == 200:
            # Now login
            response = requests.post(f"{API_BASE}/auth/login", json=login_data)
            if response.status_code == 200:
                return response.json()["access_token"]
    
    raise Exception("Failed to get authentication token")

def populate_inventory(token):
    """Populate inventory with 6 items"""
    headers = {"Authorization": f"Bearer {token}"}
    
    inventory_items = [
        {
            "brand": "Jack Daniels",
            "size_ml": 750,
            "type": "whiskey",
            "quantity": random.randint(10, 100),
            "reorder_level": 15,
            "price": 45.99
        },
        {
            "brand": "Budweiser",
            "size_ml": 355,
            "type": "beer",
            "quantity": random.randint(10, 100),
            "reorder_level": 20,
            "price": 3.99
        },
        {
            "brand": "Grey Goose",
            "size_ml": 750,
            "type": "vodka",
            "quantity": random.randint(10, 100),
            "reorder_level": 10,
            "price": 55.99
        },
        {
            "brand": "Kendall-Jackson Vintners Reserve",
            "size_ml": 750,
            "type": "wine",
            "quantity": random.randint(10, 100),
            "reorder_level": 12,
            "price": 18.99
        },
        {
            "brand": "Captain Morgan",
            "size_ml": 750,
            "type": "rum",
            "quantity": random.randint(10, 100),
            "reorder_level": 8,
            "price": 24.99
        },
        {
            "brand": "Tanqueray",
            "size_ml": 750,
            "type": "gin",
            "quantity": random.randint(10, 100),
            "reorder_level": 10,
            "price": 32.99
        }
    ]
    
    created_items = []
    for item in inventory_items:
        response = requests.post(f"{API_BASE}/inventory", json=item, headers=headers)
        if response.status_code == 200:
            created_item = response.json()
            created_items.append(created_item)
            print(f"✅ Created: {item['brand']} ({item['type']}) - Quantity: {item['quantity']}")
        else:
            print(f"❌ Failed to create: {item['brand']}")
    
    return created_items

def populate_customers(token):
    """Populate customers"""
    headers = {"Authorization": f"Bearer {token}"}
    
    customers = [
        {
            "mobile_number": "555-0101",
            "name": "John Smith"
        },
        {
            "mobile_number": "555-0102", 
            "name": "Example User"
        }
    ]
    
    created_customers = []
    for customer in customers:
        response = requests.post(f"{API_BASE}/customers", json=customer, headers=headers)
        if response.status_code == 200:
            created_customer = response.json()
            created_customers.append(created_customer)
            print(f"✅ Created customer: {customer['name']} ({customer['mobile_number']})")
        else:
            print(f"❌ Failed to create customer: {customer['name']}")
    
    return created_customers

def create_sample_sales(token, inventory_items, customers):
    """Create some sample sales"""
    headers = {"Authorization": f"Bearer {token}"}
    
    if len(inventory_items) > 0 and len(customers) > 0:
        # Create a sample sale
        sale_data = {
            "customer_mobile": customers[0]["mobile_number"],
            "items": [
                {
                    "inventory_id": inventory_items[0]["id"],
                    "quantity": 2,
                    "price": inventory_items[0]["price"]
                }
            ],
            "points_to_redeem": 0
        }
        
        response = requests.post(f"{API_BASE}/sales", json=sale_data, headers=headers)
        if response.status_code == 200:
            print(f"✅ Created sample sale")
        else:
            print(f"❌ Failed to create sample sale")

def main():
    print("🚀 Populating SpiritStock database with sample data via API...")
    print("=" * 60)
    
    try:
        # Get authentication token
        print("🔑 Getting authentication token...")
        token = get_auth_token()
        print("✅ Authentication successful")
        
        # Populate inventory
        print("\n📦 Creating inventory items...")
        inventory_items = populate_inventory(token)
        print(f"✅ Created {len(inventory_items)} inventory items")
        
        # Populate customers
        print("\n👤 Creating customers...")
        customers = populate_customers(token)
        print(f"✅ Created {len(customers)} customers")
        
        # Create sample sales
        print("\n💰 Creating sample sales...")
        create_sample_sales(token, inventory_items, customers)
        
        print("\n🎉 Sample data population completed!")
        print("=" * 50)
        print("📊 Summary:")
        print(f"   📦 Inventory Items: {len(inventory_items)}")
        print(f"   👤 Customers: {len(customers)}")
        print("\n🔑 Login Credentials:")
        print("   Username: admin_2025")
        print("   Password: admin123")
        print("   Role: Admin")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")

if __name__ == "__main__":
    main()