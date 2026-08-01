import os
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

import requests

URL_OBJETIVO = os.getenv("URL_OBJETIVO", os.getenv("TARGET_URL", "https://example.com")).rstrip("/")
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
log_lines = []


def registrar_log(mensaje, imprimir=True):
    log_lines.append(mensaje)
    if imprimir:
        print(mensaje)


def escribir_reporte(logs, resultados, output_dir=None):
    base_dir = Path(output_dir) if output_dir else Path(__file__).resolve().parent.parent / "results"
    base_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    ruta = base_dir / f"load_test_report_{timestamp}.txt"

    contenido = []
    contenido.append("LOAD TEST REPORT")
    contenido.append("=" * 60)
    contenido.append(f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    contenido.append("")
    contenido.append("LOGS")
    contenido.append("-" * 60)
    contenido.extend(logs if logs else ["(sin logs)"])
    contenido.append("")
    contenido.append("RESULTADOS")
    contenido.append("-" * 60)
    for clave, valor in resultados.items():
        titulo = {
            "duracion_total": "Duración total",
            "exitosas": "Exitosas",
            "bloqueadas": "Bloqueadas",
            "errores": "Errores",
            "tiempo_promedio": "Tiempo promedio",
            "rps": "Peticiones por segundo",
        }.get(clave, clave)
        contenido.append(f"{titulo}: {valor}")

    ruta.write_text("\n".join(contenido) + "\n", encoding="utf-8")
    return str(ruta)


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
            registrar_log(
                f"[Instancia {INSTANCE_ID}] [{threading.current_thread().name}] "
                f"[{datetime.now().strftime('%H:%M:%S')}] "
                f"Req #{peticion_id} | {ruta} | Status: {status} | {duracion:.3f}s"
            )

    except requests.exceptions.RequestException as e:
        with contador_lock:
            errores += 1
            tiempos_respuesta.append(0)
        if peticion_id % 500 == 0 or peticion_id <= 10:
            registrar_log(
                f"[Instancia {INSTANCE_ID}] [{threading.current_thread().name}] "
                f"[{datetime.now().strftime('%H:%M:%S')}] "
                f"Req #{peticion_id} | Error: {e}"
            )

    intervalo = random.uniform(INTERVALO_MIN, INTERVALO_MAX)
    if intervalo > 0:
        time.sleep(intervalo)


def probar_rate_limit():
    global exitos, bloqueados, errores, tiempos_respuesta

    exitos = 0
    bloqueados = 0
    errores = 0
    tiempos_respuesta = []
    log_lines.clear()

    registrar_log(f"\n{'='*50}")
    registrar_log(f"  INICIANDO PRUEBA DE CARGA - Instancia {INSTANCE_ID}")
    registrar_log(f"  Objetivo: {URL_OBJETIVO}")
    registrar_log(f"  Peticiones: {TOTAL_PETICIONES:,}")
    registrar_log(f"  Hilos: {HILOS}")
    registrar_log(f"  Intervalo: {INTERVALO_MIN}-{INTERVALO_MAX}s")
    registrar_log(f"  Inicio: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    registrar_log(f"{'='*50}\n")

    sesiones = [crear_sesion() for _ in range(HILOS)]
    inicio_total = time.time()
    ruta_reporte = None

    try:
        with ThreadPoolExecutor(max_workers=HILOS) as executor:
            futuros = []
            for i in range(1, TOTAL_PETICIONES + 1):
                sesion = sesiones[i % len(sesiones)]
                futuros.append(executor.submit(enviar_peticion, sesion, i))

            for _ in as_completed(futuros):
                pass
    finally:
        duracion_total = time.time() - inicio_total
        tiempo_promedio = sum(tiempos_respuesta) / len(tiempos_respuesta) if tiempos_respuesta else 0
        rps = TOTAL_PETICIONES / duracion_total if duracion_total > 0 else 0

        resultados = {
            "duracion_total": round(duracion_total, 2),
            "exitosas": exitos,
            "bloqueadas": bloqueados,
            "errores": errores,
            "tiempo_promedio": round(tiempo_promedio, 3),
            "rps": round(rps, 2),
        }

        registrar_log(f"\n{'='*50}")
        registrar_log(f"  RESUMEN FINAL - Instancia {INSTANCE_ID}")
        registrar_log(f"{'='*50}")
        registrar_log(f"  Duracion total:      {duracion_total:.2f}s")
        registrar_log(f"  Exitosas (200):      {exitos:,} ({(exitos/TOTAL_PETICIONES)*100:.1f}%)")
        registrar_log(f"  Bloqueadas (429/503): {bloqueados:,} ({(bloqueados/TOTAL_PETICIONES)*100:.1f}%)")
        registrar_log(f"  Errores:             {errores:,} ({(errores/TOTAL_PETICIONES)*100:.1f}%)")
        registrar_log(f"  Tiempo promedio:     {tiempo_promedio:.3f}s")
        registrar_log(f"  Peticiones/segundo:  {rps:.0f}")
        registrar_log(f"  Fin: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        registrar_log(f"{'='*50}\n")

        ruta_reporte = escribir_reporte(log_lines, resultados)
        registrar_log(f"Reporte guardado en: {ruta_reporte}")

    return ruta_reporte


if __name__ == "__main__":
    probar_rate_limit()
