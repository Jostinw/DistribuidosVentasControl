# Sistema Distribuido de Ventas y Stock

Este proyecto es el prototipo final para la materia de Sistemas Distribuidos (Sexto Ciclo). Implementa una arquitectura basada en microservicios desacoplados asíncronamente (Event-Driven) para resolver problemas de cuello de botella en sistemas monolíticos de ventas.

## Arquitectura

- **Base de Datos**: MySQL 8.0 (Persistente)
- **Message Broker**: RabbitMQ
- **Order Service (Productor)**: API REST en FastAPI que recibe pedidos, los encola en RabbitMQ y retorna respuesta inmediata (202 Accepted).
- **Consumer Service (Consumidor)**: Worker en Python que procesa la cola, verifica stock de forma atómica y confirma la transacción (Manual ACK) garantizando resiliencia e idempotencia.

## Ejecución

El proyecto está dockerizado para asegurar la consistencia en cualquier entorno.

1. Asegúrate de tener `docker` y `docker-compose` instalados.
2. Ejecuta el siguiente comando en la raíz del proyecto:

```bash
docker-compose up --build -d
```

Este comando descargará las imágenes, construirá los microservicios, inicializará la base de datos con los productos de prueba y levantará el entorno.

## Pruebas de Concurrencia

Puedes utilizar herramientas como `curl`, `Postman` o `Apache JMeter` para enviar peticiones concurrentes a la API.

### Ejemplo de petición (curl):

```bash
curl -X POST "http://localhost:5000/orders" \
     -H "Content-Type: application/json" \
     -d '{"cliente_email": "cliente@example.com", "producto_id": 1, "cantidad": 2}'
```

### Productos Iniciales Disponibles:
- ID 1: Laptop Pro 15 (Stock: 10)
- ID 2: Smartphone X (Stock: 20)
- ID 3: Auriculares Inalámbricos (Stock: 50)
- ID 4: Monitor 27" (Stock: 15)
- ID 5: Teclado Mecánico (Stock: 30)

## Observación de Logs

Para ver los logs con el formato solicitado (Azul y Blanco) y comprobar la tolerancia a fallos, ejecuta:

```bash
# Ver todos los logs
docker-compose logs -f

# Ver logs específicos del Productor
docker-compose logs -f order_service

# Ver logs específicos del Consumidor
docker-compose logs -f consumer_service
```
