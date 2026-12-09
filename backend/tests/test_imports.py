import io

import pandas as pd
import pytest

import server
from .conftest import SAMPLE_DATA_DIR, query
from .pdf_builder import build_pdf, build_table_pdf

INVOICE_XLSX = SAMPLE_DATA_DIR / "sample_supplier_invoice_large.xlsx"
SALES_CSV = SAMPLE_DATA_DIR / "sample_sales_report_320.csv"


def _upload(client, headers, endpoint, filename, content):
    return client.post(endpoint, files={"file": (filename, content)}, headers=headers)


# ---- column matching -------------------------------------------------------

def test_sample_invoice_headers_map_to_the_right_fields():
    headers = list(pd.read_excel(INVOICE_XLSX, nrows=0).columns)
    columns = server.match_columns(headers)
    assert {field: headers[pos] for field, pos in columns.items()} == {
        "brand": "Brand",
        "type": "Product Type",
        "size_ml": "Size ML",
        "quantity": "Quantity Delivered",
        "price": "Unit Cost",
    }


@pytest.mark.parametrize("header,expected", [
    ("Product Type", ("type", 0)),
    ("Total Cost", None),
    ("Total Amount", None),
    ("Supplier Name", None),
    ("Unit Price", ("price", 0)),
    ("Cost", ("price", 1)),
    ("Product Name", ("brand", 1)),
    ("size_ml", ("size_ml", 0)),
    ("Qty", ("quantity", 0)),
])
def test_classify_column(header, expected):
    assert server.classify_column(header) == expected


def test_unit_price_wins_over_generic_cost_regardless_of_order():
    assert server.match_columns(["Brand", "Qty", "Cost", "Unit Price"])["price"] == 3
    assert server.match_columns(["Brand", "Qty", "Unit Price", "Total Cost"])["price"] == 2


# ---- supplier invoice upload ----------------------------------------------

def test_sample_invoice_import_uses_types_and_unit_costs(client, admin_headers, db_path):
    response = _upload(client, admin_headers, "/api/invoices/process", INVOICE_XLSX.name, INVOICE_XLSX.read_bytes())
    assert response.status_code == 200, response.text

    sheet = pd.read_excel(INVOICE_XLSX)
    # Rows whose "Size ML" is a word such as "pack" or "bag" are skipped
    sheet["size"] = pd.to_numeric(sheet["Size ML"], errors="coerce")
    sheet = sheet[sheet["size"].notna()]
    inventory = query(db_path, "SELECT brand, size_ml, type, quantity, price FROM inventory")
    assert len(inventory) == len(sheet.groupby(["Brand", "size", "Product Type"]))
    assert sum(row["quantity"] for row in inventory) == sheet["Quantity Delivered"].sum()
    assert {row["type"] for row in inventory} == set(sheet["Product Type"].str.lower())
    assert "other" not in {row["type"] for row in inventory}
    first = sheet.iloc[0]
    created = [r for r in inventory if (r["brand"], r["size_ml"], r["type"]) ==
               (first["Brand"], int(first["size"]), first["Product Type"])]
    assert created[0]["price"] == pytest.approx(first["Unit Cost"])  # not "Total Cost"


def test_invoice_rejects_unsupported_file_type(client, admin_headers):
    response = _upload(client, admin_headers, "/api/invoices/process", "invoice.csv", b"brand,quantity\nA,1\n")
    assert response.status_code == 415


def test_invoice_rejects_corrupt_spreadsheet(client, admin_headers):
    response = _upload(client, admin_headers, "/api/invoices/process", "invoice.xlsx", b"not a spreadsheet")
    assert response.status_code == 400


def test_invoice_without_required_columns_is_rejected(client, admin_headers, db_path):
    buffer = io.BytesIO()
    pd.DataFrame({"Description": ["Example Gin"], "Notes": ["n/a"]}).to_excel(buffer, index=False)
    response = _upload(client, admin_headers, "/api/invoices/process", "invoice.xlsx", buffer.getvalue())
    assert response.status_code == 422
    assert "quantity" in response.json()["detail"]
    assert query(db_path, "SELECT id FROM inventory") == []


# ---- PDF invoices ----------------------------------------------------------

def test_pdf_invoice_table_is_extracted(client, admin_headers, db_path):
    pdf = build_table_pdf(
        [["Brand", "Size (ml)", "Type", "Qty", "Unit Price", "Total Cost"],
         ["Example Gin", "750", "gin", "6", "21.00", "126.00"],
         ["Sample Lager", "355", "beer", "24", "1.85", "44.40"]],
        column_edges=[40, 170, 240, 300, 350, 420, 500],
    )
    response = _upload(client, admin_headers, "/api/invoices/process", "invoice.pdf", pdf)
    assert response.status_code == 200, response.text
    rows = query(db_path, "SELECT brand, size_ml, type, quantity, price FROM inventory ORDER BY brand")
    assert rows == [
        {"brand": "Example Gin", "size_ml": 750, "type": "gin", "quantity": 6, "price": 21.0},
        {"brand": "Sample Lager", "size_ml": 355, "type": "beer", "quantity": 24, "price": 1.85},
    ]


