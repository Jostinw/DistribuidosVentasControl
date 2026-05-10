import os
import json
import uuid
import pika
import pymysql
import time
from datetime import datetime
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

app = FastAPI(title="Order Service & API Gateway")

# Middleware CORS para el Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuración de Variables de Entorno
RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "localhost")
EXCHANGE_NAME = "sales_exchange"
ROUTING_KEY = "order.new"

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "ventas_user")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "ventas_password")
DB_NAME = os.environ.get("DB_NAME", "ventas_db")

class Color:
    BLUE = '\033[94m'
    WHITE = '\033[97m'
    RESET = '\033[0m'

def log_message(service: str, status: str, message: str, order_id: str = None):
    """
    Registra mensajes en la consola con formato y colores para facilitar su lectura.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    order_context = f" [ORDER:{order_id}]" if order_id else ""
    print(f"{Color.BLUE}[{timestamp}]{Color.RESET} {Color.WHITE}[{service}] [{status}]{order_context} {message}{Color.RESET}", flush=True)

def get_rabbitmq_connection() -> pika.BlockingConnection:
    """
    Establece y devuelve una conexión bloqueante con el servidor RabbitMQ.
    """
    try:
        connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
        return connection
    except pika.exceptions.AMQPConnectionError as e:
        log_message("OrderService", "ERROR", f"Failed to connect to RabbitMQ: {e}")
        raise HTTPException(status_code=503, detail="Service Unavailable: Message Broker is down")

def get_db_connection():
    """
    Establece y devuelve una conexión con la base de datos MySQL.
    """
    try:
        return pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASSWORD,
            database=DB_NAME,
            cursorclass=pymysql.cursors.DictCursor
        )
    except pymysql.MySQLError as e:
        log_message("OrderService", "ERROR", f"Failed to connect to Database: {e}")
        raise HTTPException(status_code=503, detail="Service Unavailable: Database is down")

class OrderRequest(BaseModel):
    cliente_email: EmailStr
    producto_id: int
    cantidad: int

@app.on_event("startup")
def startup_event():
    """
    Evento de inicio de la aplicación FastAPI.
    Verifica y establece la conexión con RabbitMQ, declarando el exchange necesario.
    """
    log_message("OrderService", "STARTUP", "Starting Order Service, checking RabbitMQ connection...")
    retries = 5
    while retries > 0:
        try:
            conn = get_rabbitmq_connection()
            channel = conn.channel()
            channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='direct', durable=True)
            conn.close()
            log_message("OrderService", "READY", "Connected to RabbitMQ and exchange declared")
            break
        except Exception as e:
            retries -= 1
            if retries == 0:
                log_message("OrderService", "CRITICAL", f"Could not connect to RabbitMQ on startup: {e}")
            else:
                log_message("OrderService", "WARNING", f"RabbitMQ not ready. Retrying in 3s... ({retries} left)")
                time.sleep(3)

@app.get("/products")
def get_products():
    """
    Ruta para obtener la lista de todos los productos disponibles desde la base de datos.
    """
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM productos")
            productos = cursor.fetchall()
            return productos
    except Exception as e:
        log_message("OrderService", "ERROR", f"Failed to fetch products: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener productos")
    finally:
        conn.close()

@app.get("/orders")
def get_orders():
    """
    Ruta para obtener los últimos 50 pedidos registrados en la base de datos, ordenados por fecha de creación descendente.
    """
    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM pedidos ORDER BY created_at DESC LIMIT 50")
            pedidos = cursor.fetchall()
            return pedidos
    except Exception as e:
        log_message("OrderService", "ERROR", f"Failed to fetch orders: {e}")
        raise HTTPException(status_code=500, detail="Error al obtener pedidos")
    finally:
        conn.close()

@app.post("/orders", status_code=status.HTTP_202_ACCEPTED)
async def create_order(order: OrderRequest):
    """
    Ruta para crear un nuevo pedido.
    Publica el pedido en la cola de RabbitMQ para su procesamiento asíncrono.
    """
    if order.cantidad <= 0:
        raise HTTPException(status_code=400, detail="Cantidad debe ser mayor a 0")
        
    order_id = str(uuid.uuid4())
    
    payload = {
        "order_id": order_id,
        "cliente_email": order.cliente_email,
        "producto_id": order.producto_id,
        "cantidad": order.cantidad
    }
    
    try:
        conn = get_rabbitmq_connection()
        channel = conn.channel()
        
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='direct', durable=True)
        
        channel.basic_publish(
            exchange=EXCHANGE_NAME,
            routing_key=ROUTING_KEY,
            body=json.dumps(payload),
            properties=pika.BasicProperties(
                delivery_mode=2,  # Persistent
            )
        )
        
        conn.close()
        
        log_message("OrderService", "PUBLISHED", "Order sent to queue", order_id)
        
        return {"message": "Pedido recibido, procesando", "order_id": order_id}
        
    except Exception as e:
        log_message("OrderService", "ERROR", f"Failed to publish order: {e}", order_id)
        raise HTTPException(status_code=500, detail="Error interno al procesar el pedido")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=5000)
