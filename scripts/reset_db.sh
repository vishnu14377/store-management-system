#!/bin/bash

echo "🔄 Resetting SpiritStock database..."

# Remove existing database
if [ -f "backend/liquor_store.db" ]; then
    rm backend/liquor_store.db
    echo "🗑️  Removed existing database"
fi

if [ -f "liquor_store.db" ]; then
    rm liquor_store.db
    echo "🗑️  Removed database from root"
fi

# Recreate database
echo "🏗️  Creating fresh database..."
python migrate_to_sqlite.py

# Move to backend directory
if [ -f "liquor_store.db" ]; then
    mv liquor_store.db backend/
    echo "✅ Database created and moved to backend/"
fi

# Verify new database
cd backend
python3 -c "
import asyncio
import aiosqlite

async def verify_reset():
    async with aiosqlite.connect('liquor_store.db') as db:
        db.row_factory = aiosqlite.Row
        async with db.execute('SELECT username, role FROM employees') as cursor:
            users = await cursor.fetchall()
            print('👥 Fresh database users:')
            for user in users:
                print(f'  - {user[0]} ({user[1]})')

asyncio.run(verify_reset())
"

echo ""
echo "✅ Database reset completed!"
echo "Demo logins: admin_2025 / admin123 (admin), employee01 / emp123 (employee)"