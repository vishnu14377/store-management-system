# 📋 Sample Invoices for SpiritStock Testing

## 🎯 Overview

I've generated comprehensive sample invoices to test your SpiritStock inventory and customer management system:

## 📦 **Supplier Invoice** (`sample_supplier_invoice_large.csv`)

### **📊 Summary:**
- **Items**: 480 different products
- **Total Quantity**: 56,550+ units delivered
- **Value**: ~$1.2M+ in inventory
- **Suppliers**: 15+ different distributors

### **🍷 Product Categories:**
- **Whiskey/Bourbon**: 85+ varieties (Jack Daniels, Macallan, Pappy Van Winkle, etc.)
- **Vodka**: 35+ brands (Absolut, Grey Goose, Beluga, etc.)
- **Gin**: 30+ types (Bombay Sapphire, Tanqueray, Hendricks, etc.)
- **Rum**: 25+ varieties (Captain Morgan, Bacardi, Zacapa, etc.)
- **Wine**: 65+ selections (Bordeaux, Champagne, Napa Valley, etc.)
- **Beer**: 45+ options (Budweiser, Corona, craft beers, etc.)
- **Tequila**: 20+ brands (Patron, Don Julio, Casa Dragones, etc.)
- **Cognac/Brandy**: 15+ premium options
- **Liqueurs**: 20+ varieties
- **Spirits**: Specialty items (Absinthe, Mezcal, Sake, etc.)
- **Equipment**: Bar tools, glassware, storage
- **Mixers**: Sodas, juices, garnishes

### **💰 Price Range:**
- Budget items: $0.75 - $10
- Mid-range: $15 - $100  
- Premium: $100 - $500
- Ultra-premium: $500 - $4,300 (rare whiskeys)

---

## 💸 **Sales Report** (`sample_sales_report_320.csv`)

### **📊 Summary:**
- **Transactions**: 320 individual sales
- **Total Revenue**: ~$45,000+
- **Customer Points**: 3,200+ points distributed
- **Customers**: 40+ different buyers

### **👥 Customer Data:**
- **Existing**: John Smith, Jane Doe (with current points)
- **New Customers**: 38+ realistic names with mobile numbers
- **Point Calculation**: 1 point per $10 spent (rounded)

### **🛒 Purchase Patterns:**
- **Beer**: 6-15 units per customer (realistic party purchases)
- **Wine**: 1-2 bottles (typical dinner purchases)
- **Spirits**: 1-2 bottles (premium purchases)
- **Rare Items**: Single bottle purchases (collector items)

### **💎 High-Value Sales:**
- **Screaming Eagle Wine**: $1,240.80 (124 points)
- **Pappy Van Winkle 23**: $2,485.70 (248 points)
- **Michters 25**: $4,285.90 (428 points)
- **Domaine de la Romanee**: $1,680.90 (168 points)

---

## 🔧 **Expected System Behavior**

### **After Supplier Invoice Upload:**
1. **Stock Increases**: All 480+ items added to inventory
2. **New Products**: Items not in system get created
3. **Existing Products**: Stock quantities increase
4. **Categories**: New product types added if needed

### **After Sales Report Upload:**
1. **Stock Decreases**: 320 items deducted from inventory
2. **Customer Points**: Points added based on purchase amounts
3. **New Customers**: 38+ new customer records created
4. **Sales History**: 320 new sales transactions recorded
5. **Low Stock Alerts**: Items with low quantities flagged

### **Point System Logic:**
```
Points Earned = Floor(Total Purchase Amount / 10)
Examples:
- $42.99 purchase = 4 points
- $285.70 purchase = 28 points  
- $2,485.70 purchase = 248 points
```

---

## 🧪 **Testing Instructions**

### **1. Run Test Script:**
```bash
cd /app
python test_file_uploads.py
```

### **2. Manual Upload via UI:**
1. Login to SpiritStock dashboard
2. Navigate to upload sections
3. Upload `sample_supplier_invoice_large.csv`
4. Upload `sample_sales_report_320.csv`

### **3. Verify Results:**
- Check inventory quantities increased then decreased
- Verify customer points were added correctly
- Confirm new customers were created
- Review sales history shows 320+ transactions

---

## 📈 **Expected Metrics**

### **Before Upload:**
- **Inventory**: ~6 items with 10-100 units each
- **Customers**: 2 customers (John Smith: 150pts, Jane Doe: 75pts) 
- **Revenue**: ~$45.98 from 1 transaction

### **After Both Uploads:**
- **Inventory**: 500+ different products with varying quantities
- **Customers**: 40+ customers with earned points
- **Revenue**: $45,000+ from 320+ transactions
- **Customer Points**: 3,000+ points distributed based on purchases

---

## 🎯 **Key Test Scenarios**

### **Inventory Management:**
- ✅ Bulk product addition (480+ items)
- ✅ Stock level updates (increase/decrease)
- ✅ New product creation
- ✅ Price updates

### **Customer Management:**
- ✅ Bulk customer creation (38+ new customers)
- ✅ Points calculation and addition
- ✅ Purchase history tracking
- ✅ Loyalty program integration

### **Sales Processing:**
- ✅ Large-scale transaction processing (320 sales)
- ✅ Revenue calculation
- ✅ Transaction history
- ✅ Customer purchase tracking

### **File Processing:**
- ✅ CSV file upload and parsing
- ✅ Data validation
- ✅ Error handling
- ✅ Bulk operations

---

## 🚀 **Ready to Test!**

Your sample files are realistic, comprehensive, and will thoroughly test all aspects of the SpiritStock system:

1. **Supply Chain Management** - Receiving large deliveries
2. **Customer Relationship Management** - Points and loyalty
3. **Sales Processing** - High-volume transactions  
4. **Inventory Control** - Stock tracking and alerts
5. **File Processing** - Bulk data imports

**Upload these files and watch your SpiritStock system come to life with real-world data! 🎉**