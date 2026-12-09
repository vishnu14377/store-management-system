from fastapi import FastAPI, APIRouter, HTTPException, Depends, File, UploadFile
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
import os
import logging
import re
from pathlib import Path
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from typing import Annotated, Any, Dict, List, Optional, Sequence, Tuple
import uuid
from datetime import datetime, timedelta, timezone
import io
import pandas as pd
import pdfplumber
from passlib.context import CryptContext
import jwt

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from database import db  # noqa: E402  (database.py also loads backend/.env itself)

logger = logging.getLogger(__name__)

# JWT settings. The signing key has no default: refuse to start without one.
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "")
if not SECRET_KEY:
    raise RuntimeError(
        "JWT_SECRET_KEY is not set. Add it to backend/.env (see backend/.env.example) "
        "or export it before starting the server. Generate one with: "
        "python -c \"import secrets; print(secrets.token_urlsafe(32))\""
    )
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("JWT_EXPIRE_MINUTES", "480"))

ROLE_ADMIN = "admin"
ROLE_EMPLOYEE = "employee"

# Create the main app without a prefix
app = FastAPI()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Models
class Employee(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    password_hash: str
    role: str  # "admin" or "employee"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class EmployeePublic(BaseModel):
    id: str
    username: str
    role: str
    created_at: datetime

class EmployeeCreate(BaseModel):
    # There is deliberately no role field: self-registered accounts are always
    # employees. Admin accounts come from the seed scripts.
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=72)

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

# Product types are stored trimmed and lowercase ("whiskey", not " Whiskey"), the
# form the imports produce and the analytics category filter compares against.
ProductType = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True)]

class InventoryCreate(BaseModel):
    brand: str
    size_ml: int
    type: ProductType
    quantity: int
    reorder_level: int
    price: float

# Columns PUT /api/inventory/{id} may change. Column names in the UPDATE statement
# come only from this tuple; values are always bound as parameters.
UPDATABLE_INVENTORY_COLUMNS = ("brand", "size_ml", "type", "quantity", "reorder_level", "price")

class InventoryUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")  # unknown keys -> 422

    brand: Optional[str] = Field(default=None, min_length=1)
    size_ml: Optional[int] = Field(default=None, gt=0)
    type: Optional[Annotated[ProductType, StringConstraints(min_length=1)]] = None
    quantity: Optional[int] = Field(default=None, ge=0)
    reorder_level: Optional[int] = Field(default=None, ge=0)
    price: Optional[float] = Field(default=None, ge=0)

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

class SaleItemCreate(BaseModel):
    inventory_id: str
    quantity: int = Field(gt=0)
    price: float = Field(ge=0)

class SaleCreate(BaseModel):
    customer_mobile: Optional[str] = None
    items: List[SaleItemCreate] = Field(min_length=1)
    points_to_redeem: int = Field(default=0, ge=0)

