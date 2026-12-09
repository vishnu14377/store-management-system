#!/usr/bin/env python3
"""
Create the SQLite schema and insert sample data (used by scripts/setup.sh and
scripts/reset_db.sh). Run from the repository root.

Demo logins created here:
  admin_2025 / admin123  (admin)
  employee01 / emp123    (employee)
"""
import asyncio
import uuid
from datetime import datetime, timezone
import random
from passlib.context import CryptContext
from backend.database import db

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

async def create_sample_data():
    """Create sample data for the liquor store"""
    
    # Initialize database first
    await db.init_database()
    
    print("🗄️  Creating sample data for SpiritStock...")
    
    # Sample employees
    employees = [
        {
            'id': str(uuid.uuid4()),
            'username': 'admin_2025',
            'password_hash': pwd_context.hash('admin123'),
            'role': 'admin',
            'created_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'username': 'employee01',
            'password_hash': pwd_context.hash('emp123'),
            'role': 'employee', 
            'created_at': datetime.now(timezone.utc).isoformat()
        }
    ]
    
    # Sample inventory with random quantities 10-100
    inventory_items = [
        {
            'id': str(uuid.uuid4()),
            'brand': 'Jack Daniels',
            'size_ml': 750,
            'type': 'whiskey',
            'quantity': random.randint(10, 100),
            'reorder_level': 15,
            'price': 42.99,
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
            'price': 2.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'brand': 'Absolut Vodka',
            'size_ml': 750,
            'type': 'vodka',
            'quantity': random.randint(10, 100),
            'reorder_level': 12,
            'price': 28.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'brand': 'Kendall-Jackson Chardonnay',
            'size_ml': 750,
            'type': 'wine',
            'quantity': random.randint(10, 100),
            'reorder_level': 10,
            'price': 18.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'brand': 'Captain Morgan Rum',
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
            'brand': 'Bombay Sapphire Gin',
            'size_ml': 750,
            'type': 'gin',
            'quantity': random.randint(10, 100),
            'reorder_level': 6,
            'price': 32.99,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        }
    ]
    
    # Sample customers
    customers = [
        {
            'id': str(uuid.uuid4()),
            'mobile_number': '5551234567',
            'name': 'John Smith',
            'points_balance': 150,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        },
        {
            'id': str(uuid.uuid4()),
            'mobile_number': '5559876543',
            'name': 'Jane Doe',
            'points_balance': 75,
            'created_at': datetime.now(timezone.utc).isoformat(),
            'updated_at': datetime.now(timezone.utc).isoformat()
        }
    ]
    
    # Insert employees
    for emp in employees:
        await db.execute_write(
            "INSERT INTO employees (id, username, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
            (emp['id'], emp['username'], emp['password_hash'], emp['role'], emp['created_at'])
        )
    print(f"✅ Created {len(employees)} employees")
    
    # Insert inventory
    for item in inventory_items:
        await db.execute_write(
            "INSERT INTO inventory (id, brand, size_ml, type, quantity, reorder_level, price, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (item['id'], item['brand'], item['size_ml'], item['type'], item['quantity'], 
             item['reorder_level'], item['price'], item['created_at'], item['updated_at'])
        )
    print(f"✅ Created {len(inventory_items)} inventory items with quantities 10-100")
    
    # Insert customers
    for customer in customers:
        await db.execute_write(
            "INSERT INTO customers (id, mobile_number, name, points_balance, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (customer['id'], customer['mobile_number'], customer['name'], customer['points_balance'],
             customer['created_at'], customer['updated_at'])
        )
    print(f"✅ Created {len(customers)} customers")
    
    # Create sample sales
    sale_id = str(uuid.uuid4())
    sale_date = datetime.now(timezone.utc).isoformat()
    
    await db.execute_write(
        "INSERT INTO sales (id, customer_id, total_amount, points_earned, points_redeemed, date, employee_id) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (sale_id, customers[0]['id'], 45.98, 40, 0, sale_date, employees[0]['id'])
    )
    
    # Add sale items
    await db.execute_write(
        "INSERT INTO sale_items (id, sale_id, inventory_id, quantity, price) VALUES (?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), sale_id, inventory_items[0]['id'], 1, 42.99)
    )
    await db.execute_write(
        "INSERT INTO sale_items (id, sale_id, inventory_id, quantity, price) VALUES (?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), sale_id, inventory_items[1]['id'], 1, 2.99)
    )
    
    print("✅ Created sample sale with items")
    
    print("\n🎉 Sample data creation completed!")
    print(f"📊 Database created at: {db.db_path}")
    print("\n📝 Demo logins:")
    print("  admin_2025 / admin123  (admin)")
    print("  employee01 / emp123    (employee)")
    
    # Display inventory quantities
    inventory_data = await db.execute_query("SELECT brand, quantity FROM inventory")
    print(f"\n📦 Inventory quantities (random 10-100):")
    for item in inventory_data:
        print(f"  {item['brand']}: {item['quantity']} units")

async def main():
    await create_sample_data()

if __name__ == "__main__":
    asyncio.run(main())