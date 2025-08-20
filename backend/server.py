from fastapi import FastAPI, APIRouter, HTTPException, Depends, File, UploadFile, BackgroundTasks
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import sqlite3
import asyncio
import json
import io
import pandas as pd
from passlib.context import CryptContext
import jwt
import base64
import requests
from bson import ObjectId

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# JWT settings
SECRET_KEY = "your-secret-key-here"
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

class SalesAnalytics(BaseModel):
    category: str
    top_sellers: List[dict]
    worst_sellers: List[dict]
    period: str

# Helper functions
def convert_objectid_to_str(obj):
    """Convert MongoDB ObjectId to string recursively"""
    if isinstance(obj, ObjectId):
        return str(obj)
    elif isinstance(obj, dict):
        return {key: convert_objectid_to_str(value) for key, value in obj.items()}
    elif isinstance(obj, list):
        return [convert_objectid_to_str(item) for item in obj]
    return obj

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
    employee = await db.employees.find_one({"username": employee_data.username})
    if not employee or not verify_password(employee_data.password, employee["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(data={"sub": employee["username"], "role": employee["role"]})
    return {"access_token": access_token, "token_type": "bearer", "role": employee["role"], "user_id": employee["id"]}

@api_router.post("/auth/register", response_model=Employee)
async def register_employee(employee_data: EmployeeCreate):
    # Check if username exists
    existing = await db.employees.find_one({"username": employee_data.username})
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    hashed_password = get_password_hash(employee_data.password)
    employee = Employee(
        username=employee_data.username,
        password_hash=hashed_password,
        role=employee_data.role
    )
    await db.employees.insert_one(employee.dict())
    return employee

# Inventory endpoints
@api_router.get("/inventory", response_model=List[Inventory])
async def get_inventory():
    inventory = await db.inventory.find().to_list(1000)
    return [Inventory(**item) for item in inventory]

@api_router.post("/inventory", response_model=Inventory)
async def create_inventory_item(item: InventoryCreate):
    inventory_item = Inventory(**item.dict())
    await db.inventory.insert_one(inventory_item.dict())
    return inventory_item

@api_router.put("/inventory/{item_id}")
async def update_inventory_item(item_id: str, updates: dict):
    updates["updated_at"] = datetime.now(timezone.utc)
    await db.inventory.update_one({"id": item_id}, {"$set": updates})
    return {"message": "Inventory updated successfully"}

@api_router.delete("/inventory/{item_id}")
async def delete_inventory_item(item_id: str):
    await db.inventory.delete_one({"id": item_id})
    return {"message": "Inventory item deleted successfully"}

# Customer endpoints
@api_router.get("/customers", response_model=List[Customer])
async def get_customers():
    customers = await db.customers.find().to_list(1000)
    return [Customer(**customer) for customer in customers]

@api_router.post("/customers", response_model=Customer)
async def create_customer(customer_data: CustomerCreate):
    # Check if mobile number exists
    existing = await db.customers.find_one({"mobile_number": customer_data.mobile_number})
    if existing:
        return Customer(**existing)
    
    customer = Customer(**customer_data.dict())
    await db.customers.insert_one(customer.dict())
    return customer

@api_router.get("/customers/{mobile_number}")
async def get_customer_by_mobile(mobile_number: str):
    customer = await db.customers.find_one({"mobile_number": mobile_number})
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    return Customer(**customer)

# Sales endpoints
@api_router.post("/sales")
async def create_sale(sale_data: SaleCreate, employee_id: str = "default"):
    # Calculate total amount
    total_amount = sum(item["quantity"] * item["price"] for item in sale_data.items)
    
    # Handle customer and points
    customer = None
    points_earned = int(total_amount // 10) * 10  # 10 points per $10
    
    if sale_data.customer_mobile:
        customer = await db.customers.find_one({"mobile_number": sale_data.customer_mobile})
        if not customer:
            # Create new customer
            new_customer = Customer(mobile_number=sale_data.customer_mobile)
            await db.customers.insert_one(new_customer.dict())
            customer = new_customer.dict()
    
    # Create sale
    sale = Sale(
        customer_id=customer["id"] if customer else None,
        total_amount=total_amount,
        points_earned=points_earned,
        points_redeemed=sale_data.points_to_redeem,
        employee_id=employee_id
    )
    await db.sales.insert_one(sale.dict())
    
    # Create sale items and update inventory
    for item in sale_data.items:
        sale_item = SaleItem(
            sale_id=sale.id,
            inventory_id=item["inventory_id"],
            quantity=item["quantity"],
            price=item["price"]
        )
        await db.sale_items.insert_one(sale_item.dict())
        
        # Update inventory quantity
        await db.inventory.update_one(
            {"id": item["inventory_id"]},
            {"$inc": {"quantity": -item["quantity"]}}
        )
    
    # Update customer points
    if customer:
        new_points = customer.get("points_balance", 0) + points_earned - sale_data.points_to_redeem
        await db.customers.update_one(
            {"id": customer["id"]},
            {"$set": {"points_balance": new_points}}
        )
    
    # Check for stock alerts
    await check_stock_alerts()
    
    return {"message": "Sale created successfully", "sale_id": sale.id}

@api_router.get("/sales")
async def get_sales():
    sales = await db.sales.find().sort("date", -1).to_list(100)
    # Convert ObjectId to string for JSON serialization
    sales_converted = [convert_objectid_to_str(sale) for sale in sales]
    return sales_converted

# Analytics endpoints
@api_router.get("/analytics/top-sellers/{category}")
async def get_top_sellers(category: str):
    pipeline = [
        {"$lookup": {"from": "inventory", "localField": "inventory_id", "foreignField": "id", "as": "product"}},
        {"$unwind": "$product"},
        {"$match": {"product.type": category}},
        {"$group": {
            "_id": "$inventory_id", 
            "total_sold": {"$sum": "$quantity"}, 
            "product_brand": {"$first": "$product.brand"},
            "product_size": {"$first": "$product.size_ml"},
            "product_type": {"$first": "$product.type"}
        }},
        {"$sort": {"total_sold": -1}},
        {"$limit": 10},
        {"$project": {
            "inventory_id": "$_id",
            "total_sold": 1,
            "product": {
                "brand": "$product_brand",
                "size_ml": "$product_size",
                "type": "$product_type"
            },
            "_id": 0
        }}
    ]
    top_sellers = await db.sale_items.aggregate(pipeline).to_list(10)
    return convert_objectid_to_str(top_sellers)

@api_router.get("/analytics/worst-sellers/{category}")
async def get_worst_sellers(category: str):
    pipeline = [
        {"$lookup": {"from": "inventory", "localField": "inventory_id", "foreignField": "id", "as": "product"}},
        {"$unwind": "$product"},
        {"$match": {"product.type": category}},
        {"$group": {
            "_id": "$inventory_id", 
            "total_sold": {"$sum": "$quantity"}, 
            "product_brand": {"$first": "$product.brand"},
            "product_size": {"$first": "$product.size_ml"},
            "product_type": {"$first": "$product.type"}
        }},
        {"$sort": {"total_sold": 1}},
        {"$limit": 10},
        {"$project": {
            "inventory_id": "$_id",
            "total_sold": 1,
            "product": {
                "brand": "$product_brand",
                "size_ml": "$product_size",
                "type": "$product_type"
            },
            "_id": 0
        }}
    ]
    worst_sellers = await db.sale_items.aggregate(pipeline).to_list(10)
    return convert_objectid_to_str(worst_sellers)

# Stock alerts
async def check_stock_alerts():
    # Check for low stock
    low_stock_items = await db.inventory.find({"$expr": {"$lte": ["$quantity", "$reorder_level"]}}).to_list(100)
    
    for item in low_stock_items:
        existing_alert = await db.stock_alerts.find_one({
            "inventory_id": item["id"],
            "alert_type": "low_stock",
            "resolved_at": None
        })
        
        if not existing_alert:
            alert = StockAlert(
                inventory_id=item["id"],
                alert_type="low_stock",
                message=f"Low stock alert: {item['brand']} {item['size_ml']}ml {item['type']} - Only {item['quantity']} left"
            )
            await db.stock_alerts.insert_one(alert.dict())

@api_router.get("/alerts")
async def get_alerts():
    alerts = await db.stock_alerts.find({"resolved_at": None}).sort("created_at", -1).to_list(50)
    return convert_objectid_to_str(alerts)

@api_router.put("/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: str):
    await db.stock_alerts.update_one(
        {"id": alert_id},
        {"$set": {"resolved_at": datetime.now(timezone.utc)}}
    )
    return {"message": "Alert resolved"}

# AI Invoice processing
@api_router.post("/invoices/process")
async def process_invoice(file: UploadFile = File(...)):
    try:
        # Read file content
        content = await file.read()
        
        if file.filename.endswith('.pdf'):
            # For PDF, use Google Vision API
            # This is a simplified version - you'd need to implement PDF to image conversion
            result = await process_pdf_with_vision(content)
        elif file.filename.endswith(('.xlsx', '.xls')):
            # For Excel, use pandas
            result = await process_excel_file(content)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type")
        
        # Update inventory based on processed results
        updated_items = []
        for item_data in result:
            existing_item = await db.inventory.find_one({
                "brand": item_data["brand"],
                "size_ml": item_data["size_ml"],
                "type": item_data["type"]
            })
            
            if existing_item:
                # Update existing item
                await db.inventory.update_one(
                    {"id": existing_item["id"]},
                    {"$inc": {"quantity": item_data["quantity"]}}
                )
                updated_items.append(f"Updated: {item_data['brand']} +{item_data['quantity']}")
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
                await db.inventory.insert_one(new_item.dict())
                updated_items.append(f"Created: {item_data['brand']} {item_data['quantity']} units")
        
        return {"message": "Invoice processed successfully", "updates": updated_items}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing invoice: {str(e)}")

async def process_excel_file(content):
    # Process Excel file
    df = pd.read_excel(io.BytesIO(content))
    results = []
    
    # Assume columns: Brand, Size, Type, Quantity, Price
    for _, row in df.iterrows():
        results.append({
            "brand": str(row.get("Brand", "")),
            "size_ml": int(row.get("Size", 0)),
            "type": str(row.get("Type", "")),
            "quantity": int(row.get("Quantity", 0)),
            "price": float(row.get("Price", 0.0))
        })
    
    return results

async def process_pdf_with_vision(content):
    # Simple mock processing for now - in production you'd implement proper PDF parsing
    # and Google Vision API integration
    return [
        {"brand": "Extracted Brand", "size_ml": 750, "type": "wine", "quantity": 12, "price": 15.99}
    ]

@api_router.get("/dashboard/stats")
async def get_dashboard_stats():
    # Get total sales today
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    
    total_sales_today = await db.sales.count_documents({"date": {"$gte": today}})
    total_revenue_today = await db.sales.aggregate([
        {"$match": {"date": {"$gte": today}}},
        {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
    ]).to_list(1)
    
    total_customers = await db.customers.count_documents({})
    low_stock_count = await db.inventory.count_documents({"$expr": {"$lte": ["$quantity", "$reorder_level"]}})
    
    return {
        "sales_today": total_sales_today,
        "revenue_today": total_revenue_today[0]["total"] if total_revenue_today else 0,
        "total_customers": total_customers,
        "low_stock_items": low_stock_count
    }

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

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()