class StockAlert(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    inventory_id: str
    alert_type: str  # "low_stock" or "rapid_sales"
    message: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at: Optional[datetime] = None

class CurrentUser(BaseModel):
    id: str
    username: str
    role: str

# Helper functions
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    now = datetime.now(timezone.utc)
    expires = now + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    return jwt.encode({**data, "iat": now, "exp": expires}, SECRET_KEY, algorithm=ALGORITHM)

bearer_scheme = HTTPBearer(auto_error=False)

def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(status_code=401, detail=detail, headers={"WWW-Authenticate": "Bearer"})

async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> CurrentUser:
    """Verify the bearer JWT (signature and expiry) and load the employee it names."""
    if credentials is None:
        raise _unauthorized("Not authenticated")
    try:
        payload = jwt.decode(
            credentials.credentials,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require": ["exp", "sub"]},
        )
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token expired")
    except jwt.PyJWTError:
        raise _unauthorized("Invalid token")
    # The role is read from the database, not the token, so a deleted account or
    # a changed role takes effect immediately.
    employee = await db.execute_one(
        "SELECT id, username, role FROM employees WHERE username = ?", (payload["sub"],)
    )
    if not employee:
        raise _unauthorized("Invalid token")
    return CurrentUser(**employee)

async def require_admin(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
    if user.role != ROLE_ADMIN:
        raise HTTPException(status_code=403, detail="Admin role required")
    return user

# Public authentication routes
auth_router = APIRouter(prefix="/api/auth")

# Every other /api route requires a valid bearer token
api_router = APIRouter(prefix="/api", dependencies=[Depends(get_current_user)])

@auth_router.post("/login")
async def login(employee_data: EmployeeLogin):
    employee = await db.execute_one(
        "SELECT * FROM employees WHERE username = ?", 
        (employee_data.username,)
    )
    if not employee or not verify_password(employee_data.password, employee["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    access_token = create_access_token(data={"sub": employee["username"], "role": employee["role"]})
    return {"access_token": access_token, "token_type": "bearer", "role": employee["role"], "user_id": employee["id"]}

@auth_router.post("/register", response_model=EmployeePublic)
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
        role=ROLE_EMPLOYEE,
    )
    
    await db.execute_write(
        "INSERT INTO employees (id, username, password_hash, role, created_at) VALUES (?, ?, ?, ?, ?)",
        (employee.id, employee.username, employee.password_hash, employee.role, employee.created_at.isoformat())
    )
    return EmployeePublic(**employee.model_dump())

# Inventory endpoints
def _inventory_from_row(item: Dict[str, Any]) -> Inventory:
    return Inventory(**{**item, 'created_at': datetime.fromisoformat(item['created_at']), 'updated_at': datetime.fromisoformat(item['updated_at'])})

@api_router.get("/inventory", response_model=List[Inventory])
async def get_inventory():
    inventory_data = await db.execute_query("SELECT * FROM inventory ORDER BY brand")
    return [_inventory_from_row(item) for item in inventory_data]

@api_router.post("/inventory", response_model=Inventory, dependencies=[Depends(require_admin)])
async def create_inventory_item(item: InventoryCreate):
    inventory_item = Inventory(**item.model_dump())
    await db.execute_write(
        "INSERT INTO inventory (id, brand, size_ml, type, quantity, reorder_level, price, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (inventory_item.id, inventory_item.brand, inventory_item.size_ml, inventory_item.type, 
         inventory_item.quantity, inventory_item.reorder_level, inventory_item.price,
         inventory_item.created_at.isoformat(), inventory_item.updated_at.isoformat())
    )
    return inventory_item

@api_router.put("/inventory/{item_id}", response_model=Inventory, dependencies=[Depends(require_admin)])
async def update_inventory_item(item_id: str, updates: InventoryUpdate):
    changes = {key: value for key, value in updates.model_dump(exclude_unset=True).items() if value is not None}
    columns = [column for column in UPDATABLE_INVENTORY_COLUMNS if column in changes]
    if not columns:
        raise HTTPException(status_code=400, detail="No updatable fields provided")

    set_clause = ", ".join(f"{column} = ?" for column in columns)
    params = [changes[column] for column in columns]
    params += [datetime.now(timezone.utc).isoformat(), item_id]
    updated = await db.execute_write(
        f"UPDATE inventory SET {set_clause}, updated_at = ? WHERE id = ?", tuple(params)
    )
    if updated == 0:
        raise HTTPException(status_code=404, detail="Inventory item not found")

    # A lower quantity or a higher reorder level can put the item below threshold
    await check_stock_alerts()
    item = await db.execute_one("SELECT * FROM inventory WHERE id = ?", (item_id,))
    return _inventory_from_row(item)

@api_router.delete("/inventory/{item_id}", dependencies=[Depends(require_admin)])
async def delete_inventory_item(item_id: str):
    async with db.transaction() as conn:
        cursor = await conn.execute("DELETE FROM inventory WHERE id = ?", (item_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Inventory item not found")
        # Close any open alert for the removed product so it leaves the alert list
        await conn.execute(
            "UPDATE stock_alerts SET resolved_at = ? WHERE inventory_id = ? AND resolved_at IS NULL",
            (datetime.now(timezone.utc).isoformat(), item_id),
        )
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
async def create_sale(sale_data: SaleCreate, user: CurrentUser = Depends(get_current_user)):
    # Calculate total amount
    total_amount = sum(item.quantity * item.price for item in sale_data.items)
    points_earned = int(total_amount // 10) * 10  # 10 points per $10

    if sale_data.points_to_redeem and not sale_data.customer_mobile:
        raise HTTPException(status_code=400, detail="Points can only be redeemed for a customer")

    # Every write below commits together or not at all
    async with db.transaction() as conn:
        customer = None
        if sale_data.customer_mobile:
            cursor = await conn.execute(
                "SELECT * FROM customers WHERE mobile_number = ?",
                (sale_data.customer_mobile,)
            )
            row = await cursor.fetchone()
            if row:
                customer = dict(row)
            else:
                # Create new customer
                new_customer = Customer(mobile_number=sale_data.customer_mobile)
                await conn.execute(
                    "INSERT INTO customers (id, mobile_number, name, points_balance, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (new_customer.id, new_customer.mobile_number, new_customer.name, new_customer.points_balance,
                     new_customer.created_at.isoformat(), new_customer.updated_at.isoformat())
                )
                customer = new_customer.model_dump()

        points_balance = (customer.get("points_balance") or 0) if customer else 0
        if sale_data.points_to_redeem > points_balance:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot redeem {sale_data.points_to_redeem} points; the customer has {points_balance}",
            )

        # Create sale
        sale = Sale(
            customer_id=customer["id"] if customer else None,
            total_amount=total_amount,
            points_earned=points_earned,
            points_redeemed=sale_data.points_to_redeem,
            employee_id=user.id
        )
        await conn.execute(
            "INSERT INTO sales (id, customer_id, total_amount, points_earned, points_redeemed, date, employee_id, pos_transaction_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (sale.id, sale.customer_id, sale.total_amount, sale.points_earned, sale.points_redeemed,
             sale.date.isoformat(), sale.employee_id, sale.pos_transaction_id)
        )

        # Create sale items and update inventory
        for item in sale_data.items:
            cursor = await conn.execute(
                "UPDATE inventory SET quantity = quantity - ? WHERE id = ?",
                (item.quantity, item.inventory_id)
            )
            if cursor.rowcount == 0:
                raise HTTPException(status_code=400, detail=f"Unknown inventory item: {item.inventory_id}")

            sale_item = SaleItem(
                sale_id=sale.id,
                inventory_id=item.inventory_id,
                quantity=item.quantity,
                price=item.price
            )
            await conn.execute(
                "INSERT INTO sale_items (id, sale_id, inventory_id, quantity, price) VALUES (?, ?, ?, ?, ?)",
                (sale_item.id, sale_item.sale_id, sale_item.inventory_id, sale_item.quantity, sale_item.price)
            )

        # Update customer points
        if customer:
            new_points = points_balance + points_earned - sale_data.points_to_redeem
            await conn.execute(
                "UPDATE customers SET points_balance = ?, updated_at = ? WHERE id = ?",
                (new_points, datetime.now(timezone.utc).isoformat(), customer["id"])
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

# Spreadsheet and PDF imports
INVOICE_EXTENSIONS = (".pdf", ".xlsx", ".xls")
SALES_REPORT_EXTENSIONS = (".csv", ".xlsx", ".xls")
DEFAULT_SIZE_ML = 750
DEFAULT_TYPE = "other"
DEFAULT_REORDER_LEVEL = 10

class ImportFormatError(ValueError):
    """The file could be read, but no usable columns or line items were found."""

def _upload_extension(upload: UploadFile) -> str:
    return Path(upload.filename or "").suffix.lower()

# Header words that disqualify a column, e.g. "Total Cost", "Supplier Name", "Sale ID"
_EXCLUDED_HEADER_WORDS = {"total", "subtotal", "supplier", "vendor", "customer", "date", "id"}

def classify_column(header: Any) -> Optional[Tuple[str, int]]:
    """Map a column header to (field, rank); a lower rank is a better match."""
    words = set(re.findall(r"[a-z]+", str(header).lower()))
    if not words or words & _EXCLUDED_HEADER_WORDS:
        return None
    # Checked before brand so that "Product Type" is a type, not a brand
    if words & {"type", "category"}:
        return ("type", 0)
    if words & {"size", "volume", "ml"}:
        return ("size_ml", 0)
    if words & {"quantity", "qty"}:
        return ("quantity", 0)
    if words & {"price", "cost"}:
        return ("price", 0 if "unit" in words else 1)
    if "brand" in words:
        return ("brand", 0)
    if words & {"product", "item", "name", "description"}:
        return ("brand", 1)
    return None

def match_columns(headers: Sequence[Any]) -> Dict[str, int]:
    """Return {field: column position} using the best-ranked header for each field."""
    best: Dict[str, Tuple[int, int]] = {}
    for position, header in enumerate(headers):
        match = classify_column(header)
        if match is None:
            continue
        field, rank = match
        if field not in best or rank < best[field][0]:
            best[field] = (rank, position)
    return {field: position for field, (_rank, position) in best.items()}

def _is_blank(value: Any) -> bool:
    return value is None or (not isinstance(value, str) and pd.isna(value)) or str(value).strip() == ""

def _to_number(value: Any) -> Optional[float]:
    if _is_blank(value):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"-?\d+(?:\.\d+)?", str(value).replace(",", ""))
    return float(match.group()) if match else None

def records_from_rows(headers: Sequence[Any], rows: Sequence[Sequence[Any]]) -> List[dict]:
    """Turn a header row plus data rows into import records.

    Brand and quantity columns are required. Blank or missing size, type and price
    fall back to 750 ml, "other" and 0.0. Rows without a brand or a positive
    quantity, or with a non-numeric size or price (e.g. "pack"), are skipped.
    """
    columns = match_columns(headers)
    missing = [field for field in ("brand", "quantity") if field not in columns]
    if missing:
        raise ImportFormatError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Found headers: {', '.join(str(h) for h in headers)}"
        )

    def cell(row: Sequence[Any], field: str) -> Any:
        position = columns.get(field)
        return row[position] if position is not None and position < len(row) else None

    records = []
    for row in rows:
        brand = cell(row, "brand")
        quantity = _to_number(cell(row, "quantity"))
        if _is_blank(brand) or quantity is None or quantity <= 0:
            continue
        size_ml = _to_number(cell(row, "size_ml"))
        price = _to_number(cell(row, "price"))
        if (size_ml is None and not _is_blank(cell(row, "size_ml"))) or \
                (price is None and not _is_blank(cell(row, "price"))):
            continue
        product_type = cell(row, "type")
        records.append({
            "brand": str(brand).strip(),
            "size_ml": int(size_ml) if size_ml else DEFAULT_SIZE_ML,
            "type": DEFAULT_TYPE if _is_blank(product_type) else str(product_type).strip().lower(),
            "quantity": int(quantity),
            "price": price if price is not None else 0.0,
        })
    return records

def records_from_dataframe(df: pd.DataFrame) -> List[dict]:
    return records_from_rows(list(df.columns), list(df.itertuples(index=False, name=None)))

# One invoice line per text line: "<brand> <size> [ml] <type> <quantity> [$]<unit price>".
# The price must have cents and the size must be a plausible bottle or can size, so
# header, address and summary lines ("Invoice No 10045 Date 12 2025",
# "Delivery 2 pallets 3 $45.00") are not mistaken for products.
PDF_TEXT_LINE = re.compile(
    r"^(?P<brand>.+?)\s+(?P<size_ml>\d+)\s*(?:ml)?\s+(?P<type>[A-Za-z]+)\s+"
    r"(?P<quantity>\d+)\s+\$?(?P<price>\d+\.\d{1,2})$",
    re.IGNORECASE,
)
PDF_TEXT_MIN_SIZE_ML = 50
PDF_TEXT_MAX_SIZE_ML = 5000

def extract_invoice_rows_from_pdf(content: bytes) -> List[dict]:
    """Read invoice lines from a PDF: ruled tables first, then plain text lines."""
    records: List[dict] = []
    text_lines: List[str] = []
    with pdfplumber.open(io.BytesIO(content)) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                if len(table) < 2:
                    continue
                headers = [cell or "" for cell in table[0]]
                if {"brand", "quantity"} <= set(match_columns(headers)):
                    records.extend(records_from_rows(headers, table[1:]))
            text_lines.extend((page.extract_text() or "").splitlines())
    if records:
        return records

    for line in text_lines:
        match = PDF_TEXT_LINE.match(line.strip())
        if match and PDF_TEXT_MIN_SIZE_ML <= int(match["size_ml"]) <= PDF_TEXT_MAX_SIZE_ML:
            records.append({
                "brand": match["brand"].strip(),
                "size_ml": int(match["size_ml"]),
                "type": match["type"].lower(),
                "quantity": int(match["quantity"]),
                "price": float(match["price"]),
            })
    return records

def parse_invoice_file(extension: str, content: bytes) -> List[dict]:
    if extension == ".pdf":
        return extract_invoice_rows_from_pdf(content)
    return records_from_dataframe(pd.read_excel(io.BytesIO(content)))

def parse_sales_report_file(extension: str, content: bytes) -> List[dict]:
    if extension == ".csv":
        df = pd.read_csv(io.StringIO(content.decode("utf-8-sig")))
    else:
        df = pd.read_excel(io.BytesIO(content))
    return records_from_dataframe(df)

def _parse_upload(parser, extension: str, content: bytes) -> List[dict]:
    """Run a parser and turn failures into 4xx responses instead of 500s."""
    try:
        records = parser(extension, content)
    except ImportFormatError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception:
        logger.warning("Could not parse uploaded %s file", extension, exc_info=True)
        raise HTTPException(status_code=400, detail=f"Could not read the {extension} file. Check that it is a valid, unprotected file.")
    if not records:
        raise HTTPException(status_code=422, detail="No line items with a brand and a positive quantity were found in the file.")
    return records

@api_router.post("/invoices/process", dependencies=[Depends(require_admin)])
async def process_invoice(file: UploadFile = File(...)):
    extension = _upload_extension(file)
    if extension not in INVOICE_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported file type. Upload a PDF or Excel (.xlsx, .xls) invoice.")
    result = _parse_upload(parse_invoice_file, extension, await file.read())

    # Apply the whole invoice in one transaction
    updated_items = []
    now = datetime.now(timezone.utc).isoformat()
    async with db.transaction() as conn:
        for item_data in result:
            cursor = await conn.execute(
                "SELECT id FROM inventory WHERE brand = ? AND size_ml = ? AND type = ?",
                (item_data["brand"], item_data["size_ml"], item_data["type"])
            )
            existing_item = await cursor.fetchone()

            if existing_item:
                # Update existing item
                await conn.execute(
                    "UPDATE inventory SET quantity = quantity + ?, updated_at = ? WHERE id = ?",
                    (item_data["quantity"], now, existing_item["id"])
                )
                updated_items.append(f"Updated: {item_data['brand']} +{item_data['quantity']} units")
            else:
                # Create new item
                new_item = Inventory(
                    brand=item_data["brand"],
                    size_ml=item_data["size_ml"],
                    type=item_data["type"],
                    quantity=item_data["quantity"],
                    reorder_level=DEFAULT_REORDER_LEVEL,
                    price=item_data["price"]
                )
                await conn.execute(
                    "INSERT INTO inventory (id, brand, size_ml, type, quantity, reorder_level, price, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (new_item.id, new_item.brand, new_item.size_ml, new_item.type,
                     new_item.quantity, new_item.reorder_level, new_item.price,
                     new_item.created_at.isoformat(), new_item.updated_at.isoformat())
                )
                updated_items.append(f"Created: {item_data['brand']} {item_data['quantity']} units")

    return {"message": "Invoice processed successfully", "updates": updated_items}

