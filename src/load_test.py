import requests
import time
import os
import random
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

URL_OBJETIVO = os.getenv("TARGET_URL", "https://reclutamiento.isfodosu.edu.do")
TOTAL_PETICIONES = int(os.getenv("TOTAL_REQUESTS", "50000"))
HILOS = int(os.getenv("THREADS", "50"))
INTERVALO_MIN = float(os.getenv("INTERVAL_MIN", "0"))
INTERVALO_MAX = float(os.getenv("INTERVAL_MAX", "0.05"))
INSTANCE_ID = os.getenv("INSTANCE_ID", "0")

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:127.0) Gecko/20100101 Firefox/127.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1",
    "Mozilla/5.0 (iPad; CPU OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.5 Mobile/15E148 Safari/604.1",
]

RUTAS = ["/", "/login", "/about", "/contacto", "/api", "/assets/css/style.css", "/js/app.js", "/favicon.ico"]

contador_lock = threading.Lock()
exitos = 0
bloqueados = 0
errores = 0
tiempos_respuesta = []


def crear_sesion():
    sesion = requests.Session()
    sesion.headers.update({
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": random.choice(["es-DO,es;q=0.9,en;q=0.8", "es-ES,es;q=0.9", "en-US,en;q=0.5"]),
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
    })
    return sesion


def enviar_peticion(sesion, peticion_id):
    global exitos, bloqueados, errores, tiempos_respuesta

    ruta = random.choice(RUTAS)
    url = URL_OBJETIVO.rstrip("/") + ruta

    try:
        inicio = time.time()
        respuesta = sesion.get(url, timeout=10)
        duracion = time.time() - inicio
        status = respuesta.status_code

        with contador_lock:
            tiempos_respuesta.append(duracion)
            if status == 200:
                exitos += 1
            elif status == 429 or status == 503:
                bloqueados += 1
            else:
                errores += 1

        if peticion_id % 500 == 0 or peticion_id <= 10:
            print(f"[Instancia {INSTANCE_ID}] [{threading.current_thread().name}] "
                  f"[{datetime.now().strftime('%H:%M:%S')}] "
                  f"Req #{peticion_id} | {ruta} | Status: {status} | {duracion:.3f}s")

    except requests.exceptions.RequestException as e:
        with contador_lock:
            errores += 1
            tiempos_respuesta.append(0)
        if peticion_id % 500 == 0 or peticion_id <= 10:
            print(f"[Instancia {INSTANCE_ID}] [{threading.current_thread().name}] "
                  f"[{datetime.now().strftime('%H:%M:%S')}] "
                  f"Req #{peticion_id} | Error: {e}")

    intervalo = random.uniform(INTERVALO_MIN, INTERVALO_MAX)
    if intervalo > 0:
        time.sleep(intervalo)


def probar_rate_limit():
    print(f"\n{'='*50}")
    print(f"  INICIANDO PRUEBA DE CARGA - Instancia {INSTANCE_ID}")
    print(f"  Objetivo: {URL_OBJETIVO}")
    print(f"  Peticiones: {TOTAL_PETICIONES:,}")
    print(f"  Hilos: {HILOS}")
    print(f"  Intervalo: {INTERVALO_MIN}-{INTERVALO_MAX}s")
    print(f"  Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}\n")

    sesiones = [crear_sesion() for _ in range(HILOS)]
    inicio_total = time.time()

    with ThreadPoolExecutor(max_workers=HILOS) as executor:
        futuros = []
        for i in range(1, TOTAL_PETICIONES + 1):
            sesion = sesiones[i % len(sesiones)]
            futuros.append(executor.submit(enviar_peticion, sesion, i))

        for futuro in as_completed(futuros):
            pass

    duracion_total = time.time() - inicio_total
    tiempo_promedio = sum(tiempos_respuesta) / len(tiempos_respuesta) if tiempos_respuesta else 0
    rps = TOTAL_PETICIONES / duracion_total if duracion_total > 0 else 0

    print(f"\n{'='*50}")
    print(f"  RESUMEN FINAL - Instancia {INSTANCE_ID}")
    print(f"{'='*50}")
    print(f"  Duracion total:      {duracion_total:.2f}s")
    print(f"  Exitosas (200):      {exitos:,} ({(exitos/TOTAL_PETICIONES)*100:.1f}%)")
    print(f"  Bloqueadas (429/503): {bloqueados:,} ({(bloqueados/TOTAL_PETICIONES)*100:.1f}%)")
    print(f"  Errores:             {errores:,} ({(errores/TOTAL_PETICIONES)*100:.1f}%)")
    print(f"  Tiempo promedio:     {tiempo_promedio:.3f}s")
    print(f"  Peticiones/segundo:  {rps:.0f}")
    print(f"  Fin: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*50}\n")


if __name__ == "__main__":
    probar_rate_limit()
