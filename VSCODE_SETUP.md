# 🚀 SpiritStock - VS Code Development Setup

## **Quick Start (3 Steps)**

### **1. Open in VS Code**
```bash
code /path/to/spiritstock-app
```

### **2. Install Extensions**
VS Code will prompt to install recommended extensions. Click **"Install All"**.

### **3. Run Setup**
Press `Ctrl+Shift+P` → Type "Tasks: Run Task" → Select **"Setup Project"**

**That's it! 🎉**

---

## **Running the Application**

### **Method 1: VS Code Tasks (Recommended)**
1. `Ctrl+Shift+P` → "Tasks: Run Task" → **"Start Backend"**
2. `Ctrl+Shift+P` → "Tasks: Run Task" → **"Start Frontend"**
3. Open http://localhost:3000

### **Method 2: Debug Mode**
1. Press `F5` → Select **"Launch Full Stack App"**
2. Both backend and frontend will start with debugging enabled

### **Method 3: Individual Services**
- **Backend only**: `F5` → "FastAPI Backend"
- **Frontend only**: `F5` → "React Frontend"

---

## **Default Login Credentials**
- **Username**: `admin_2025`
- **Password**: `admin123`
- **Role**: Administrator

---

## **VS Code Features**

### **🗄️ Database Management**
- **View Database**: Right-click `backend/liquor_store.db` → "Open Database"
- **Run Queries**: Use SQLTools extension in sidebar
- **Reset Database**: `Ctrl+Shift+P` → "Tasks: Run Task" → "Reset Database"

### **🐛 Debugging**
- Set breakpoints in Python/JavaScript files
- Debug API calls step by step
- Inspect variables and call stacks
- Hot reload enabled for both backend and frontend

### **🎨 Code Features**
- **Python**: Auto-formatting with Black, linting, IntelliSense
- **React**: JSX autocomplete, component suggestions
- **Tailwind**: CSS class autocomplete and preview
- **Auto-save**: Formats code on save

### **📋 Available Tasks**
- **Setup Project** - Full environment setup
- **Start Backend** - Launch FastAPI server
- **Start Frontend** - Launch React dev server
- **Initialize Database** - Create/recreate database
- **Reset Database** - Fresh database with sample data
- **Install Backend Dependencies** - pip install
- **Install Frontend Dependencies** - yarn install
- **Run Backend Tests** - API testing
- **Format Python Code** - Black formatting

---

## **Project Structure**
```
spiritstock/
├── .vscode/                 # VS Code configuration
│   ├── settings.json       # Editor settings & extensions config
│   ├── launch.json         # Debug configurations
│   ├── tasks.json          # Build tasks and commands
│   └── extensions.json     # Recommended extensions
├── backend/                # FastAPI Python backend
│   ├── server.py          # Main API server
│   ├── database.py        # SQLite database layer
│   ├── liquor_store.db    # SQLite database file
│   ├── requirements.txt   # Python dependencies
│   └── .env.local        # Local environment variables
├── frontend/              # React frontend application
│   ├── src/              # React source code
│   ├── package.json      # Node.js dependencies
│   └── .env.local       # Frontend environment variables
├── scripts/              # Setup and utility scripts
│   ├── setup.sh         # Complete environment setup
│   └── reset_db.sh      # Database reset script
└── VSCODE_SETUP.md      # This setup guide
```

---

## **Troubleshooting**

### **Registration "Username already exists" Error**

**Option 1: Use Different Username**
Try these instead of existing usernames:
- `vishnu2025`, `admin_vishnu`, `store_manager`, `your_name`

**Option 2: Reset Database**
```bash
# In VS Code terminal or Command Palette:
Tasks: Run Task → "Reset Database"
```

**Option 3: Check Existing Users**
```bash
# In backend directory:
python3 -c "
import asyncio, aiosqlite
async def check():
    async with aiosqlite.connect('liquor_store.db') as db:
        async with db.execute('SELECT username FROM employees') as cursor:
            users = await cursor.fetchall()
            print('Existing users:', [u[0] for u in users])
asyncio.run(check())
"
```

### **Database Not Found Error**
```bash
# Run database initialization:
Tasks: Run Task → "Initialize Database"
```

### **Backend Won't Start**
```bash
# Install dependencies:
Tasks: Run Task → "Install Backend Dependencies"
```

### **Frontend Won't Start**
```bash
# Install dependencies:
Tasks: Run Task → "Install Frontend Dependencies"
```

---

## **Development Workflow**

### **Daily Development**
1. Open VS Code
2. `Ctrl+Shift+P` → "Tasks: Run Task" → "Start Backend"
3. `Ctrl+Shift+P` → "Tasks: Run Task" → "Start Frontend"
4. Code with hot reload enabled
5. Use breakpoints for debugging

### **Database Changes**
1. Modify `migrate_to_sqlite.py`
2. `Ctrl+Shift+P` → "Tasks: Run Task" → "Reset Database"
3. Restart backend service

### **New Features**
1. Create feature branch
2. Develop with debugging enabled
3. Test using built-in tasks
4. Use SQLite viewer for database inspection

---

## **VS Code Extensions Included**

### **Python Development**
- Python Language Server
- Black Formatter
- isort Import Sorter
- Pylint Linter

### **Database Tools**
- SQLite Viewer
- SQLTools with SQLite Driver

### **Frontend Development**
- Tailwind CSS IntelliSense
- Prettier Code Formatter
- Auto Rename Tag
- Error Lens

### **General**
- TypeScript Support
- JSON/YAML Support

---

## **API Endpoints**

### **Authentication**
- `POST /api/auth/login` - User login
- `POST /api/auth/register` - User registration

### **Inventory**
- `GET /api/inventory` - List products
- `POST /api/inventory` - Add product
- `PUT /api/inventory/{id}` - Update product
- `DELETE /api/inventory/{id}` - Delete product

### **Customers**
- `GET /api/customers` - List customers
- `POST /api/customers` - Add customer
- `GET /api/customers/{mobile}` - Get by mobile

### **Sales & POS**
- `GET /api/sales` - List sales
- `POST /api/sales` - Create sale
- `GET /api/dashboard/stats` - Dashboard metrics

---

## **Environment Variables**

### **Backend (.env.local)**
```
DATABASE_URL="sqlite:///./liquor_store.db"
CORS_ORIGINS="http://localhost:3000"
GOOGLE_API_KEY="your_api_key"
```

### **Frontend (.env.local)**
```
REACT_APP_BACKEND_URL=http://localhost:8001
WDS_SOCKET_PORT=3000
BROWSER=none
```

---

## **Support**

If you encounter any issues:
1. Check this guide first
2. Use VS Code's integrated terminal for debugging
3. Check the Problems panel (`Ctrl+Shift+M`) for errors
4. Use the Output panel for extension logs

**Happy coding! 🎉**