def test_pdf_invoice_text_lines_are_extracted(client, admin_headers, db_path):
    pdf = build_pdf([
        (50, 740, "Supplier invoice 1001"),
        (50, 720, "Brand Size Type Qty Price"),
        (50, 700, "Highland Malt 750 ml whiskey 12 $31.50"),
        (50, 680, "Harbor Lager 355 beer 24 1.85"),
        (50, 660, "Total 432.40"),
    ])
    response = _upload(client, admin_headers, "/api/invoices/process", "INVOICE.PDF", pdf)
    assert response.status_code == 200, response.text
    rows = query(db_path, "SELECT brand, size_ml, type, quantity, price FROM inventory ORDER BY brand")
    assert rows == [
        {"brand": "Harbor Lager", "size_ml": 355, "type": "beer", "quantity": 24, "price": 1.85},
        {"brand": "Highland Malt", "size_ml": 750, "type": "whiskey", "quantity": 12, "price": 31.5},
    ]



def test_pdf_text_fallback_skips_header_address_and_summary_lines(client, admin_headers, db_path):
    pdf = build_pdf([
        (50, 760, "Invoice No 10045 Date 12 2025"),
        (50, 740, "PO Box 1234 Main 5 100"),
        (50, 720, "Invoice 1001 page 1 of 2"),
        (50, 700, "Highland Malt 750 ml whiskey 12 $31.50"),
        (50, 680, "Delivery 2 pallets 3 $45.00"),
        (50, 660, "Freight 12000 kg 1 $90.00"),
    ])
    response = _upload(client, admin_headers, "/api/invoices/process", "invoice.pdf", pdf)
    assert response.status_code == 200, response.text
    rows = query(db_path, "SELECT brand, size_ml, type, quantity, price FROM inventory")
    assert rows == [{"brand": "Highland Malt", "size_ml": 750, "type": "whiskey", "quantity": 12, "price": 31.5}]


def test_pdf_with_only_non_item_lines_is_rejected(client, admin_headers, db_path):
    pdf = build_pdf([
        (50, 720, "Invoice No 10045 Date 12 2025"),
        (50, 700, "PO Box 1234 Main 5 100"),
    ])
    response = _upload(client, admin_headers, "/api/invoices/process", "invoice.pdf", pdf)
    assert response.status_code == 422
    assert query(db_path, "SELECT id FROM inventory") == []

def test_pdf_without_line_items_is_rejected_without_writing(client, admin_headers, db_path):
    pdf = build_pdf([(50, 700, "Thank you for your business")])
    response = _upload(client, admin_headers, "/api/invoices/process", "invoice.pdf", pdf)
    assert response.status_code == 422
    assert query(db_path, "SELECT id FROM inventory") == []


def test_corrupt_pdf_returns_400(client, admin_headers):
    response = _upload(client, admin_headers, "/api/invoices/process", "invoice.pdf", b"%PDF-1.4 truncated")
    assert response.status_code == 400


# ---- sales reports ---------------------------------------------------------

def test_sales_report_with_title_case_headers_deducts_stock(client, admin_headers, make_item, db_path):
    item = make_item(brand="Jack Daniels", size_ml=750, type="whiskey", quantity=500, reorder_level=5)
    report = pd.read_csv(SALES_CSV)
    sold = report[(report["Brand"] == "Jack Daniels") & (report["Size ML"] == 750)
                  & (report["Product Type"] == "whiskey")]["Quantity Sold"].sum()
    assert sold > 0

    response = _upload(client, admin_headers, "/api/sales/process-report", SALES_CSV.name, SALES_CSV.read_bytes())
    assert response.status_code == 200, response.text
    remaining = query(db_path, "SELECT quantity FROM inventory WHERE id = ?", (item["id"],))[0]["quantity"]
    assert remaining == 500 - sold


def test_sales_report_rejects_unsupported_file_type(client, admin_headers):
    response = _upload(client, admin_headers, "/api/sales/process-report", "report.pdf", b"%PDF-1.4")
    assert response.status_code == 415


def test_sales_report_without_quantity_column_is_rejected(client, admin_headers):
    response = _upload(client, admin_headers, "/api/sales/process-report", "report.csv", b"brand,size_ml\nA,750\n")
    assert response.status_code == 422
