#!/bin/bash

echo "🚀 Setting up SpiritStock Development Environment..."

# Create scripts directory if it doesn't exist
mkdir -p scripts

# Make script executable
chmod +x scripts/setup.sh
chmod +x scripts/reset_db.sh

# Install backend dependencies
echo "📦 Installing Python dependencies..."
cd backend
pip install -r requirements.txt
cd ..

# Install frontend dependencies
echo "📦 Installing Node.js dependencies..."
cd frontend
yarn install
cd ..

# Create backend/.env with a random JWT signing key (the server refuses to start without one)
if [ ! -f backend/.env ]; then
    echo "🔑 Creating backend/.env with a random JWT_SECRET_KEY..."
    python3 - <<'PY'
import secrets
from pathlib import Path

template = Path("backend/.env.example").read_text()
key_line = "JWT_SECRET_KEY=" + secrets.token_urlsafe(32) + "\n"
Path("backend/.env").write_text(template.replace("JWT_SECRET_KEY=\n", key_line, 1))
PY
fi

# Initialize database
echo "🗄️  Initializing SQLite database..."
python migrate_to_sqlite.py

# Move database to backend directory
if [ -f "liquor_store.db" ]; then
    mv liquor_store.db backend/
    echo "✅ Database moved to backend directory"
fi

# Verify database
echo "🔍 Verifying database setup..."
cd backend
python3 -c "
import asyncio
import aiosqlite
import os

async def verify_setup():
    if not os.path.exists('liquor_store.db'):
        print('❌ Database file not found!')
        return False
    
    try:
        async with aiosqlite.connect('liquor_store.db') as db:
            # Check tables
            async with db.execute(\"SELECT name FROM sqlite_master WHERE type='table'\") as cursor:
                tables = await cursor.fetchall()
                table_names = [t[0] for t in tables]
                required_tables = ['employees', 'inventory', 'customers', 'sales', 'sale_items', 'stock_alerts']
                
                print('📋 Database tables:')
                for table in table_names:
                    print(f'  ✅ {table}')
                
                if all(table in table_names for table in required_tables):
                    print('✅ All required tables created successfully!')
                else:
                    print('❌ Some required tables are missing!')
                    return False
            
            # Check default users
            db.row_factory = aiosqlite.Row
            async with db.execute('SELECT username, role FROM employees') as cursor:
                users = await cursor.fetchall()
                print('\\n👥 Default users:')
                for user in users:
                    print(f'  - {user[0]} ({user[1]})')
                
                if len(users) >= 2:
                    print('✅ Default users created successfully!')
                    return True
                else:
                    print('❌ Default users not found!')
                    return False
                    
    except Exception as e:
        print(f'❌ Database verification failed: {e}')
        return False

result = asyncio.run(verify_setup())
if result:
    print('\\n🎉 Database setup completed successfully!')
    print('\\n📋 Next steps:')
    print('1. Press Ctrl+Shift+P in VS Code')
    print('2. Run Task: \"Start Backend\"')
    print('3. Run Task: \"Start Frontend\"')
    print('4. Open http://localhost:3000')
    print('\\nDemo logins: admin_2025 / admin123 (admin), employee01 / emp123 (employee)')
else:
    print('\\n❌ Setup failed! Please check the errors above.')
"

echo ""
echo "🎉 Setup completed! You can now:"
echo "1. Use VS Code tasks to start backend/frontend"
echo "2. Use F5 to debug"
echo "3. Access the app at http://localhost:3000"
echo ""
echo "Demo logins:"
echo "  admin_2025 / admin123  (admin)"
echo "  employee01 / emp123    (employee)"