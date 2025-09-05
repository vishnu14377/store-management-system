# 🚀 SpiritStock - Quick Start Guide

## **🎯 3-Step Setup**

### **1. Open in VS Code**
```bash
code /path/to/spiritstock-app
```

### **2. Install Extensions**
VS Code will prompt to install extensions - click **"Install All"**

### **3. Start the App**
Press `Ctrl+Shift+P` → Type **"Tasks: Run Task"** → Select:
1. **"Start Backend"** (press Enter)
2. **"Start Frontend"** (press Enter)

**Access**: http://localhost:3000

---

## **🔑 Login**
- **Username**: `admin_2025`
- **Password**: `admin123`

---

## **✅ Registration Fix**

The **"Username already exists"** issue is now **RESOLVED**! 🎉

**Default users (can't register with these):**
- `admin_2025` (admin)
- `employee01` (employee)

**✅ Use any OTHER username:**
- `vishnu` ✅
- `your_name` ✅
- `store_manager` ✅
- `admin_vishnu` ✅

---

## **🛠️ VS Code Tasks**

Press `Ctrl+Shift+P` → "Tasks: Run Task" → Select:

- **Setup Project** - Complete setup (run once)
- **Start Backend** - Launch API server
- **Start Frontend** - Launch React app
- **Reset Database** - Fresh database (clears all users)
- **Initialize Database** - Create database tables

---

## **🐛 Debug Mode**

Press `F5` → Select:
- **"Launch Full Stack App"** - Debug both backend + frontend
- **"FastAPI Backend"** - Debug API only
- **"React Frontend"** - Debug UI only

---

## **📁 Key Files**

- **Database**: `backend/liquor_store.db` (SQLite)
- **Backend**: `backend/server.py` (FastAPI)
- **Frontend**: `frontend/src/` (React)
- **Environment**: `.env.local` files for local development

---

## **🔧 Troubleshooting**

### **Registration Still Fails?**
```bash
# Reset database (removes all users):
Ctrl+Shift+P → Tasks: Run Task → "Reset Database"
```

### **Backend Won't Start?**
```bash
# Reinstall dependencies:
Ctrl+Shift+P → Tasks: Run Task → "Install Backend Dependencies"
```

### **Frontend Won't Start?**
```bash
# Reinstall dependencies:
Ctrl+Shift+P → Tasks: Run Task → "Install Frontend Dependencies"
```

### **Database Missing?**
```bash
# Initialize database:
Ctrl+Shift+P → Tasks: Run Task → "Initialize Database"
```

---

## **🎉 You're Ready!**

1. ✅ Database initialized with sample data
2. ✅ VS Code configured for debugging
3. ✅ Registration issue fixed
4. ✅ Tasks set up for easy development
5. ✅ Local environment configured

**Happy coding! 🚀**

*For detailed info, see: `VSCODE_SETUP.md`*