import React, { useState, useEffect } from "react";
import "./App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import axios from "axios";
import { Button } from "./components/ui/button";
import { Input } from "./components/ui/input";
import { Card, CardContent, CardHeader, CardTitle } from "./components/ui/card";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "./components/ui/tabs";
import { Badge } from "./components/ui/badge";
import { Alert, AlertDescription } from "./components/ui/alert";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "./components/ui/dialog";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "./components/ui/table";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "./components/ui/select";
import { Progress } from "./components/ui/progress";
import { toast } from "./hooks/use-toast";
import { Toaster } from "./components/ui/toaster";
import { 
  ShoppingCart, 
  Package, 
  Users, 
  BarChart3, 
  AlertTriangle, 
  Plus, 
  Trash2, 
  Edit, 
  LogOut,
  Upload,
  TrendingUp,
  TrendingDown,
  DollarSign,
  Calendar,
  FileText,
  Download,
  Search,
  RefreshCw,
  CheckCircle
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

// Product types offered in the Add and Edit product dialogs. Values are lowercase
// because analytics filter on the exact stored value; the API lowercases too.
const PRODUCT_TYPES = [
  { value: 'beer', label: 'Beer' },
  { value: 'wine', label: 'Wine' },
  { value: 'whiskey', label: 'Whiskey' },
  { value: 'vodka', label: 'Vodka' },
  { value: 'rum', label: 'Rum' },
  { value: 'gin', label: 'Gin' },
  { value: 'other', label: 'Other' },
];

// Imported products can have other types (e.g. "tequila"); keep the current one selectable.
const productTypeOptions = (currentType) =>
  !currentType || PRODUCT_TYPES.some((option) => option.value === currentType)
    ? PRODUCT_TYPES
    : [...PRODUCT_TYPES, { value: currentType, label: currentType }];

// Every API call sends the stored login token. When the backend answers 401
// (missing, expired or invalid token) the session is cleared and the login
// screen is shown again. A failed login itself is left to the login form.
let handleUnauthorized = () => {};

axios.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

axios.interceptors.response.use(
  (response) => response,
  (error) => {
    const isLoginRequest = error.config?.url?.endsWith('/auth/login');
    if (error.response?.status === 401 && !isLoginRequest) {
      handleUnauthorized();
    }
    return Promise.reject(error);
  }
);

// Auth context
const AuthContext = React.createContext();

const useAuth = () => {
  const context = React.useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};

const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('token');
    const role = localStorage.getItem('role');
    if (token && role) {
      setUser({ token, role });
    }
    setLoading(false);
  }, []);

  const login = (token, role, userId) => {
    localStorage.setItem('token', token);
    localStorage.setItem('role', role);
    localStorage.setItem('userId', userId);
    setUser({ token, role, userId });
  };

  const logout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('role');
    localStorage.removeItem('userId');
    setUser(null);
  };

  useEffect(() => {
    handleUnauthorized = () => {
      // Several requests can fail at once; only the first one shows a message
      if (localStorage.getItem('token')) {
        toast({ title: "Session expired", description: "Please sign in again.", variant: "destructive" });
      }
      logout();
    };
    return () => {
      handleUnauthorized = () => {};
    };
  }, []);

  return (
    <AuthContext.Provider value={{ user, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  );
};

// Login Component
const Login = () => {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [isRegistering, setIsRegistering] = useState(false);
  const { login } = useAuth();

  const handleLogin = async (e) => {
    e.preventDefault();
    try {
      const response = await axios.post(`${API}/auth/login`, { username, password });
      login(response.data.access_token, response.data.role, response.data.user_id);
      toast({ title: "Login successful!", description: "Welcome to SpiritStock" });
    } catch (error) {
      toast({ title: "Login failed", description: error.response?.data?.detail || "Invalid credentials", variant: "destructive" });
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/auth/register`, { username, password });
      toast({ title: "Registration successful!", description: "Please login with your new account." });
      setIsRegistering(false);
    } catch (error) {
      toast({ title: "Registration failed", description: error.response?.data?.detail || "Username already exists", variant: "destructive" });
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-blue-50 flex items-center justify-center p-4">
      <div className="absolute inset-0 bg-grid-pattern opacity-5"></div>
      <Card className="w-full max-w-md shadow-2xl border-0 bg-white/80 backdrop-blur-sm">
        <CardHeader className="text-center pb-2">
          <div className="w-16 h-16 bg-gradient-to-r from-blue-600 to-purple-600 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <Package className="w-8 h-8 text-white" />
          </div>
          <CardTitle className="text-3xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
            SpiritStock
          </CardTitle>
          <p className="text-gray-600 mt-2">Professional Liquor Store Management</p>
        </CardHeader>
        <CardContent className="pt-2">
          <form onSubmit={isRegistering ? handleRegister : handleLogin} className="space-y-4">
            <div className="space-y-2">
              <label className="text-sm font-medium text-gray-700">Username</label>
              <Input
                type="text"
                placeholder="Enter your username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="h-12 bg-gray-50 border-gray-200 focus:border-blue-500 focus:ring-blue-500"
                required
              />
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium text-gray-700">Password</label>
              <Input
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="h-12 bg-gray-50 border-gray-200 focus:border-blue-500 focus:ring-blue-500"
                required
              />
            </div>
            {isRegistering && (
              <p className="text-sm text-gray-600">
                New accounts get the employee role. Admin accounts are created by the seed scripts.
              </p>
            )}
            <Button type="submit" className="w-full h-12 bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 text-white font-medium">
              {isRegistering ? 'Create Account' : 'Sign In'}
            </Button>
          </form>
          <div className="mt-6 text-center">
            <button
              onClick={() => setIsRegistering(!isRegistering)}
              className="text-blue-600 hover:text-blue-700 text-sm font-medium"
            >
              {isRegistering ? 'Already have an account? Sign in' : 'Need an account? Create one'}
            </button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
};

// Dashboard Component
const Dashboard = () => {
  const [stats, setStats] = useState({});
  const { user, logout } = useAuth();

  useEffect(() => {
    fetchDashboardStats();
    const interval = setInterval(fetchDashboardStats, 30000); // Refresh every 30 seconds
    return () => clearInterval(interval);
  }, []);

  const fetchDashboardStats = async () => {
    try {
      const response = await axios.get(`${API}/dashboard/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Error fetching dashboard stats:', error);
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex justify-between items-center">
            <div className="flex items-center space-x-4">
              <div className="w-10 h-10 bg-gradient-to-r from-blue-600 to-purple-600 rounded-xl flex items-center justify-center">
                <Package className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-2xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                  SpiritStock
                </h1>
                <p className="text-sm text-gray-500">Liquor Store Management</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <Badge variant="outline" className="capitalize px-3 py-1 bg-blue-50 text-blue-700 border-blue-200">
                {user.role}
              </Badge>
              <Button onClick={logout} variant="outline" size="sm" className="border-gray-300">
                <LogOut className="w-4 h-4 mr-2" />
                Sign Out
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Dashboard Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card className="bg-gradient-to-br from-blue-500 to-blue-600 text-white border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-blue-100 text-sm font-medium">Today's Sales</p>
                  <p className="text-3xl font-bold">{stats.sales_today || 0}</p>
                  <p className="text-blue-100 text-xs mt-1">transactions</p>
                </div>
                <div className="w-12 h-12 bg-blue-400/30 rounded-xl flex items-center justify-center">
                  <ShoppingCart className="w-6 h-6 text-white" />
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-gradient-to-br from-green-500 to-green-600 text-white border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-green-100 text-sm font-medium">Today's Revenue</p>
                  <p className="text-3xl font-bold">${stats.revenue_today?.toFixed(2) || '0.00'}</p>
                  <p className="text-green-100 text-xs mt-1">total earned</p>
                </div>
                <div className="w-12 h-12 bg-green-400/30 rounded-xl flex items-center justify-center">
                  <DollarSign className="w-6 h-6 text-white" />
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-gradient-to-br from-purple-500 to-purple-600 text-white border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-purple-100 text-sm font-medium">Total Customers</p>
                  <p className="text-3xl font-bold">{stats.total_customers || 0}</p>
                  <p className="text-purple-100 text-xs mt-1">registered</p>
                </div>
                <div className="w-12 h-12 bg-purple-400/30 rounded-xl flex items-center justify-center">
                  <Users className="w-6 h-6 text-white" />
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="bg-gradient-to-br from-red-500 to-red-600 text-white border-0 shadow-lg">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-red-100 text-sm font-medium">Low Stock Items</p>
                  <p className="text-3xl font-bold">{stats.low_stock_items || 0}</p>
                  <p className="text-red-100 text-xs mt-1">need reorder</p>
                </div>
                <div className="w-12 h-12 bg-red-400/30 rounded-xl flex items-center justify-center">
                  <AlertTriangle className="w-6 h-6 text-white" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main Tabs */}
        <Tabs defaultValue="pos" className="w-full">
          <TabsList className="grid w-full grid-cols-6 mb-6 h-12 bg-white shadow-sm border">
            <TabsTrigger value="pos" className="font-medium">POS System</TabsTrigger>
            <TabsTrigger value="inventory" className="font-medium">Inventory</TabsTrigger>
            <TabsTrigger value="customers" className="font-medium">Customers</TabsTrigger>
            <TabsTrigger value="analytics" className="font-medium">Analytics</TabsTrigger>
            <TabsTrigger value="alerts" className="font-medium">Alerts</TabsTrigger>
            <TabsTrigger value="invoices" className="font-medium">Reports</TabsTrigger>
          </TabsList>

          <TabsContent value="pos">
            <POSSystem />
          </TabsContent>
          <TabsContent value="inventory">
            <InventoryManagement />
          </TabsContent>
          <TabsContent value="customers">
            <CustomerManagement />
          </TabsContent>
          <TabsContent value="analytics">
            <Analytics />
          </TabsContent>
          <TabsContent value="alerts">
            <AlertsManagement />
          </TabsContent>
          <TabsContent value="invoices">
            <ReportsManagement />
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
};

// POS System Component
const POSSystem = () => {
  const [cart, setCart] = useState([]);
  const [inventory, setInventory] = useState([]);
  const [customerMobile, setCustomerMobile] = useState('');
  const [pointsToRedeem, setPointsToRedeem] = useState(0);
  const [customerPoints, setCustomerPoints] = useState(0);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchInventory();
  }, []);

  const fetchInventory = async () => {
    try {
      const response = await axios.get(`${API}/inventory`);
      setInventory(response.data);
    } catch (error) {
      console.error('Error fetching inventory:', error);
    }
  };

  const filteredInventory = inventory.filter(item =>
    item.brand.toLowerCase().includes(searchTerm.toLowerCase()) ||
    item.type.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const addToCart = (item) => {
    const existingItem = cart.find(cartItem => cartItem.id === item.id);
    if (existingItem) {
      setCart(cart.map(cartItem => 
        cartItem.id === item.id 
          ? { ...cartItem, quantity: cartItem.quantity + 1 }
          : cartItem
      ));
    } else {
      setCart([...cart, { ...item, quantity: 1 }]);
    }
    toast({ title: "Added to cart", description: `${item.brand} added successfully` });
  };

  const removeFromCart = (itemId) => {
    setCart(cart.filter(item => item.id !== itemId));
  };

  const updateCartQuantity = (itemId, quantity) => {
    if (quantity <= 0) {
      removeFromCart(itemId);
    } else {
      setCart(cart.map(item => 
        item.id === itemId ? { ...item, quantity } : item
      ));
    }
  };

  const checkCustomerPoints = async () => {
    if (customerMobile) {
      try {
        const response = await axios.get(`${API}/customers/${customerMobile}`);
        setCustomerPoints(response.data.points_balance);
      } catch (error) {
        setCustomerPoints(0);
      }
    }
  };

  const calculateTotal = () => {
    const subtotal = cart.reduce((total, item) => total + (item.price * item.quantity), 0);
    const discount = pointsToRedeem * 0.01;
    return Math.max(0, subtotal - discount);
  };

  const processSale = async () => {
    if (cart.length === 0) {
      toast({ title: "Cart is empty", description: "Please add items to cart before checkout", variant: "destructive" });
      return;
    }

    try {
      const saleData = {
        customer_mobile: customerMobile || null,
        items: cart.map(item => ({
          inventory_id: item.id,
          quantity: item.quantity,
          price: item.price
        })),
        points_to_redeem: pointsToRedeem
      };

      await axios.post(`${API}/sales`, saleData);
      toast({ 
        title: "Sale completed successfully!", 
        description: `Total: $${calculateTotal().toFixed(2)}${pointsToRedeem > 0 ? ` (${pointsToRedeem} points redeemed)` : ''}` 
      });
      setCart([]);
      setCustomerMobile('');
      setPointsToRedeem(0);
      setCustomerPoints(0);
      fetchInventory(); // Refresh inventory
    } catch (error) {
      toast({ title: "Sale failed", description: error.response?.data?.detail, variant: "destructive" });
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* Product Selection */}
      <div className="lg:col-span-2">
        <Card className="shadow-lg border-0">
          <CardHeader className="pb-4">
            <div className="flex justify-between items-center">
              <CardTitle className="text-xl">Product Catalog</CardTitle>
              <div className="flex items-center space-x-2">
                <Search className="w-4 h-4 text-gray-400" />
                <Input
                  placeholder="Search products..."
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-64"
                />
                <Button onClick={fetchInventory} variant="outline" size="sm">
                  <RefreshCw className="w-4 h-4" />
                </Button>
              </div>
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {filteredInventory.filter(item => item.quantity > 0).map(item => (
                <Card 
                  key={item.id} 
                  className="cursor-pointer hover:shadow-md transition-all duration-200 border hover:border-blue-300" 
                  onClick={() => addToCart(item)}
                >
                  <CardContent className="p-4">
                    <div className="flex justify-between items-start mb-2">
                      <h3 className="font-semibold text-gray-900">{item.brand}</h3>
                      <Badge variant={item.quantity <= item.reorder_level ? "destructive" : "secondary"}>
                        {item.quantity}
                      </Badge>
                    </div>
                    <p className="text-sm text-gray-600 mb-3">{item.size_ml}ml • {item.type}</p>
                    <div className="flex justify-between items-center">
                      <span className="text-lg font-bold text-green-600">${item.price}</span>
                      <span className="text-xs text-gray-500">In Stock: {item.quantity}</span>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Cart and Checkout */}
      <div>
        <Card className="shadow-lg border-0">
          <CardHeader>
            <CardTitle className="flex items-center">
              <ShoppingCart className="w-5 h-5 mr-2" />
              Shopping Cart ({cart.length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            {cart.length === 0 ? (
              <div className="text-center py-8">
                <ShoppingCart className="w-12 h-12 text-gray-300 mx-auto mb-4" />
                <p className="text-gray-500">Your cart is empty</p>
                <p className="text-sm text-gray-400 mt-1">Click on products to add them</p>
              </div>
            ) : (
              <>
                <div className="space-y-3 mb-6 max-h-64 overflow-y-auto">
                  {cart.map(item => (
                    <div key={item.id} className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
                      <div className="flex-1">
                        <p className="font-semibold text-sm">{item.brand}</p>
                        <p className="text-xs text-gray-600">{item.size_ml}ml • ${item.price}</p>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Input
                          type="number"
                          value={item.quantity}
                          onChange={(e) => updateCartQuantity(item.id, parseInt(e.target.value))}
                          className="w-16 h-8 text-center"
                          min="1"
                        />
                        <span className="text-sm font-bold w-16 text-right">${(item.price * item.quantity).toFixed(2)}</span>
                        <Button size="sm" variant="outline" onClick={() => removeFromCart(item.id)}>
                          <Trash2 className="w-3 h-3" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="border-t pt-4 space-y-4">
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Customer Mobile (Optional)</label>
                    <Input
                      placeholder="Enter mobile number"
                      value={customerMobile}
                      onChange={(e) => setCustomerMobile(e.target.value)}
                      onBlur={checkCustomerPoints}
                      className="h-10"
                    />
                  </div>
                  
                  {customerPoints > 0 && (
                    <div className="bg-blue-50 p-3 rounded-lg">
                      <p className="text-sm text-blue-700 font-medium">Available: {customerPoints} points (${(customerPoints * 0.01).toFixed(2)})</p>
                      <Input
                        type="number"
                        placeholder="Points to redeem"
                        value={pointsToRedeem}
                        onChange={(e) => setPointsToRedeem(Math.min(parseInt(e.target.value) || 0, customerPoints))}
                        max={customerPoints}
                        className="mt-2 h-8"
                      />
                    </div>
                  )}

                  <div className="bg-gray-50 p-4 rounded-lg">
                    <div className="flex justify-between text-sm mb-2">
                      <span>Subtotal:</span>
                      <span>${cart.reduce((total, item) => total + (item.price * item.quantity), 0).toFixed(2)}</span>
                    </div>
                    {pointsToRedeem > 0 && (
                      <div className="flex justify-between text-sm mb-2 text-green-600">
                        <span>Points Discount:</span>
                        <span>-${(pointsToRedeem * 0.01).toFixed(2)}</span>
                      </div>
                    )}
                    <div className="flex justify-between text-lg font-bold border-t pt-2">
                      <span>Total:</span>
                      <span>${calculateTotal().toFixed(2)}</span>
                    </div>
                  </div>

                  <Button onClick={processSale} className="w-full h-12 bg-gradient-to-r from-green-600 to-green-700 hover:from-green-700 hover:to-green-800">
                    <CheckCircle className="w-4 h-4 mr-2" />
                    Complete Sale
                  </Button>
                </div>
              </>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// Enhanced Inventory Management
const InventoryManagement = () => {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const [inventory, setInventory] = useState([]);
  const [isAddDialogOpen, setIsAddDialogOpen] = useState(false);
  const [editItem, setEditItem] = useState(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [newItem, setNewItem] = useState({
    brand: '',
    size_ml: '',
    type: '',
    quantity: '',
    reorder_level: '',
    price: ''
  });

  useEffect(() => {
    fetchInventory();
  }, []);

  const fetchInventory = async () => {
    try {
      const response = await axios.get(`${API}/inventory`);
      setInventory(response.data);
    } catch (error) {
      console.error('Error fetching inventory:', error);
    }
  };

  const addInventoryItem = async () => {
    try {
      await axios.post(`${API}/inventory`, {
        ...newItem,
        size_ml: parseInt(newItem.size_ml),
        quantity: parseInt(newItem.quantity),
        reorder_level: parseInt(newItem.reorder_level),
        price: parseFloat(newItem.price)
      });
      toast({ title: "Success!", description: "Inventory item added successfully" });
      setIsAddDialogOpen(false);
      setNewItem({
        brand: '',
        size_ml: '',
        type: '',
        quantity: '',
        reorder_level: '',
        price: ''
      });
      fetchInventory();
    } catch (error) {
      toast({ title: "Error", description: error.response?.data?.detail, variant: "destructive" });
    }
  };

  const saveEditedItem = async () => {
    try {
      await axios.put(`${API}/inventory/${editItem.id}`, {
        brand: editItem.brand,
        type: editItem.type,
        size_ml: parseInt(editItem.size_ml),
        quantity: parseInt(editItem.quantity),
        reorder_level: parseInt(editItem.reorder_level),
        price: parseFloat(editItem.price)
      });
      toast({ title: "Product updated", description: `${editItem.brand} saved` });
      setEditItem(null);
      fetchInventory();
    } catch (error) {
      const detail = error.response?.data?.detail;
      toast({ title: "Update failed", description: typeof detail === 'string' ? detail : "Check the values and try again", variant: "destructive" });
    }
  };

  const deleteItem = async (item) => {
    if (!window.confirm(`Delete ${item.brand} (${item.size_ml}ml)? This cannot be undone.`)) {
      return;
    }
    try {
      await axios.delete(`${API}/inventory/${item.id}`);
      toast({ title: "Product deleted", description: `${item.brand} removed from inventory` });
      fetchInventory();
    } catch (error) {
      toast({ title: "Delete failed", description: error.response?.data?.detail, variant: "destructive" });
    }
  };

  const filteredInventory = inventory.filter(item =>
    item.brand.toLowerCase().includes(searchTerm.toLowerCase()) ||
    item.type.toLowerCase().includes(searchTerm.toLowerCase())
  );

  const editField = (field) => ({
    value: editItem?.[field] ?? '',
    onChange: (e) => setEditItem({ ...editItem, [field]: e.target.value })
  });

  return (
    <Card className="shadow-lg border-0">
      <CardHeader className="flex flex-row items-center justify-between">
        <div>
          <CardTitle className="text-xl">Inventory Management</CardTitle>
          <p className="text-sm text-gray-600 mt-1">Manage your product catalog and stock levels</p>
        </div>
        <div className="flex items-center space-x-3">
          <div className="flex items-center space-x-2">
            <Search className="w-4 h-4 text-gray-400" />
            <Input
              placeholder="Search inventory..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-64"
            />
          </div>
          {isAdmin && (
          <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
            <DialogTrigger asChild>
              <Button className="bg-gradient-to-r from-blue-600 to-purple-600">
                <Plus className="w-4 h-4 mr-2" />
                Add Product
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-md">
              <DialogHeader>
                <DialogTitle>Add New Product</DialogTitle>
              </DialogHeader>
              <div className="space-y-4">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Brand Name</label>
                  <Input
                    placeholder="e.g., Jack Daniel's"
                    value={newItem.brand}
                    onChange={(e) => setNewItem({...newItem, brand: e.target.value})}
                  />
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Size (ml)</label>
                    <Input
                      placeholder="750"
                      type="number"
                      value={newItem.size_ml}
                      onChange={(e) => setNewItem({...newItem, size_ml: e.target.value})}
                    />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Type</label>
                    <Select value={newItem.type} onValueChange={(value) => setNewItem({...newItem, type: value})}>
                      <SelectTrigger>
                        <SelectValue placeholder="Select type" />
                      </SelectTrigger>
                      <SelectContent>
                        {PRODUCT_TYPES.map((option) => (
                          <SelectItem key={option.value} value={option.value}>{option.label}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Quantity</label>
                    <Input
                      placeholder="50"
                      type="number"
                      value={newItem.quantity}
                      onChange={(e) => setNewItem({...newItem, quantity: e.target.value})}
                    />
                  </div>
                  <div className="space-y-2">
                    <label className="text-sm font-medium">Reorder Level</label>
                    <Input
                      placeholder="10"
                      type="number"
                      value={newItem.reorder_level}
                      onChange={(e) => setNewItem({...newItem, reorder_level: e.target.value})}
                    />
                  </div>
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Price ($)</label>
                  <Input
                    placeholder="29.99"
                    type="number"
                    step="0.01"
                    value={newItem.price}
                    onChange={(e) => setNewItem({...newItem, price: e.target.value})}
                  />
                </div>
                <Button onClick={addInventoryItem} className="w-full">
                  Add Product
                </Button>
              </div>
            </DialogContent>
          </Dialog>
          )}
        </div>
      </CardHeader>
      <Dialog open={editItem !== null} onOpenChange={(open) => { if (!open) setEditItem(null); }}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Edit Product</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div className="space-y-2">
              <label className="text-sm font-medium">Brand Name</label>
              <Input {...editField('brand')} />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-2">
                <label className="text-sm font-medium">Size (ml)</label>
                <Input type="number" {...editField('size_ml')} />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Type</label>
                <Select value={editItem?.type ?? ''} onValueChange={(value) => setEditItem({ ...editItem, type: value })}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select type" />
                  </SelectTrigger>
                  <SelectContent>
                    {productTypeOptions(editItem?.type).map((option) => (
                      <SelectItem key={option.value} value={option.value}>{option.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-2">
                <label className="text-sm font-medium">Quantity</label>
                <Input type="number" {...editField('quantity')} />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Reorder Level</label>
                <Input type="number" {...editField('reorder_level')} />
              </div>
            </div>
            <div className="space-y-2">
              <label className="text-sm font-medium">Price ($)</label>
              <Input type="number" step="0.01" {...editField('price')} />
            </div>
            <Button onClick={saveEditedItem} className="w-full">
              Save Changes
            </Button>
          </div>
        </DialogContent>
      </Dialog>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Product</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Size</TableHead>
              <TableHead>Stock</TableHead>
              <TableHead>Reorder Level</TableHead>
              <TableHead>Price</TableHead>
              {isAdmin && <TableHead>Actions</TableHead>}
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredInventory.map(item => (
              <TableRow key={item.id} className={item.quantity <= item.reorder_level ? "bg-red-50" : ""}>
                <TableCell className="font-medium">{item.brand}</TableCell>
                <TableCell>
                  <Badge variant="outline" className="capitalize">
                    {item.type}
                  </Badge>
                </TableCell>
                <TableCell>{item.size_ml}ml</TableCell>
                <TableCell>
                  <Badge variant={item.quantity <= item.reorder_level ? "destructive" : "default"} className="font-bold">
                    {item.quantity}
                  </Badge>
                  {item.quantity <= item.reorder_level && (
                    <AlertTriangle className="w-4 h-4 text-red-500 inline ml-2" />
                  )}
                </TableCell>
                <TableCell>{item.reorder_level}</TableCell>
                <TableCell className="font-semibold">${item.price}</TableCell>
                {isAdmin && (
                <TableCell>
                  <div className="flex space-x-2">
                    <Button size="sm" variant="outline" aria-label={`Edit ${item.brand}`} onClick={() => setEditItem({ ...item })}>
                      <Edit className="w-3 h-3" />
                    </Button>
                    <Button size="sm" variant="outline" aria-label={`Delete ${item.brand}`} onClick={() => deleteItem(item)}>
                      <Trash2 className="w-3 h-3" />
                    </Button>
                  </div>
                </TableCell>
                )}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
};

// Enhanced Customer Management
const CustomerManagement = () => {
  const [customers, setCustomers] = useState([]);
  const [searchTerm, setSearchTerm] = useState('');

  useEffect(() => {
    fetchCustomers();
  }, []);

  const fetchCustomers = async () => {
    try {
      const response = await axios.get(`${API}/customers`);
      setCustomers(response.data);
    } catch (error) {
      console.error('Error fetching customers:', error);
    }
  };

  const filteredCustomers = customers.filter(customer =>
    customer.mobile_number.includes(searchTerm) ||
    (customer.name && customer.name.toLowerCase().includes(searchTerm.toLowerCase()))
  );

  return (
    <Card className="shadow-lg border-0">
      <CardHeader>
        <div className="flex justify-between items-center">
          <div>
            <CardTitle className="text-xl">Customer Management</CardTitle>
            <p className="text-sm text-gray-600 mt-1">Track customer loyalty and purchase history</p>
          </div>
          <div className="flex items-center space-x-2">
            <Search className="w-4 h-4 text-gray-400" />
            <Input
              placeholder="Search customers..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-64"
            />
          </div>
        </div>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Mobile Number</TableHead>
              <TableHead>Name</TableHead>
              <TableHead>Loyalty Points</TableHead>
              <TableHead>Points Value</TableHead>
              <TableHead>Member Since</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {filteredCustomers.map(customer => (
              <TableRow key={customer.id}>
                <TableCell className="font-medium">{customer.mobile_number}</TableCell>
                <TableCell>{customer.name || 'Not provided'}</TableCell>
                <TableCell>
                  <Badge variant="outline" className="bg-blue-50 text-blue-700">
                    {customer.points_balance} points
                  </Badge>
                </TableCell>
                <TableCell className="font-semibold text-green-600">
                  ${(customer.points_balance * 0.01).toFixed(2)}
                </TableCell>
                <TableCell>{new Date(customer.created_at).toLocaleDateString()}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
};

// Enhanced Analytics Component
const Analytics = () => {
  const [selectedCategory, setSelectedCategory] = useState('beer');
  const [topSellers, setTopSellers] = useState([]);
  const [worstSellers, setWorstSellers] = useState([]);

  useEffect(() => {
    fetchAnalytics();
  }, [selectedCategory]);

  const fetchAnalytics = async () => {
    try {
      const [topResponse, worstResponse] = await Promise.all([
        axios.get(`${API}/analytics/top-sellers/${selectedCategory}`),
        axios.get(`${API}/analytics/worst-sellers/${selectedCategory}`)
      ]);
      setTopSellers(topResponse.data);
      setWorstSellers(worstResponse.data);
    } catch (error) {
      console.error('Error fetching analytics:', error);
    }
  };

  return (
    <div className="space-y-6">
      <Card className="shadow-lg border-0">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-xl">Sales Analytics</CardTitle>
              <p className="text-sm text-gray-600 mt-1">Track product performance by category</p>
            </div>
            <Select value={selectedCategory} onValueChange={setSelectedCategory}>
              <SelectTrigger className="w-48">
                <SelectValue placeholder="Select category" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="beer">🍺 Beer</SelectItem>
                <SelectItem value="wine">🍷 Wine</SelectItem>
                <SelectItem value="whiskey">🥃 Whiskey</SelectItem>
                <SelectItem value="vodka">🍸 Vodka</SelectItem>
                <SelectItem value="rum">🏴‍☠️ Rum</SelectItem>
                <SelectItem value="gin">🍸 Gin</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </CardHeader>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="shadow-lg border-0">
          <CardHeader>
            <CardTitle className="flex items-center text-green-700">
              <TrendingUp className="w-5 h-5 mr-2" />
              Best Performers - {selectedCategory}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {topSellers.length === 0 ? (
                <p className="text-gray-500 text-center py-8">No sales data available for this category</p>
              ) : (
                topSellers.map((item, index) => (
                  <div key={item.inventory_id} className="flex justify-between items-center p-3 bg-green-50 rounded-lg">
                    <div className="flex items-center space-x-3">
                      <div className="w-8 h-8 bg-green-100 rounded-full flex items-center justify-center">
                        <span className="text-sm font-bold text-green-700">#{index + 1}</span>
                      </div>
                      <div>
                        <p className="font-semibold">{item.product.brand}</p>
                        <p className="text-sm text-gray-600">{item.product.size_ml}ml</p>
                      </div>
                    </div>
                    <Badge variant="default" className="bg-green-100 text-green-800">
                      {item.total_sold} sold
                    </Badge>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>

        <Card className="shadow-lg border-0">
          <CardHeader>
            <CardTitle className="flex items-center text-red-700">
              <TrendingDown className="w-5 h-5 mr-2" />
              Needs Attention - {selectedCategory}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {worstSellers.length === 0 ? (
                <p className="text-gray-500 text-center py-8">No sales data available for this category</p>
              ) : (
                worstSellers.map((item, index) => (
                  <div key={item.inventory_id} className="flex justify-between items-center p-3 bg-red-50 rounded-lg">
                    <div className="flex items-center space-x-3">
                      <div className="w-8 h-8 bg-red-100 rounded-full flex items-center justify-center">
                        <span className="text-sm font-bold text-red-700">#{index + 1}</span>
                      </div>
                      <div>
                        <p className="font-semibold">{item.product.brand}</p>
                        <p className="text-sm text-gray-600">{item.product.size_ml}ml</p>
                      </div>
                    </div>
                    <Badge variant="outline" className="border-red-200 text-red-700">
                      {item.total_sold} sold
                    </Badge>
                  </div>
                ))
              )}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// Enhanced Alerts Management
const AlertsManagement = () => {
  const [alerts, setAlerts] = useState([]);

  useEffect(() => {
    fetchAlerts();
  }, []);

  const fetchAlerts = async () => {
    try {
      const response = await axios.get(`${API}/alerts`);
      setAlerts(response.data);
    } catch (error) {
      console.error('Error fetching alerts:', error);
    }
  };

  const resolveAlert = async (alertId) => {
    try {
      await axios.put(`${API}/alerts/${alertId}/resolve`);
      toast({ title: "Alert resolved", description: "Alert has been marked as resolved" });
      fetchAlerts();
    } catch (error) {
      toast({ title: "Failed to resolve alert", variant: "destructive" });
    }
  };

  return (
    <Card className="shadow-lg border-0">
      <CardHeader>
        <CardTitle className="flex items-center">
          <AlertTriangle className="w-5 h-5 mr-2 text-red-500" />
          Stock Alerts ({alerts.length})
        </CardTitle>
        <p className="text-sm text-gray-600">Monitor inventory levels and take action when needed</p>
      </CardHeader>
      <CardContent>
        {alerts.length === 0 ? (
          <div className="text-center py-8">
            <CheckCircle className="w-12 h-12 text-green-400 mx-auto mb-4" />
            <p className="text-gray-500">No active alerts</p>
            <p className="text-sm text-gray-400 mt-1">All inventory levels are healthy</p>
          </div>
        ) : (
          <div className="space-y-3">
            {alerts.map(alert => (
              <Alert key={alert.id} className="border-red-200 bg-red-50">
                <AlertTriangle className="h-4 w-4 text-red-600" />
                <AlertDescription className="flex justify-between items-center">
                  <span className="text-red-800">{alert.message}</span>
                  <Button size="sm" onClick={() => resolveAlert(alert.id)} className="bg-red-600 hover:bg-red-700">
                    Resolve
                  </Button>
                </AlertDescription>
              </Alert>
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  );
};

// Reports Management: supplier invoice and sales report imports (admin only)
const ReportsManagement = () => {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isProcessing, setIsProcessing] = useState(false);
  const [activeTab, setActiveTab] = useState('invoices');
  const [lastResult, setLastResult] = useState(null);

  const uploadFile = async (event, endpoint, label) => {
    const input = event.target;
    const file = input.files[0];
    if (!file) return;

    setIsProcessing(true);
    setUploadProgress(0);
    setLastResult(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API}/${endpoint}`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (progress) => {
          if (progress.total) {
            setUploadProgress(Math.round((progress.loaded * 100) / progress.total));
          }
        }
      });
      const updates = response.data.updates || [];
      const warnings = updates.filter(line => line.startsWith('Warning'));
      setLastResult({ label, fileName: file.name, updates });
      toast({
        title: `${label} processed`,
        description: `${updates.length - warnings.length} rows applied${warnings.length ? `, ${warnings.length} not matched` : ''}`
      });
    } catch (error) {
      const detail = error.response?.data?.detail;
      toast({
        title: `Failed to process ${label.toLowerCase()}`,
        description: typeof detail === 'string' ? detail : "Please check the file format",
        variant: "destructive"
      });
    } finally {
      setIsProcessing(false);
      setUploadProgress(0);
      input.value = '';  // allow re-uploading the same file
    }
  };

  const handleInvoiceUpload = (event) => uploadFile(event, 'invoices/process', 'Invoice');
  const handleSalesReportUpload = (event) => uploadFile(event, 'sales/process-report', 'Sales report');

  if (!isAdmin) {
    return (
      <Card className="shadow-lg border-0">
        <CardHeader>
          <CardTitle className="flex items-center">
            <FileText className="w-5 h-5 mr-2" />
            Reports & Document Processing
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-sm text-gray-600">
            Importing supplier invoices and sales reports changes stock levels and is limited to admin accounts.
          </p>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="shadow-lg border-0">
      <CardHeader>
        <CardTitle className="flex items-center">
          <FileText className="w-5 h-5 mr-2" />
          Reports & Document Processing
        </CardTitle>
        <p className="text-sm text-gray-600">Upload and process invoices and sales reports</p>
      </CardHeader>
      <CardContent>
        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-2 mb-6">
            <TabsTrigger value="invoices">📄 Supplier Invoices</TabsTrigger>
            <TabsTrigger value="sales">📊 Sales Reports</TabsTrigger>
          </TabsList>

          <TabsContent value="invoices" className="space-y-6">
            <div className="bg-blue-50 p-6 rounded-lg border-2 border-dashed border-blue-200">
              <div className="text-center">
                <Upload className="w-12 h-12 text-blue-500 mx-auto mb-4" />
                <h3 className="text-lg font-semibold text-blue-900 mb-2">Upload Supplier Invoice</h3>
                <p className="text-blue-700 mb-4">
                  Line items are read from the invoice's columns and added to inventory
                </p>
                
                {isProcessing && activeTab === 'invoices' && (
                  <div className="mb-4">
                    <Progress value={uploadProgress} className="w-full" />
                    <p className="text-sm text-blue-600 mt-2">Uploading invoice... {uploadProgress}%</p>
                  </div>
                )}
                
                <input
                  type="file"
                  accept=".pdf,.xlsx,.xls"
                  onChange={handleInvoiceUpload}
                  disabled={isProcessing}
                  className="hidden"
                  id="invoice-upload"
                />
                <Button 
                  onClick={() => document.getElementById('invoice-upload').click()}
                  disabled={isProcessing}
                  className="bg-blue-600 hover:bg-blue-700"
                >
                  {isProcessing ? 'Processing...' : 'Choose Invoice File'}
                </Button>
                <p className="text-xs text-gray-500 mt-2">Supports PDF, Excel (.xlsx, .xls)</p>
              </div>
            </div>

            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-semibold mb-2">How it works:</h4>
              <ol className="text-sm text-gray-600 space-y-1">
                <li>1. Upload your supplier invoice (Excel, or a PDF with a ruled table or one item per line)</li>
                <li>2. Columns are matched by header name: brand, size, type, quantity and unit price</li>
                <li>3. Matching products (same brand, size and type) are topped up</li>
                <li>4. New products are added with a reorder level of 10</li>
              </ol>
            </div>
          </TabsContent>

          <TabsContent value="sales" className="space-y-6">
            <div className="bg-green-50 p-6 rounded-lg border-2 border-dashed border-green-200">
              <div className="text-center">
                <Download className="w-12 h-12 text-green-500 mx-auto mb-4" />
                <h3 className="text-lg font-semibold text-green-900 mb-2">Upload Sales Report</h3>
                <p className="text-green-700 mb-4">
                  Process external sales data and deduct the sold quantities from inventory
                </p>
                
                {isProcessing && activeTab === 'sales' && (
                  <div className="mb-4">
                    <Progress value={uploadProgress} className="w-full" />
                    <p className="text-sm text-green-600 mt-2">Uploading sales report... {uploadProgress}%</p>
                  </div>
                )}
                
                <input
                  type="file"
                  accept=".csv,.xlsx,.xls"
                  onChange={handleSalesReportUpload}
                  disabled={isProcessing}
                  className="hidden"
                  id="sales-upload"
                />
                <Button 
                  onClick={() => document.getElementById('sales-upload').click()}
                  disabled={isProcessing}
                  className="bg-green-600 hover:bg-green-700"
                >
                  {isProcessing ? 'Processing...' : 'Choose Sales Report'}
                </Button>
                <p className="text-xs text-gray-500 mt-2">Supports CSV, Excel (.xlsx, .xls)</p>
              </div>
            </div>

            <div className="bg-gray-50 p-4 rounded-lg">
              <h4 className="font-semibold mb-2">Sales Report Processing:</h4>
              <ol className="text-sm text-gray-600 space-y-1">
                <li>1. Upload your sales report with brand, size, type and quantity columns</li>
                <li>2. System matches products with existing inventory</li>
                <li>3. Quantities are deducted from stock (never below zero)</li>
                <li>4. Low stock alerts are triggered if needed</li>
              </ol>
            </div>
          </TabsContent>
        </Tabs>

        {lastResult && (
          <div className="mt-6 bg-white border rounded-lg p-4">
            <h4 className="font-semibold mb-2">{lastResult.label}: {lastResult.fileName}</h4>
            <ul className="text-sm text-gray-600 space-y-1 max-h-48 overflow-y-auto">
              {lastResult.updates.map((line, index) => (
                <li key={index}>{line}</li>
              ))}
            </ul>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

// Main App Component
function App() {
  return (
    <AuthProvider>
      <div className="App">
        <BrowserRouter>
          <Routes>
            <Route path="/" element={<AppContent />} />
          </Routes>
        </BrowserRouter>
        <Toaster />
      </div>
    </AuthProvider>
  );
}

const AppContent = () => {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-white">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p className="text-gray-600">Loading SpiritStock...</p>
        </div>
      </div>
    );
  };

  return user ? <Dashboard /> : <Login />;
};

export default App;