@api_router.post("/sales/process-report", dependencies=[Depends(require_admin)])
async def process_sales_report(file: UploadFile = File(...)):
    extension = _upload_extension(file)
    if extension not in SALES_REPORT_EXTENSIONS:
        raise HTTPException(status_code=415, detail="Unsupported file type. Upload a CSV or Excel (.xlsx, .xls) sales report.")
    result = _parse_upload(parse_sales_report_file, extension, await file.read())

    # Process sales data and deduct from inventory in one transaction
    processed_items = []
    now = datetime.now(timezone.utc).isoformat()
    async with db.transaction() as conn:
        for sale_data in result:
            cursor = await conn.execute(
                "SELECT id, quantity FROM inventory WHERE brand = ? AND size_ml = ? AND type = ?",
                (sale_data["brand"], sale_data["size_ml"], sale_data["type"])
            )
            existing_item = await cursor.fetchone()

            if existing_item:
                # Deduct quantity from inventory, never below zero
                new_quantity = max(0, existing_item["quantity"] - sale_data["quantity"])
                await conn.execute(
                    "UPDATE inventory SET quantity = ?, updated_at = ? WHERE id = ?",
                    (new_quantity, now, existing_item["id"])
                )
                processed_items.append(f"Deducted: {sale_data['brand']} -{sale_data['quantity']} units")
            else:
                processed_items.append(f"Warning: {sale_data['brand']} not found in inventory")

    # Check for new stock alerts after processing
    await check_stock_alerts()

    return {"message": "Sales report processed successfully", "updates": processed_items}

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

# Include the routers in the main app
app.include_router(auth_router)
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    # Auth uses the Authorization header, not cookies, so credentialed
    # cross-origin requests are not needed.
    allow_credentials=False,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
