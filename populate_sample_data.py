#!/usr/bin/env python3
"""
Script to populate the SQLite database with sample data for testing
"""
import asyncio
import sys
import uuid
import random
from datetime import datetime, timezone
from pathlib import Path
from passlib.context import CryptContext

# Make backend/database.py importable when run from any directory
sys.path.insert(0, str(Path(__file__).resolve().parent / 'backend'))
from database import db  # noqa: E402

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password):
    return pwd_context.hash(password)

async def populate_sample_data():
    """Populate database with sample data"""
    print("🔄 Initializing database...")
    await db.init_database()
    
    # Clear existing data first
    print("🧹 Clearing existing data...")
    await db.execute_write("DELETE FROM sale_items")
    await db.execute_write("DELETE FROM sales")
    await db.execute_write("DELETE FROM stock_alerts")
    await db.execute_write("DELETE FROM customers")
    await db.execute_write("DELETE FROM inventory")
    await db.execute_write("DELETE FROM employees")
    
    print("👥 Creating sample employees...")
    
    # Create admin_2025 user as required
    admin_employee = {
        'id': str(uuid.uuid4()),
        'username': 'admin_2025',
        'password_hash': get_password_hash('admin123'),
        'role': 'admin',
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    
    # Create a second employee
    employee_2 = {
        'id': str(uuid.uuid4()),
        'username': 'employee01',
        'password_hash': get_password_hash('emp123'),
        'role': 'employee',
        'created_at': datetime.now(timezone.utc).isoformat()
    }
    
    employees = [admin_employee, employee_2]
    
    for emp in employees:
        await db.execute_write(
            "INSERT INTO employees (id, username, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (emp['id'], emp['username'], emp['password_hash'], emp['role'], emp['created_at'])
        )
    
    print(f"✅ Created {len(employees)} employees")
    
    print("📦 Creating sample inventory (6 items with quantities 10-100)...")
    
    # Create 6 inventory items with random quantities between 10-100
    inventory_items = [
        {
            'id': str(uuid.uuid4()),
            'brand': 'Jack Daniels',
            'size_ml': 750,
            'type': 'whiskey',
            'quantity': random.randint(10, 100),
            'reorder_level': 15,
            'price': 45.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'brand': 'Budweiser',
            'size_ml': 355,
            'type': 'beer',
            'quantity': random.randint(10, 100),
            'reorder_level': 20,
            'price': 3.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'brand': 'Grey Goose',
            'size_ml': 750,
            'type': 'vodka',
            'quantity': random.randint(10, 100),
            'reorder_level': 10,
            'price': 55.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'brand': 'Kendall-Jackson Vintners Reserve',
            'size_ml': 750,
            'type': 'wine',
            'quantity': random.randint(10, 100),
            'reorder_level': 12,
            'price': 18.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'brand': 'Captain Morgan',
            'size_ml': 750,
            'type': 'rum',
            'quantity': random.randint(10, 100),
            'reorder_level': 8,
            'price': 24.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'brand': 'Tanqueray',
            'size_ml': 750,
            'type': 'gin',
            'quantity': random.randint(10, 100),
            'reorder_level': 10,
            'price': 32.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        }
    ]
    
    for item in inventory_items:
        await db.execute_write(
            "INSERT INTO inventory (id, brand, size_ml, type, quantity, reorder_level, price, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (item['id'], item['brand'], item['size_ml'], item['type'], item['quantity'], 
             item['reorder_level'], item['price'], item['created_at'], item['updated_at'])
        )
        print(f"   📦 {item['brand']} ({item['type']}) - Quantity: {item['quantity']}")
    
    print(f"✅ Created {len(inventory_items)} inventory items")
    
    print("👤 Creating sample customers...")
    
    # Create 2 customers as required
    customers = [
        {
            'id': str(uuid.uuid4()),
            'mobile_number': '555-0101',
            'name': 'John Smith',
            'points_balance': 150,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'mobile_number': '555-0102',
            'name': 'Example User',
            'points_balance': 75,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        }
    ]
    
    for customer in customers:
        await db.execute_write(
            "INSERT INTO customers (id, mobile_number, name, points_balance, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (customer['id'], customer['mobile_number'], customer['name'], customer['points_balance'],
             customer['created_at'], customer['updated_at'])
        )
        print(f"   👤 {customer['name']} ({customer['mobile_number']}) - Points: {customer['points_balance']}")
    
    print(f"✅ Created {len(customers)} customers")
    
    print("💰 Creating sample sales data...")
    
    # Create a few sample sales
    sample_sales = [
        {
            'id': str(uuid.uuid4()),
            'customer_id': customers[0]['id'],
            'total_amount': 49.98,
            'points_earned': 40,
            'points_redeemed': 0,
            'date': datetime.now(timezone.utc).isoformat(),
            'employee_id': admin_employee['id'],
            'pos_transaction_id': None
        },
        {
            'id': str(uuid.uuid4()),
            'customer_id': customers[1]['id'],
            'total_amount': 24.99,
            'points_earned': 20,
            'points_redeemed': 10,
            'date': datetime.now(timezone.utc).isoformat(),
            'employee_id': employee_2['id'],
            'pos_transaction_id': None
        }
    ]
    
    for sale in sample_sales:
        await db.execute_write(
            "INSERT INTO sales (id, customer_id, total_amount, points_earned, points_redeemed, date, employee_id, pos_transaction_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (sale['id'], sale['customer_id'], sale['total_amount'], sale['points_earned'],
             sale['points_redeemed'], sale['date'], sale['employee_id'], sale['pos_transaction_id'])
        )
        
        # Create sample sale items
        if sale == sample_sales[0]:  # First sale - 2 beers
            sale_item = {
                'id': str(uuid.uuid4()),
                'sale_id': sale['id'],
                'inventory_id': inventory_items[1]['id'],  # Budweiser
                'quantity': 2,
                'price': 3.99
            }
        else:  # Second sale - 1 rum
            sale_item = {
                'id': str(uuid.uuid4()),
                'sale_id': sale['id'],
                'inventory_id': inventory_items[4]['id'],  # Captain Morgan
                'quantity': 1,
                'price': 24.99
            }
        
        await db.execute_write(
            "INSERT INTO sale_items (id, sale_id, inventory_id, quantity, price) VALUES (?, ?, ?, ?, ?)",
            (sale_item['id'], sale_item['sale_id'], sale_item['inventory_id'], 
             sale_item['quantity'], sale_item['price'])
        )
    
    print(f"✅ Created {len(sample_sales)} sample sales with items")
    
    print("\n🎉 Sample data population completed!")
    print("=" * 50)
    print("📊 Summary:")
    print(f"   👥 Employees: {len(employees)}")
    print(f"   📦 Inventory Items: {len(inventory_items)}")
    print(f"   👤 Customers: {len(customers)}")
    print(f"   💰 Sales: {len(sample_sales)}")
    print("\n🔑 Demo logins:")
    print("   admin_2025 / admin123  (admin)")
    print("   employee01 / emp123    (employee)")

if __name__ == "__main__":
    asyncio.run(populate_sample_data())