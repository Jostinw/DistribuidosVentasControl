import os
import json
import time
import pika
import pymysql
from datetime import datetime

# Variables de Entorno
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "ventas_user")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "ventas_password")
DB_NAME = os.environ.get("DB_NAME", "ventas_db")
RABBITMQ_HOST = os.environ.get("RABBITMQ_HOST", "localhost")

EXCHANGE_NAME = "sales_exchange"
QUEUE_NAME = "sales_queue"
ROUTING_KEY = "order.new"

class Color:
    BLUE = '\033[94m'
    WHITE = '\033[97m'
    RESET = '\033[0m'

def log_message(service: str, status: str, message: str, order_id: str = None):
    """
    Registra mensajes en la consola con formato y colores para facilitar su lectura y seguimiento.
    """
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    order_context = f" [ORDER:{order_id}]" if order_id else ""
    print(f"{Color.BLUE}[{timestamp}]{Color.RESET} {Color.WHITE}[{service}] [{status}]{order_context} {message}{Color.RESET}", flush=True)

def get_db_connection():
    """
    Establece y devuelve una conexión con la base de datos MySQL.
    """
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor
    )

def wait_for_services():
    """
    Espera a que los servicios dependientes (Base de datos y RabbitMQ) estén disponibles
    antes de iniciar el consumidor. Realiza reintentos en caso de falla.
    """
    log_message("ConsumerService", "STARTUP", "Waiting for database and message broker...")
    
    # Esperar a la base de datos
    db_retries = 5
    while db_retries > 0:
        try:
            conn = get_db_connection()
            conn.close()
            log_message("ConsumerService", "READY", "Connected to Database")
            break
        except Exception as e:
            db_retries -= 1
            if db_retries == 0:
                log_message("ConsumerService", "CRITICAL", f"Failed to connect to Database after retries: {e}")
                import sys; sys.exit(1)
            else:
                log_message("ConsumerService", "WAITING", f"Database not ready. Retrying in 3s... ({db_retries} left)")
                time.sleep(3)
            
    # Esperar a RabbitMQ
    mq_retries = 5
    while mq_retries > 0:
        try:
            conn = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
            conn.close()
            log_message("ConsumerService", "READY", "Connected to RabbitMQ")
            break
        except Exception as e:
            mq_retries -= 1
            if mq_retries == 0:
                log_message("ConsumerService", "CRITICAL", f"Failed to connect to RabbitMQ after retries: {e}")
                import sys; sys.exit(1)
            else:
                log_message("ConsumerService", "WAITING", f"RabbitMQ not ready. Retrying in 3s... ({mq_retries} left)")
                time.sleep(3)

def process_order(ch, method, properties, body):
    """
    Procesa un mensaje de pedido recibido desde la cola de RabbitMQ.
    Verifica idempotencia, disponibilidad de stock, actualiza el inventario
    y registra el estado final del pedido en la base de datos.
    """
    try:
        payload = json.loads(body)
        order_id = payload.get("order_id")
        cliente_email = payload.get("cliente_email")
        producto_id = payload.get("producto_id")
        cantidad = payload.get("cantidad")
        
        log_message("ConsumerService", "PROCESSING", f"Processing for {cantidad} units of product {producto_id}", order_id)
        
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                # Verificación de idempotencia: comprobar si el pedido ya existe
                cursor.execute("SELECT id FROM pedidos WHERE order_id = %s", (order_id,))
                if cursor.fetchone():
                    log_message("ConsumerService", "IDEMPOTENCY", "Order already processed. Skipping.", order_id)
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    return
                
                # Verificar stock
                cursor.execute("SELECT stock FROM productos WHERE id = %s", (producto_id,))
                result = cursor.fetchone()
                
                if not result:
                    log_message("ConsumerService", "ERROR", f"Product {producto_id} not found", order_id)
                    # Insertar pedido fallido
                    cursor.execute(
                        "INSERT INTO pedidos (order_id, cliente_email, producto_id, cantidad, estado) VALUES (%s, %s, %s, %s, %s)",
                        (order_id, cliente_email, producto_id, cantidad, 'FAILED')
                    )
                    conn.commit()
                    ch.basic_ack(delivery_tag=method.delivery_tag)
                    return

                stock = result['stock']
                
                if stock >= cantidad:
                    # Reducir stock y marcar como COMPLETADO
                    cursor.execute(
                        "UPDATE productos SET stock = stock - %s WHERE id = %s",
                        (cantidad, producto_id)
                    )
                    
                    cursor.execute(
                        "INSERT INTO pedidos (order_id, cliente_email, producto_id, cantidad, estado) VALUES (%s, %s, %s, %s, %s)",
                        (order_id, cliente_email, producto_id, cantidad, 'COMPLETED')
                    )
                    
                    conn.commit()
                    log_message("ConsumerService", "COMPLETED", "Order processed successfully. Stock updated.", order_id)
                else:
                    # Sin stock suficiente, marcar como AGOTADO
                    cursor.execute(
                        "INSERT INTO pedidos (order_id, cliente_email, producto_id, cantidad, estado) VALUES (%s, %s, %s, %s, %s)",
                        (order_id, cliente_email, producto_id, cantidad, 'OUT_OF_STOCK')
                    )
                    conn.commit()
                    log_message("ConsumerService", "OUT_OF_STOCK", "Order failed: Not enough stock.", order_id)
                
            # ACK manual solo después de confirmar la transacción en BD
            ch.basic_ack(delivery_tag=method.delivery_tag)
            
        except Exception as e:
            conn.rollback()
            log_message("ConsumerService", "ERROR", f"Database transaction failed: {e}", order_id)
            # Rechazar y volver a encolar el mensaje
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=True)
        finally:
            conn.close()
            
    except Exception as e:
        log_message("ConsumerService", "ERROR", f"Failed to process message: {e}")
        # Si el mensaje está malformado, rechazar sin volver a encolar
        ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

def start_consumer():
    """
    Inicia el consumidor conectándose a RabbitMQ, declarando las colas y exchanges necesarios,
    y comenzando a escuchar los mensajes entrantes para su procesamiento.
    """
    wait_for_services()
    
    try:
        connection = pika.BlockingConnection(pika.ConnectionParameters(host=RABBITMQ_HOST))
        channel = connection.channel()
        
        channel.exchange_declare(exchange=EXCHANGE_NAME, exchange_type='direct', durable=True)
        
        # Declarar cola
        channel.queue_declare(queue=QUEUE_NAME, durable=True)
        
        # Vincular cola al exchange
        channel.queue_bind(exchange=EXCHANGE_NAME, queue=QUEUE_NAME, routing_key=ROUTING_KEY)
        
        # Configurar prefetch a 1 para distribución justa
        channel.basic_qos(prefetch_count=1)
        
        channel.basic_consume(queue=QUEUE_NAME, on_message_callback=process_order)
        
        log_message("ConsumerService", "LISTENING", "Waiting for messages...")
        channel.start_consuming()
    except Exception as e:
        log_message("ConsumerService", "CRITICAL", f"Consumer failed: {e}")

if __name__ == "__main__":
    start_consumer()
