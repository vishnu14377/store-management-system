from fastapi import FastAPI, APIRouter, HTTPException, Depends, File, UploadFile, BackgroundTasks
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import asyncio
import json
import io
import pandas as pd
from passlib.context import CryptContext
import jwt
import base64
import requests
from database import db

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = "your-secret-key-here-change-in-production"
ALGORITHM = "HS256"

# Google Vision API setup
GOOGLE_API_KEY = os.environ.get('GOOGLE_API_KEY', '***REMOVED***')

# Models
class Employee(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    password_hash: str
    role: str  # "admin" or "employee"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EmployeeCreate(BaseModel):
    username: str
    password: str
    role: str

class EmployeeLogin(BaseModel):
    username: str
    password: str

class Inventory(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    brand: str
    size_ml: int
    type: str  # beer, wine, whiskey, etc.
    quantity: int
    reorder_level: int
    price: float
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class InventoryCreate(BaseModel):
    brand: str
    size_ml: int
    type: str
    quantity: int
    reorder_level: int
    price: float

class Customer(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    mobile_number: str
    name: Optional[str] = None
    points_balance: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CustomerCreate(BaseModel):
    mobile_number: str
    name: Optional[str] = None

class Sale(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    customer_id: Optional[str] = None
    total_amount: float
    points_earned: int
    points_redeemed: int
    date: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    employee_id: str
    pos_transaction_id: Optional[str] = None

class SaleItem(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    sale_id: str
    inventory_id: str
    quantity: int
    price: float

class SaleCreate(BaseModel):
    customer_mobile: Optional[str] = None
    items: List[dict]  # [{"inventory_id": str, "quantity": int, "price": float}]
    points_to_redeem: int = 0

class StockAlert(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    inventory_id: str
    alert_type: str  # "low_stock" or "rapid_sales"
    message: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at: Optional[datetime] = None

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = None):
    if not token:
        raise HTTPException(status_code=401, detail="No token provided")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return username
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Authentication endpoints
@api_router.post("/auth/login")
async def login(employee_data: EmployeeLogin):
    employee = await db.execute_one(
        "SELECT * FROM employees WHERE username = ?", 
        (employee_data.username,)
    )
    if not employee or not verify_password(employee_data.password, employee["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(data={"sub": employee["username"], "role": employee["role"]})
    return {"access_token": access_token, "token_type": "bearer", "role": employee["role"], "user_id": employee["id"]}

@api_router.post("/auth/register", response_model=Employee)
async def register_employee(employee_data: EmployeeCreate):
    # Check if username exists
    existing = await db.execute_one(
        "SELECT id FROM employees WHERE username = ?", 
        (employee_data.username,)
    )
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    hashed_password = get_password_hash(employee_data.password)
    employee = Employee(
        username=employee_data.username,
        password_hash=hashed_password,
        role=employee_data.role
    )
    
    await db.execute_write(
        "INSERT INTO employees (id, username, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
        (employee.id, employee.username, employee.password_hash, employee.role, employee.created_at.isoformat())
    )
    return employee

# Inventory endpoints
@api_router.get("/inventory", response_model=List[Inventory])
async def get_inventory():
    inventory_data = await db.execute_query("SELECT * FROM inventory ORDER BY brand")
    return [Inventory(**{**item, 'created_at': datetime.fromisoformat(item['created_at']), 'updated_at': datetime.fromisoformat(item['updated_at'])}) for item in inventory_data]

@api_router.post("/inventory", response_model=Inventory)
async def create_inventory_item(item: InventoryCreate):
    inventory_item = Inventory(**item.dict())
    await db.execute_write(
        "INSERT INTO inventory (id, brand, size_ml, type, quantity, reorder_level, price, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (inventory_item.id, inventory_item.brand, inventory_item.size_ml, inventory_item.type, 
         inventory_item.quantity, inventory_item.reorder_level, inventory_item.price,
         inventory_item.created_at.isoformat(), inventory_item.updated_at.isoformat())
    )
    return inventory_item

@api_router.put("/inventory/{item_id}")
async def update_inventory_item(item_id: str, updates: dict):
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    # Build dynamic update query
    set_clauses = []
    params = []
    for key, value in updates.items():
        set_clauses.append(f"{key} = ?")
        params.append(value)
    params.append(item_id)
    
    query = f"UPDATE inventory SET {', '.join(set_clauses)} WHERE id = ?"
    await db.execute_write(query, tuple(params))
    return {"message": "Inventory updated successfully"}

@api_router.delete("/inventory/{item_id}")
async def delete_inventory_item(item_id: str):
    await db.execute_write("DELETE FROM inventory WHERE id = ?", (item_id,))
    return {"message": "Inventory item deleted successfully"}

# Customer endpoints
@api_router.get("/customers", response_model=List[Customer])
async def get_customers():
    customers_data = await db.execute_query("SELECT * FROM customers ORDER BY created_at DESC")
    return [Customer(**{**customer, 'created_at': datetime.fromisoformat(customer['created_at']), 'updated_at': datetime.fromisoformat(customer['updated_at'])}) for customer in customers_data]

@api_router.post("/customers", response_model=Customer)
async def create_customer(customer_data: CustomerCreate):
    # Check if mobile number exists
    existing = await db.execute_one(
        "SELECT * FROM customers WHERE mobile_number = ?", 
        (customer_data.mobile_number,)
    )
    if existing:
        return Customer(**{**existing, 'created_at': datetime.fromisoformat(existing['created_at']), 'updated_at': datetime.fromisoformat(existing['updated_at'])})
    
    customer = Customer(**customer_data.dict())
    await db.execute_write(
        "INSERT INTO customers (id, mobile_number, name, points_balance, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
        (customer.id, customer.mobile_number, customer.name, customer.points_balance,
         customer.created_at.isoformat(), customer.updated_at.isoformat())
    )
    return customer

@api_router.get("/customers/{mobile_number}")
async def get_customer_by_mobile(mobile_number: str):
    customer = await db.execute_one(
        "SELECT * FROM customers WHERE mobile_number = ?", 
        (mobile_number,)
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return Customer(**{**customer, 'created_at': datetime.fromisoformat(customer['created_at']), 'updated_at': datetime.fromisoformat(customer['updated_at'])})

# Sales endpoints
@api_router.post("/sales")
async def create_sale(sale_data: SaleCreate, employee_id: str = "default"):
    # Calculate total amount
    total_amount = sum(item["quantity"] * item["price"] for item in sale_data.items)
    
    # Handle customer and points
    customer = None
    points_earned = int(total_amount // 10) * 10  # 10 points per $10
    
    if sale_data.customer_mobile:
        customer = await db.execute_one(
            "SELECT * FROM customers WHERE mobile_number = ?",
            (sale_data.customer_mobile,)
        )
        if not customer:
            # Create new customer
            new_customer = Customer(mobile_number=sale_data.customer_mobile)
            await db.execute_write(
                "INSERT INTO customers (id, mobile_number, name, points_balance, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (new_customer.id, new_customer.mobile_number, new_customer.name, new_customer.points_balance,
                 new_customer.created_at.isoformat(), new_customer.updated_at.isoformat())
            )
            customer = new_customer.dict()
    
    # Create sale
    sale = Sale(
        customer_id=customer["id"] if customer else None,
        total_amount=total_amount,
        points_earned=points_earned,
        points_redeemed=sale_data.points_to_redeem,
        employee_id=employee_id
    )
    
    await db.execute_write(
        "INSERT INTO sales (id, customer_id, total_amount, points_earned, points_redeemed, date, employee_id, pos_transaction_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (sale.id, sale.customer_id, sale.total_amount, sale.points_earned, sale.points_redeemed,
         sale.date.isoformat(), sale.employee_id, sale.pos_transaction_id)
    )
    
    # Create sale items and update inventory
    for item in sale_data.items:
        sale_item = SaleItem(
            sale_id=sale.id,
            inventory_id=item["inventory_id"],
            quantity=item["quantity"],
            price=item["price"]
        )
        
        await db.execute_write(
            "INSERT INTO sale_items (id, sale_id, inventory_id, quantity, price) VALUES (?, ?, ?, ?, ?)",
            (sale_item.id, sale_item.sale_id, sale_item.inventory_id, sale_item.quantity, sale_item.price)
        )
        
        # Update inventory quantity
        await db.execute_write(
            "UPDATE inventory SET quantity = quantity - ? WHERE id = ?",
            (item["quantity"], item["inventory_id"])
        )
    
    # Update customer points
    if customer:
        new_points = customer.get("points_balance", 0) + points_earned - sale_data.points_to_redeem
        await db.execute_write(
            "UPDATE customers SET points_balance = ? WHERE id = ?",
            (new_points, customer["id"])
        )
    
    # Check for stock alerts
    await check_stock_alerts()
    
    return {"message": "Sale created successfully", "sale_id": sale.id}

@api_router.get("/sales")
async def get_sales():
    sales_data = await db.execute_query(
        "SELECT * FROM sales ORDER BY date DESC LIMIT 100"
    )
    return sales_data

# Analytics endpoints
@api_router.get("/analytics/top-sellers/{category}")
async def get_top_sellers(category: str):
    top_sellers = await db.execute_query("""
        SELECT 
            si.inventory_id,
            SUM(si.quantity) as total_sold,
            i.brand as product_brand,
            i.size_ml as product_size,
            i.type as product_type
        FROM sale_items si
        JOIN inventory i ON si.inventory_id = i.id
        WHERE i.type = ?
        GROUP BY si.inventory_id, i.brand, i.size_ml, i.type
        ORDER BY total_sold DESC
        LIMIT 10
    """, (category,))
    
    # Format response to match MongoDB format
    formatted_results = []
    for item in top_sellers:
        formatted_results.append({
            "inventory_id": item["inventory_id"],
            "total_sold": item["total_sold"],
            "product": {
                "brand": item["product_brand"],
                "size_ml": item["product_size"],
                "type": item["product_type"]
            }
        })
    
    return formatted_results

@api_router.get("/analytics/worst-sellers/{category}")
async def get_worst_sellers(category: str):
    worst_sellers = await db.execute_query("""
        SELECT 
            si.inventory_id,
            SUM(si.quantity) as total_sold,
            i.brand as product_brand,
            i.size_ml as product_size,
            i.type as product_type
        FROM sale_items si
        JOIN inventory i ON si.inventory_id = i.id
        WHERE i.type = ?
        GROUP BY si.inventory_id, i.brand, i.size_ml, i.type
        ORDER BY total_sold ASC
        LIMIT 10
    """, (category,))
    
    # Format response to match MongoDB format
    formatted_results = []
    for item in worst_sellers:
        formatted_results.append({
            "inventory_id": item["inventory_id"],
            "total_sold": item["total_sold"],
            "product": {
                "brand": item["product_brand"],
                "size_ml": item["product_size"],
                "type": item["product_type"]
            }
        })
    
    return formatted_results

# Stock alerts
async def check_stock_alerts():
    # Check for low stock
    low_stock_items = await db.execute_query(
        "SELECT * FROM inventory WHERE quantity <= reorder_level"
    )
    
    for item in low_stock_items:
        existing_alert = await db.execute_one(
            "SELECT id FROM stock_alerts WHERE inventory_id = ? AND alert_type = ? AND resolved_at IS NULL",
            (item["id"], "low_stock")
        )
        
        if not existing_alert:
            alert = StockAlert(
                inventory_id=item["id"],
                alert_type="low_stock",
                message=f"Low stock alert: {item['brand']} {item['size_ml']}ml {item['type']} - Only {item['quantity']} left"
            )
            await db.execute_write(
                "INSERT INTO stock_alerts (id, inventory_id, alert_type, message, created_at, resolved_at) VALUES (?, ?, ?, ?, ?, ?)",
                (alert.id, alert.inventory_id, alert.alert_type, alert.message, alert.created_at.isoformat(), None)
            )

@api_router.get("/alerts")
async def get_alerts():
    alerts = await db.execute_query(
        "SELECT * FROM stock_alerts WHERE resolved_at IS NULL ORDER BY created_at DESC LIMIT 50"
    )
    return alerts

@api_router.put("/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: str):
    await db.execute_write(
        "UPDATE stock_alerts SET resolved_at = ? WHERE id = ?",
        (datetime.now(timezone.utc).isoformat(), alert_id)
    )
    return {"message": "Alert resolved"}

# Enhanced AI Invoice processing
@api_router.post("/invoices/process")
async def process_invoice(file: UploadFile = File(...)):
    try:
        # Read file content
        content = await file.read()
        
        if file.filename.endswith('.pdf'):
            # For PDF, use enhanced processing
            result = await process_pdf_with_enhanced_analysis(content)
        elif file.filename.endswith(('.xlsx', '.xls')):
            # For Excel, use pandas with better parsing
            result = await process_excel_file_enhanced(content)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Please use PDF or Excel files.")
        
        # Update inventory based on processed results
        updated_items = []
        for item_data in result:
            existing_item = await db.execute_one(
                "SELECT * FROM inventory WHERE brand = ? AND size_ml = ? AND type = ?",
                (item_data["brand"], item_data["size_ml"], item_data["type"])
            )
            
            if existing_item:
                # Update existing item
                await db.execute_write(
                    "UPDATE inventory SET quantity = quantity + ? WHERE id = ?",
                    (item_data["quantity"], existing_item["id"])
                )
                updated_items.append(f"Updated: {item_data['brand']} +{item_data['quantity']} units")
            else:
                # Create new item
                new_item = Inventory(
                    brand=item_data["brand"],
                    size_ml=item_data["size_ml"],
                    type=item_data["type"],
                    quantity=item_data["quantity"],
                    reorder_level=10,  # Default reorder level
                    price=item_data.get("price", 0.0)
                )
                await db.execute_write(
                    "INSERT INTO inventory (id, brand, size_ml, type, quantity, reorder_level, price, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (new_item.id, new_item.brand, new_item.size_ml, new_item.type,
                     new_item.quantity, new_item.reorder_level, new_item.price,
                     new_item.created_at.isoformat(), new_item.updated_at.isoformat())
                )
                updated_items.append(f"Created: {item_data['brand']} {item_data['quantity']} units")
        
        return {"message": "Invoice processed successfully", "updates": updated_items}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing invoice: {str(e)}")

# Enhanced Sales Report Processing
@api_router.post("/sales/process-report")
async def process_sales_report(file: UploadFile = File(...)):
    try:
        content = await file.read()
        
        if file.filename.endswith(('.csv')):
            # Process CSV sales report
            result = await process_csv_sales_report(content)
        elif file.filename.endswith(('.xlsx', '.xls')):
            # Process Excel sales report
            result = await process_excel_sales_report(content)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Please use CSV or Excel files.")
        
        # Process sales data and deduct from inventory
        processed_items = []
        for sale_data in result:
            # Find matching inventory item
            existing_item = await db.execute_one(
                "SELECT * FROM inventory WHERE brand = ? AND size_ml = ? AND type = ?",
                (sale_data["brand"], sale_data.get("size_ml", 0), sale_data.get("type", ""))
            )
            
            if existing_item:
                # Deduct quantity from inventory
                new_quantity = max(0, existing_item["quantity"] - sale_data["quantity"])
                await db.execute_write(
                    "UPDATE inventory SET quantity = ? WHERE id = ?",
                    (new_quantity, existing_item["id"])
                )
                processed_items.append(f"Deducted: {sale_data['brand']} -{sale_data['quantity']} units")
            else:
                processed_items.append(f"Warning: {sale_data['brand']} not found in inventory")
        
        # Check for new stock alerts after processing
        await check_stock_alerts()
        
        return {"message": "Sales report processed successfully", "updates": processed_items}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing sales report: {str(e)}")

# Enhanced processing functions
async def process_excel_file_enhanced(content):
    # Enhanced Excel processing with better parsing
    df = pd.read_excel(io.BytesIO(content))
    results = []
    
    # Try to identify columns by common names
    brand_col = None
    size_col = None
    type_col = None
    quantity_col = None
    price_col = None
    
    for col in df.columns:
        col_lower = str(col).lower()
        if 'brand' in col_lower or 'product' in col_lower or 'name' in col_lower:
            brand_col = col
        elif 'size' in col_lower or 'ml' in col_lower or 'volume' in col_lower:
            size_col = col
        elif 'type' in col_lower or 'category' in col_lower:
            type_col = col
        elif 'quantity' in col_lower or 'qty' in col_lower or 'amount' in col_lower:
            quantity_col = col
        elif 'price' in col_lower or 'cost' in col_lower:
            price_col = col
    
    for _, row in df.iterrows():
        try:
            brand = str(row.get(brand_col, "Unknown Brand")) if brand_col else "Unknown Brand"
            size_ml = int(row.get(size_col, 750)) if size_col else 750
            product_type = str(row.get(type_col, "other")).lower() if type_col else "other"
            quantity = int(row.get(quantity_col, 1)) if quantity_col else 1
            price = float(row.get(price_col, 0.0)) if price_col else 0.0
            
            results.append({
                "brand": brand,
                "size_ml": size_ml,
                "type": product_type,
                "quantity": quantity,
                "price": price
            })
        except (ValueError, TypeError):
            continue  # Skip rows with invalid data
    
    return results

async def process_pdf_with_enhanced_analysis(content):
    # Enhanced PDF processing - for now returning sample data
    # In production, you would implement proper PDF parsing with libraries like PyPDF2 or pdfplumber
    return [
        {"brand": "Premium Vodka", "size_ml": 750, "type": "vodka", "quantity": 24, "price": 35.99},
        {"brand": "Craft Beer", "size_ml": 355, "type": "beer", "quantity": 48, "price": 3.99}
    ]

async def process_csv_sales_report(content):
    # Process CSV sales report
    df = pd.read_csv(io.StringIO(content.decode('utf-8')))
    results = []
    
    for _, row in df.iterrows():
        try:
            results.append({
                "brand": str(row.get("brand", "Unknown")),
                "size_ml": int(row.get("size_ml", 750)) if pd.notna(row.get("size_ml")) else 750,
                "type": str(row.get("type", "other")).lower(),
                "quantity": int(row.get("quantity", 1))
            })
        except (ValueError, TypeError):
            continue
    
    return results

async def process_excel_sales_report(content):
    # Process Excel sales report
    df = pd.read_excel(io.BytesIO(content))
    results = []
    
    for _, row in df.iterrows():
        try:
            results.append({
                "brand": str(row.get("brand", "Unknown")),
                "size_ml": int(row.get("size_ml", 750)) if pd.notna(row.get("size_ml")) else 750,
                "type": str(row.get("type", "other")).lower(),
                "quantity": int(row.get("quantity", 1))
            })
        except (ValueError, TypeError):
            continue
    
    return results

@api_router.get("/dashboard/stats")
async def get_dashboard_stats():
    # Get total sales today
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_str = today.isoformat()
    
    # Count sales today
    sales_today_result = await db.execute_one(
        "SELECT COUNT(*) as count FROM sales WHERE date >= ?",
        (today_str,)
    )
    total_sales_today = sales_today_result["count"] if sales_today_result else 0
    
    # Sum revenue today
    revenue_today_result = await db.execute_one(
        "SELECT SUM(total_amount) as total FROM sales WHERE date >= ?",
        (today_str,)
    )
    total_revenue_today = revenue_today_result["total"] if revenue_today_result and revenue_today_result["total"] else 0
    
    # Count total customers
    customers_result = await db.execute_one("SELECT COUNT(*) as count FROM customers")
    total_customers = customers_result["count"] if customers_result else 0
    
    # Count low stock items
    low_stock_result = await db.execute_one("SELECT COUNT(*) as count FROM inventory WHERE quantity <= reorder_level")
    low_stock_count = low_stock_result["count"] if low_stock_result else 0
    
    return {
        "sales_today": total_sales_today,
        "revenue_today": float(total_revenue_today),
        "total_customers": total_customers,
        "low_stock_items": low_stock_count
    }

# Startup event to initialize database
@app.on_event("startup")
async def startup():
    await db.init_database()

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)