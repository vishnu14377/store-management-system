# SpiritStock - VS Code Development Guide

## 🚀 Quick Start with VS Code

### Prerequisites
- VS Code installed
- Python 3.11+ 
- Node.js 16+
- MongoDB running locally

### Opening the Project
1. Open VS Code
2. File → Open Folder → Select `/app` directory
3. VS Code will automatically detect the workspace configuration

## 📁 Project Structure
```
/app/
├── .vscode/                 # VS Code configuration
│   ├── settings.json       # Editor settings & extensions config
│   ├── launch.json         # Debug configurations
│   ├── tasks.json          # Build tasks
│   ├── extensions.json     # Recommended extensions
│   └── snippets.code-snippets # Code snippets
├── backend/                 # FastAPI Python backend
│   ├── server.py           # Main FastAPI application
│   ├── requirements.txt    # Python dependencies
│   └── .env               # Backend environment variables
├── frontend/               # React frontend
│   ├── src/               # React source code
│   ├── package.json       # Node.js dependencies
│   └── .env              # Frontend environment variables
└── README_VSCODE.md       # This file
```

## 🛠️ VS Code Setup

### 1. Install Recommended Extensions
When you open the project, VS Code will prompt you to install recommended extensions:
- **Python** - Full Python language support
- **Tailwind CSS IntelliSense** - Tailwind class autocomplete
- **ESLint** - JavaScript/React linting
- **Prettier** - Code formatting
- **Auto Rename Tag** - Automatically rename paired HTML/JSX tags
- **Error Lens** - Inline error highlighting

### 2. Python Environment Setup
The workspace is configured to use the virtual environment at `/root/.venv/bin/python`

### 3. Available Tasks (Ctrl+Shift+P → "Tasks: Run Task")
- **Setup Project** - Install all dependencies
- **Start Backend** - Launch FastAPI server
- **Start Frontend** - Launch React development server
- **Install Backend Dependencies** - Install Python packages
- **Install Frontend Dependencies** - Install Node.js packages
- **Build Frontend** - Create production build
- **Run Backend Tests** - Execute API tests
- **Format Python Code** - Format backend code with Black

## 🚀 Running the Application

### Method 1: Using VS Code Tasks
1. `Ctrl+Shift+P` → "Tasks: Run Task" → "Setup Project" (first time only)
2. `Ctrl+Shift+P` → "Tasks: Run Task" → "Start Backend"
3. `Ctrl+Shift+P` → "Tasks: Run Task" → "Start Frontend"

### Method 2: Using Debug Configuration
1. Go to Run and Debug view (`Ctrl+Shift+D`)
2. Select "Launch Full Stack" from dropdown
3. Press F5 to start both backend and frontend

### Method 3: Using Integrated Terminal
```bash
# Backend
cd /app
pip install -r backend/requirements.txt
uvicorn backend.server:app --host 0.0.0.0 --port 8001 --reload

# Frontend (new terminal)
cd /app/frontend
yarn install
yarn start
```

## 🐛 Debugging

### Backend Debugging
1. Set breakpoints in Python files
2. Go to Run and Debug view
3. Select "FastAPI Backend"
4. Press F5 to start debugging

### Frontend Debugging
1. Set breakpoints in JavaScript/React files  
2. Select "React Frontend" configuration
3. Press F5 to start debugging

### Full Stack Debugging
- Use "Launch Full Stack" to debug both simultaneously

## 📝 Code Features

### IntelliSense & Autocomplete
- **Python**: Full IntelliSense for FastAPI, MongoDB, and all imports
- **React**: JSX autocomplete, prop suggestions
- **Tailwind**: Class name autocomplete and preview
- **API**: Backend endpoint autocomplete in frontend

### Code Snippets
Type these prefixes and press Tab:
- `fastapi-route` - FastAPI route template
- `react-component` - React component template  
- `tw-card` - Tailwind card component
- `mongo-query` - MongoDB query template

### Formatting
- **Auto-format on save** enabled
- **Python**: Black formatter (88 char line length)
- **JavaScript/React**: Prettier formatter
- **Import sorting**: Automatic import organization

## 🧪 Testing

### Backend API Testing
```bash
# Run comprehensive API tests
python backend_test.py
```

### Frontend Testing
```bash
cd frontend
yarn test
```

## 🔧 Customization

### Settings
Edit `.vscode/settings.json` to customize:
- Code formatting options
- Linting rules
- File associations
- Theme preferences

### Tasks
Modify `.vscode/tasks.json` to add custom build tasks or scripts

### Debug Configurations  
Update `.vscode/launch.json` to add new debug configurations

## 📦 Key Dependencies

### Backend
- **FastAPI** - Modern Python web framework
- **Motor** - Async MongoDB driver
- **Pydantic** - Data validation
- **JWT** - Authentication
- **Pandas** - File processing

### Frontend
- **React** - UI framework
- **Tailwind CSS** - Utility-first CSS
- **shadcn/ui** - Modern React components
- **Axios** - HTTP client
- **React Router** - Navigation

## 🌟 Features

### SpiritStock System Includes:
- **POS System** - Point of sale with cart management
- **Inventory Management** - Stock tracking and alerts
- **Customer Management** - Loyalty points system
- **Sales Analytics** - Top/worst sellers by category
- **Invoice Processing** - AI-powered invoice analysis
- **Sales Report Processing** - Automatic inventory deduction
- **Role-based Authentication** - Admin/Employee access control

## 🚀 Deployment

### Development
The system runs locally with hot reload enabled for both frontend and backend.

### Production Build
```bash
# Frontend production build
cd frontend
yarn build

# Backend is production-ready as-is
```

## 📞 Support

For VS Code specific issues:
1. Check the integrated terminal for error messages
2. Use the Problems panel (Ctrl+Shift+M) to see linting issues
3. Check the Output panel for extension-specific logs

The project is fully configured for an optimal VS Code development experience with debugging, IntelliSense, formatting, and testing capabilities.

Happy coding! 🎉