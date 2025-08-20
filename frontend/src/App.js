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
  Calendar
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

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
  const [role, setRole] = useState('employee');
  const { login } = useAuth();

  const handleLogin = async (e) => {
    e.preventDefault();
    try {
      const response = await axios.post(`${API}/auth/login`, { username, password });
      login(response.data.access_token, response.data.role, response.data.user_id);
      toast({ title: "Login successful!" });
    } catch (error) {
      toast({ title: "Login failed", description: error.response?.data?.detail || "Invalid credentials", variant: "destructive" });
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    try {
      await axios.post(`${API}/auth/register`, { username, password, role });
      toast({ title: "Registration successful! Please login." });
      setIsRegistering(false);
    } catch (error) {
      toast({ title: "Registration failed", description: error.response?.data?.detail || "Username already exists", variant: "destructive" });
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900 flex items-center justify-center p-4">
      <Card className="w-full max-w-md bg-white/10 backdrop-blur-lg border-white/20">
        <CardHeader className="text-center">
          <CardTitle className="text-2xl font-bold text-white mb-2">SpiritStock</CardTitle>
          <p className="text-gray-300">Liquor Store Management System</p>
        </CardHeader>
        <CardContent>
          <form onSubmit={isRegistering ? handleRegister : handleLogin} className="space-y-4">
            <Input
              type="text"
              placeholder="Username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="bg-white/10 border-white/20 text-white placeholder:text-gray-400"
              required
            />
            <Input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="bg-white/10 border-white/20 text-white placeholder:text-gray-400"
              required
            />
            {isRegistering && (
              <Select value={role} onValueChange={setRole}>
                <SelectTrigger className="bg-white/10 border-white/20 text-white">
                  <SelectValue placeholder="Select role" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="admin">Admin</SelectItem>
                  <SelectItem value="employee">Employee</SelectItem>
                </SelectContent>
              </Select>
            )}
            <Button type="submit" className="w-full bg-purple-600 hover:bg-purple-700">
              {isRegistering ? 'Register' : 'Login'}
            </Button>
          </form>
          <div className="mt-4 text-center">
            <button
              onClick={() => setIsRegistering(!isRegistering)}
              className="text-purple-300 hover:text-purple-200 text-sm"
            >
              {isRegistering ? 'Already have an account? Login' : 'Need an account? Register'}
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
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex justify-between items-center">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-gradient-to-r from-purple-600 to-blue-600 rounded-lg flex items-center justify-center">
                <Package className="w-5 h-5 text-white" />
              </div>
              <h1 className="text-2xl font-bold text-gray-900">SpiritStock</h1>
            </div>
            <div className="flex items-center space-x-4">
              <Badge variant="outline" className="capitalize">{user.role}</Badge>
              <Button onClick={logout} variant="outline" size="sm">
                <LogOut className="w-4 h-4 mr-2" />
                Logout
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Dashboard Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card className="bg-gradient-to-r from-blue-500 to-blue-600 text-white">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-blue-100">Sales Today</p>
                  <p className="text-2xl font-bold">{stats.sales_today || 0}</p>
                </div>
                <ShoppingCart className="w-8 h-8 text-blue-200" />
              </div>
            </CardContent>
          </Card>
          <Card className="bg-gradient-to-r from-green-500 to-green-600 text-white">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-green-100">Revenue Today</p>
                  <p className="text-2xl font-bold">${stats.revenue_today?.toFixed(2) || '0.00'}</p>
                </div>
                <DollarSign className="w-8 h-8 text-green-200" />
              </div>
            </CardContent>
          </Card>
          <Card className="bg-gradient-to-r from-purple-500 to-purple-600 text-white">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-purple-100">Total Customers</p>
                  <p className="text-2xl font-bold">{stats.total_customers || 0}</p>
                </div>
                <Users className="w-8 h-8 text-purple-200" />
              </div>
            </CardContent>
          </Card>
          <Card className="bg-gradient-to-r from-red-500 to-red-600 text-white">
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-red-100">Low Stock Items</p>
                  <p className="text-2xl font-bold">{stats.low_stock_items || 0}</p>
                </div>
                <AlertTriangle className="w-8 h-8 text-red-200" />
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Main Tabs */}
        <Tabs defaultValue="pos" className="w-full">
          <TabsList className="grid w-full grid-cols-6 mb-6">
            <TabsTrigger value="pos">POS</TabsTrigger>
            <TabsTrigger value="inventory">Inventory</TabsTrigger>
            <TabsTrigger value="customers">Customers</TabsTrigger>
            <TabsTrigger value="analytics">Analytics</TabsTrigger>
            <TabsTrigger value="alerts">Alerts</TabsTrigger>
            <TabsTrigger value="invoices">Invoices</TabsTrigger>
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
            <InvoiceProcessor />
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
    const discount = pointsToRedeem * 0.01; // $0.01 per point
    return Math.max(0, subtotal - discount);
  };

  const processSale = async () => {
    if (cart.length === 0) {
      toast({ title: "Cart is empty", variant: "destructive" });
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
      toast({ title: "Sale completed successfully!" });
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
        <Card>
          <CardHeader>
            <CardTitle>Products</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
              {inventory.filter(item => item.quantity > 0).map(item => (
                <Card key={item.id} className="cursor-pointer hover:shadow-md transition-shadow" onClick={() => addToCart(item)}>
                  <CardContent className="p-4">
                    <h3 className="font-semibold">{item.brand}</h3>
                    <p className="text-sm text-gray-600">{item.size_ml}ml {item.type}</p>
                    <div className="flex justify-between items-center mt-2">
                      <span className="font-bold text-green-600">${item.price}</span>
                      <span className="text-sm">Stock: {item.quantity}</span>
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
        <Card>
          <CardHeader>
            <CardTitle>Cart</CardTitle>
          </CardHeader>
          <CardContent>
            {cart.length === 0 ? (
              <p className="text-gray-500">Cart is empty</p>
            ) : (
              <>
                <div className="space-y-2 mb-4">
                  {cart.map(item => (
                    <div key={item.id} className="flex justify-between items-center">
                      <div className="flex-1">
                        <p className="font-semibold text-sm">{item.brand}</p>
                        <p className="text-xs text-gray-600">{item.size_ml}ml</p>
                      </div>
                      <div className="flex items-center space-x-2">
                        <Input
                          type="number"
                          value={item.quantity}
                          onChange={(e) => updateCartQuantity(item.id, parseInt(e.target.value))}
                          className="w-16 h-8"
                          min="1"
                        />
                        <span className="text-sm font-bold">${(item.price * item.quantity).toFixed(2)}</span>
                        <Button size="sm" variant="outline" onClick={() => removeFromCart(item.id)}>
                          <Trash2 className="w-3 h-3" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="border-t pt-4 space-y-3">
                  <Input
                    placeholder="Customer mobile number"
                    value={customerMobile}
                    onChange={(e) => setCustomerMobile(e.target.value)}
                    onBlur={checkCustomerPoints}
                  />
                  
                  {customerPoints > 0 && (
                    <div>
                      <p className="text-sm text-gray-600">Available points: {customerPoints}</p>
                      <Input
                        type="number"
                        placeholder="Points to redeem"
                        value={pointsToRedeem}
                        onChange={(e) => setPointsToRedeem(Math.min(parseInt(e.target.value) || 0, customerPoints))}
                        max={customerPoints}
                      />
                    </div>
                  )}

                  <div className="text-lg font-bold">
                    Total: ${calculateTotal().toFixed(2)}
                  </div>

                  <Button onClick={processSale} className="w-full">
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

// Inventory Management Component
const InventoryManagement = () => {
  const [inventory, setInventory] = useState([]);
  const [isAddDialogOpen, setIsAddDialogOpen] = useState(false);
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
      toast({ title: "Inventory item added successfully!" });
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
      toast({ title: "Failed to add item", description: error.response?.data?.detail, variant: "destructive" });
    }
  };

  return (
    <Card>
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>Inventory Management</CardTitle>
        <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
          <DialogTrigger asChild>
            <Button>
              <Plus className="w-4 h-4 mr-2" />
              Add Item
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Add New Inventory Item</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <Input
                placeholder="Brand"
                value={newItem.brand}
                onChange={(e) => setNewItem({...newItem, brand: e.target.value})}
              />
              <Input
                placeholder="Size (ml)"
                type="number"
                value={newItem.size_ml}
                onChange={(e) => setNewItem({...newItem, size_ml: e.target.value})}
              />
              <Select value={newItem.type} onValueChange={(value) => setNewItem({...newItem, type: value})}>
                <SelectTrigger>
                  <SelectValue placeholder="Type" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="beer">Beer</SelectItem>
                  <SelectItem value="wine">Wine</SelectItem>
                  <SelectItem value="whiskey">Whiskey</SelectItem>
                  <SelectItem value="vodka">Vodka</SelectItem>
                  <SelectItem value="rum">Rum</SelectItem>
                  <SelectItem value="gin">Gin</SelectItem>
                  <SelectItem value="other">Other</SelectItem>
                </SelectContent>
              </Select>
              <Input
                placeholder="Quantity"
                type="number"
                value={newItem.quantity}
                onChange={(e) => setNewItem({...newItem, quantity: e.target.value})}
              />
              <Input
                placeholder="Reorder Level"
                type="number"
                value={newItem.reorder_level}
                onChange={(e) => setNewItem({...newItem, reorder_level: e.target.value})}
              />
              <Input
                placeholder="Price"
                type="number"
                step="0.01"
                value={newItem.price}
                onChange={(e) => setNewItem({...newItem, price: e.target.value})}
              />
              <Button onClick={addInventoryItem} className="w-full">Add Item</Button>
            </div>
          </DialogContent>
        </Dialog>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Brand</TableHead>
              <TableHead>Size</TableHead>
              <TableHead>Type</TableHead>
              <TableHead>Quantity</TableHead>
              <TableHead>Reorder Level</TableHead>
              <TableHead>Price</TableHead>
              <TableHead>Actions</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {inventory.map(item => (
              <TableRow key={item.id} className={item.quantity <= item.reorder_level ? "bg-red-50" : ""}>
                <TableCell className="font-medium">{item.brand}</TableCell>
                <TableCell>{item.size_ml}ml</TableCell>
                <TableCell className="capitalize">{item.type}</TableCell>
                <TableCell>
                  <Badge variant={item.quantity <= item.reorder_level ? "destructive" : "default"}>
                    {item.quantity}
                  </Badge>
                </TableCell>
                <TableCell>{item.reorder_level}</TableCell>
                <TableCell>${item.price}</TableCell>
                <TableCell>
                  <div className="flex space-x-2">
                    <Button size="sm" variant="outline">
                      <Edit className="w-3 h-3" />
                    </Button>
                    <Button size="sm" variant="outline">
                      <Trash2 className="w-3 h-3" />
                    </Button>
                  </div>
                </TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
};

// Customer Management Component
const CustomerManagement = () => {
  const [customers, setCustomers] = useState([]);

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

  return (
    <Card>
      <CardHeader>
        <CardTitle>Customer Management</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>Mobile Number</TableHead>
              <TableHead>Name</TableHead>
              <TableHead>Points Balance</TableHead>
              <TableHead>Member Since</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {customers.map(customer => (
              <TableRow key={customer.id}>
                <TableCell className="font-medium">{customer.mobile_number}</TableCell>
                <TableCell>{customer.name || 'N/A'}</TableCell>
                <TableCell>
                  <Badge variant="outline">{customer.points_balance} pts</Badge>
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

// Analytics Component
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
      <div className="flex items-center space-x-4">
        <Select value={selectedCategory} onValueChange={setSelectedCategory}>
          <SelectTrigger className="w-48">
            <SelectValue placeholder="Select category" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="beer">Beer</SelectItem>
            <SelectItem value="wine">Wine</SelectItem>
            <SelectItem value="whiskey">Whiskey</SelectItem>
            <SelectItem value="vodka">Vodka</SelectItem>
            <SelectItem value="rum">Rum</SelectItem>
            <SelectItem value="gin">Gin</SelectItem>
          </SelectContent>
        </Select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center">
              <TrendingUp className="w-5 h-5 mr-2 text-green-600" />
              Top Sellers - {selectedCategory}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {topSellers.map((item, index) => (
                <div key={item._id} className="flex justify-between items-center">
                  <div>
                    <p className="font-semibold">{item.product.brand}</p>
                    <p className="text-sm text-gray-600">{item.product.size_ml}ml</p>
                  </div>
                  <Badge variant="default">{item.total_sold} sold</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center">
              <TrendingDown className="w-5 h-5 mr-2 text-red-600" />
              Worst Sellers - {selectedCategory}
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-3">
              {worstSellers.map((item, index) => (
                <div key={item._id} className="flex justify-between items-center">
                  <div>
                    <p className="font-semibold">{item.product.brand}</p>
                    <p className="text-sm text-gray-600">{item.product.size_ml}ml</p>
                  </div>
                  <Badge variant="outline">{item.total_sold} sold</Badge>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

// Alerts Management Component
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
      toast({ title: "Alert resolved" });
      fetchAlerts();
    } catch (error) {
      toast({ title: "Failed to resolve alert", variant: "destructive" });
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Stock Alerts</CardTitle>
      </CardHeader>
      <CardContent>
        {alerts.length === 0 ? (
          <p className="text-gray-500">No active alerts</p>
        ) : (
          <div className="space-y-3">
            {alerts.map(alert => (
              <Alert key={alert.id} className={alert.alert_type === 'low_stock' ? 'border-red-200' : 'border-yellow-200'}>
                <AlertTriangle className="h-4 w-4" />
                <AlertDescription className="flex justify-between items-center">
                  <span>{alert.message}</span>
                  <Button size="sm" onClick={() => resolveAlert(alert.id)}>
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

// Invoice Processor Component
const InvoiceProcessor = () => {
  const [processing, setProcessing] = useState(false);

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    setProcessing(true);
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await axios.post(`${API}/invoices/process`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast({ 
        title: "Invoice processed successfully!", 
        description: `${response.data.updates.length} items updated` 
      });
    } catch (error) {
      toast({ 
        title: "Failed to process invoice", 
        description: error.response?.data?.detail,
        variant: "destructive" 
      });
    } finally {
      setProcessing(false);
    }
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Invoice Processor</CardTitle>
      </CardHeader>
      <CardContent>
        <div className="text-center py-8">
          <Upload className="w-12 h-12 text-gray-400 mx-auto mb-4" />
          <p className="text-gray-600 mb-4">Upload supplier invoices (PDF or Excel)</p>
          <input
            type="file"
            accept=".pdf,.xlsx,.xls"
            onChange={handleFileUpload}
            disabled={processing}
            className="hidden"
            id="invoice-upload"
          />
          <Button 
            onClick={() => document.getElementById('invoice-upload').click()}
            disabled={processing}
          >
            {processing ? 'Processing...' : 'Upload Invoice'}
          </Button>
        </div>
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
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="w-8 h-8 border-4 border-purple-600 border-t-transparent rounded-full animate-spin mx-auto mb-4"></div>
          <p>Loading...</p>
        </div>
      </div>
    );
  }

  return user ? <Dashboard /> : <Login />;
};

export default App;