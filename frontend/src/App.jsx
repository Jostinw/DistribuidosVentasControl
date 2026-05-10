import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { ShoppingCart, Server, Activity, Package, CheckCircle, XCircle, Clock } from 'lucide-react';

const API_BASE_URL = 'http://localhost:5000';

/**
 * Componente principal de la aplicación.
 * Gestiona el estado de los productos, los pedidos y la interfaz de usuario.
 */
function App() {
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState('');

  /**
   * Obtiene la lista de productos disponibles desde el backend.
   */
  const fetchProducts = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/products`);
      setProducts(response.data);
    } catch (error) {
      console.error("Error fetching products", error);
    }
  };

  /**
   * Obtiene los últimos pedidos registrados desde el backend.
   */
  const fetchOrders = async () => {
    try {
      const response = await axios.get(`${API_BASE_URL}/orders`);
      setOrders(response.data);
    } catch (error) {
      console.error("Error fetching orders", error);
    }
  };

  useEffect(() => {
    fetchProducts();
    fetchOrders();
    // Consultar cada 2 segundos para seguimiento en vivo
    const interval = setInterval(() => {
      fetchProducts();
      fetchOrders();
    }, 2000);
    return () => clearInterval(interval);
  }, []);

  /**
   * Maneja el proceso de compra de un producto.
   * Envía la solicitud al backend y actualiza la lista de pedidos.
   * 
   * @param {number} productId - ID del producto a comprar.
   */
  const handleBuy = async (productId) => {
    setLoading(true);
    setMessage('Procesando pedido...');
    try {
      await axios.post(`${API_BASE_URL}/orders`, {
        cliente_email: 'webuser@example.com',
        producto_id: productId,
        cantidad: 1
      });
      setTimeout(() => setMessage(''), 3000);
      fetchOrders(); // Consultar inmediatamente para ver el estado PENDIENTE
    } catch (error) {
      setMessage('Error al procesar el pedido');
      setTimeout(() => setMessage(''), 3000);
    } finally {
      setLoading(false);
    }
  };

  /**
   * Devuelve el icono correspondiente según el estado del pedido.
   * 
   * @param {string} status - Estado actual del pedido (COMPLETED, OUT_OF_STOCK, PENDING, etc.).
   * @returns {JSX.Element} Icono representativo del estado.
   */
  const getStatusIcon = (status) => {
    switch(status) {
      case 'COMPLETED': return <CheckCircle className="w-5 h-5 text-blue-600" />;
      case 'OUT_OF_STOCK': return <XCircle className="w-5 h-5 text-red-500" />;
      case 'PENDING': return <Clock className="w-5 h-5 text-blue-400" />;
      default: return <Activity className="w-5 h-5 text-slate-400" />;
    }
  };

  return (
    <div className="min-h-screen bg-slate-50 font-sans text-slate-800">
      {/* Encabezado */}
      <header className="bg-primary-900 text-white shadow-md">
        <div className="container mx-auto px-6 py-4 flex justify-between items-center">
          <div className="flex items-center space-x-3">
            <Server className="w-8 h-8 text-primary-100" />
            <h1 className="text-2xl font-bold tracking-tight">Sistema Distribuido</h1>
          </div>
          <div className="flex items-center space-x-4">
            <a href="http://localhost:15672" target="_blank" rel="noreferrer" className="flex items-center space-x-1 bg-primary-800 hover:bg-primary-700 px-3 py-2 rounded-md transition text-sm">
              <Activity className="w-4 h-4" />
              <span className="font-medium">RabbitMQ Admin</span>
            </a>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-6 py-8">
        
        {message && (
          <div className="mb-6 p-4 bg-primary-50 border border-primary-200 text-primary-800 rounded-lg flex items-center shadow-sm">
             <ShoppingCart className="w-5 h-5 mr-3 animate-pulse" />
             <span className="font-medium">{message}</span>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          
          {/* Catálogo de Productos */}
          <div className="lg:col-span-2">
            <div className="flex items-center space-x-2 mb-6">
              <Package className="w-6 h-6 text-primary-700" />
              <h2 className="text-xl font-bold text-slate-800">Catálogo de Productos</h2>
            </div>
            
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              {products.map(p => (
                <div key={p.id} className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden hover:shadow-md transition">
                  <div className="p-6">
                    <h3 className="text-lg font-bold text-primary-900 mb-1">{p.nombre}</h3>
                    <p className="text-slate-500 text-sm mb-4 h-10">{p.descripcion}</p>
                    
                    <div className="flex justify-between items-center mb-6">
                      <span className="text-2xl font-black text-slate-800">${p.precio}</span>
                      <span className={`px-3 py-1 rounded-full text-xs font-bold ${p.stock > 0 ? 'bg-blue-100 text-blue-800' : 'bg-red-100 text-red-800'}`}>
                        Stock: {p.stock}
                      </span>
                    </div>

                    <button 
                      onClick={() => handleBuy(p.id)}
                      disabled={loading || p.stock <= 0}
                      className="w-full bg-primary-600 hover:bg-primary-700 text-white font-semibold py-2 px-4 rounded-lg transition disabled:opacity-50 disabled:cursor-not-allowed flex justify-center items-center shadow-sm"
                    >
                      <ShoppingCart className="w-4 h-4 mr-2" />
                      {p.stock > 0 ? 'Comprar Ahora' : 'Agotado'}
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Rastreador en Vivo */}
          <div className="lg:col-span-1">
            <div className="bg-white rounded-xl shadow-sm border border-slate-200 overflow-hidden sticky top-6">
              <div className="bg-primary-50 p-4 border-b border-primary-100 flex justify-between items-center">
                <h2 className="text-lg font-bold text-primary-900 flex items-center">
                  <Activity className="w-5 h-5 mr-2 text-primary-600" />
                  Live Tracker
                </h2>
                <div className="flex items-center text-xs text-primary-600 font-bold tracking-wider uppercase bg-primary-100 px-2 py-1 rounded-full">
                  <span className="relative flex h-2 w-2 mr-1.5">
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-primary-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-primary-500"></span>
                  </span>
                  Live
                </div>
              </div>
              
              <div className="p-4 max-h-[600px] overflow-y-auto">
                {orders.length === 0 ? (
                  <p className="text-slate-500 text-center py-8 text-sm">No hay pedidos recientes</p>
                ) : (
                  <div className="space-y-3">
                    {orders.map(order => (
                      <div key={order.id} className="flex flex-col p-3 border border-slate-100 bg-slate-50 hover:bg-slate-100 transition rounded-lg">
                        <div className="flex justify-between items-start mb-2">
                          <span className="text-xs font-mono text-slate-500 bg-white border border-slate-200 px-1.5 py-0.5 rounded shadow-sm">
                            {order.order_id.substring(0, 8)}
                          </span>
                          <span className="flex items-center space-x-1 text-xs font-bold bg-white px-2 py-0.5 rounded-full border border-slate-100 shadow-sm">
                            {getStatusIcon(order.estado)}
                            <span className={
                              order.estado === 'COMPLETED' ? 'text-blue-700' :
                              order.estado === 'PENDING' ? 'text-blue-500' :
                              'text-red-600'
                            }>{order.estado}</span>
                          </span>
                        </div>
                        <div className="text-sm text-slate-700 flex justify-between">
                          <span><span className="font-semibold text-slate-500 text-xs uppercase">Prod:</span> {order.producto_id}</span>
                          <span><span className="font-semibold text-slate-500 text-xs uppercase">Cant:</span> {order.cantidad}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>

        </div>
      </main>
    </div>
  )
}

export default App;
