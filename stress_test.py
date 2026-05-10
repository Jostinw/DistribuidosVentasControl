import requests
import threading
import time
import random
import uuid
import concurrent.futures

# Configuración de la prueba
URL = "http://localhost:5000/orders"
TOTAL_PETICIONES = 50
CONCURRENCIA = 50  # Número de hilos simultáneos

# Variables para métricas
resultados = {
    "202_Accepted": 0,
    "Fallos": 0,
    "Tiempos_Respuesta": []
}

# Candado para actualizar métricas de forma segura entre hilos
lock = threading.Lock()

def enviar_pedido():
    """
    Envía una única petición POST al endpoint de pedidos.
    """
    # Generar un email aleatorio para la prueba
    email_aleatorio = f"test_{uuid.uuid4().hex[:6]}@ejemplo.com"
    
    payload = {
        "cliente_email": email_aleatorio,
        "producto_id": 1,
        "cantidad": 1
    }
    
    start_time = time.time()
    try:
        response = requests.post(URL, json=payload, timeout=5)
        tiempo_respuesta = time.time() - start_time
        
        with lock:
            resultados["Tiempos_Respuesta"].append(tiempo_respuesta)
            if response.status_code == 202:
                resultados["202_Accepted"] += 1
            else:
                resultados["Fallos"] += 1
                
    except requests.exceptions.RequestException as e:
        tiempo_respuesta = time.time() - start_time
        with lock:
            resultados["Tiempos_Respuesta"].append(tiempo_respuesta)
            resultados["Fallos"] += 1

def ejecutar_prueba():
    print(f"🚀 Iniciando Stress Test: {TOTAL_PETICIONES} peticiones concurrentes...")
    start_test_time = time.time()
    
    # Usar ThreadPoolExecutor para enviar peticiones en ráfagas (simultáneas)
    with concurrent.futures.ThreadPoolExecutor(max_workers=CONCURRENCIA) as executor:
        # Enviar todas las tareas al executor
        futures = [executor.submit(enviar_pedido) for _ in range(TOTAL_PETICIONES)]
        
        # Esperar a que todas terminen
        concurrent.futures.wait(futures)
        
    end_test_time = time.time()
    tiempo_total = end_test_time - start_test_time
    
    # Calcular métricas
    tiempos = resultados["Tiempos_Respuesta"]
    if tiempos:
        tiempo_promedio = sum(tiempos) / len(tiempos)
    else:
        tiempo_promedio = 0
        
    print("\n📊 --- RESULTADOS DEL STRESS TEST ---")
    print(f"Duración total de la prueba : {tiempo_total:.4f} segundos")
    print(f"Total de peticiones enviadas: {TOTAL_PETICIONES}")
    print(f"✅ Respuestas 202 Accepted  : {resultados['202_Accepted']}")
    print(f"❌ Peticiones Fallidas      : {resultados['Fallos']}")
    print(f"⏱️  Tiempo prom. por petición: {tiempo_promedio:.4f} segundos")
    print("--------------------------------------\n")

if __name__ == "__main__":
    ejecutar_prueba()
