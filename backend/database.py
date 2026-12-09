import aiosqlite
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator, Optional, List, Dict, Any
from dotenv import load_dotenv

# Load backend/.env before reading DATABASE_URL so a value set there takes effect
# for every importer (the API server and the seed scripts). Variables already
# exported in the shell win over the file.
load_dotenv(Path(__file__).parent / '.env')

DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///./liquor_store.db')
DB_FILE = DATABASE_URL.replace('sqlite:///', '')

class Database:
    def __init__(self, db_path: str = DB_FILE):
        self.db_path = db_path
        
    async def init_database(self):
        """Initialize database with all required tables"""
        async with aiosqlite.connect(self.db_path) as db:
            # Enable foreign keys
            await db.execute("PRAGMA foreign_keys = ON")
            
            # Employees table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS employees (
                    id TEXT PRIMARY KEY,
                    username TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    role TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            
            # Inventory table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS inventory (
                    id TEXT PRIMARY KEY,
                    brand TEXT NOT NULL,
                    size_ml INTEGER NOT NULL,
                    type TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    reorder_level INTEGER NOT NULL,
                    price REAL NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            
            # Customers table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS customers (
                    id TEXT PRIMARY KEY,
                    mobile_number TEXT UNIQUE NOT NULL,
                    name TEXT,
                    points_balance INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            
            # Sales table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS sales (
                    id TEXT PRIMARY KEY,
                    customer_id TEXT,
                    total_amount REAL NOT NULL,
                    points_earned INTEGER DEFAULT 0,
                    points_redeemed INTEGER DEFAULT 0,
                    date TEXT NOT NULL,
                    employee_id TEXT NOT NULL,
                    pos_transaction_id TEXT,
                    FOREIGN KEY (customer_id) REFERENCES customers (id),
                    FOREIGN KEY (employee_id) REFERENCES employees (id)
                )
            """)
            
            # Sale items table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS sale_items (
                    id TEXT PRIMARY KEY,
                    sale_id TEXT NOT NULL,
                    inventory_id TEXT NOT NULL,
                    quantity INTEGER NOT NULL,
                    price REAL NOT NULL,
                    FOREIGN KEY (sale_id) REFERENCES sales (id),
                    FOREIGN KEY (inventory_id) REFERENCES inventory (id)
                )
            """)
            
            # Stock alerts table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS stock_alerts (
                    id TEXT PRIMARY KEY,
                    inventory_id TEXT NOT NULL,
                    alert_type TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    resolved_at TEXT,
                    FOREIGN KEY (inventory_id) REFERENCES inventory (id)
                )
            """)
            
            # Create indexes for better performance
            await db.execute("CREATE INDEX IF NOT EXISTS idx_inventory_type ON inventory(type)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(date)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_customers_mobile ON customers(mobile_number)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_sale_items_sale_id ON sale_items(sale_id)")
            await db.execute("CREATE INDEX IF NOT EXISTS idx_stock_alerts_resolved ON stock_alerts(resolved_at)")
            
            await db.commit()
    
    async def execute_query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """Execute a SELECT query and return results as list of dictionaries"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(query, params)
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
    
    async def execute_one(self, query: str, params: tuple = ()) -> Optional[Dict[str, Any]]:
        """Execute a SELECT query and return first result as dictionary"""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(query, params)
            row = await cursor.fetchone()
            return dict(row) if row else None
    
    async def execute_write(self, query: str, params: tuple = ()) -> int:
        """Execute INSERT/UPDATE/DELETE query and return affected rows"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(query, params)
            await db.commit()
            return cursor.rowcount
    
    async def execute_many(self, query: str, params_list: List[tuple]) -> int:
        """Execute multiple INSERT/UPDATE/DELETE queries"""
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.executemany(query, params_list)
            await db.commit()
            return cursor.rowcount

    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[aiosqlite.Connection]:
        """Run several statements on one connection as a single transaction.

        BEGIN IMMEDIATE takes the write lock up front, so reads made inside the
        block (for example a points balance) cannot change before the commit.
        Any exception rolls back every statement executed in the block.
        """
        async with aiosqlite.connect(self.db_path) as conn:
            conn.row_factory = aiosqlite.Row
            await conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                await conn.rollback()
                raise
            await conn.commit()

# Global database instance
db = Database()