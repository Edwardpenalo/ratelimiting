# Arquitectura Técnica

## Visión General

Sistema de pruebas de carga distribuida basado en Docker. Cada contenedor ejecuta una instancia independiente del script Python que genera tráfico HTTP concurrente hacia un objetivo.

## Componentes

### 1. Script Python (`src/load_test.py`)

- **Lenguaje:** Python 3.11
- **Librerías:** `requests`, `concurrent.futures`
- **Estrategia:** Pool de hilos (`ThreadPoolExecutor`) con sesiones HTTP reutilizables
- **Randomización:** User-Agent, rutas, intervalos entre peticiones

### 2. Dockerfile

- **Base:** `python:3.11-slim` (imagen minimalista ~120MB)
- **Directivas:**
  - `PYTHONUNBUFFERED=1` → logs en tiempo real
  - `WORKDIR /app` → directorio de trabajo
  - `pip install` con `--no-cache-dir` para reducir tamaño

### 3. Docker Compose

- **Red:** Bridge por defecto (incluye resolución DNS entre servicios)
- **Perfiles:** `light`, `medium`, `aggressive` para diferentes escenarios
- **Restart policy:** `unless-stopped` para resiliencia

## Flujo de Ejecución

```
[CLI] docker compose up -d
  │
  ├─ Docker Engine build images
  ├─ Crea 10 containers con variables de entorno
  │
  ├─ [ddos-01] python load_test.py
  │   ├─ Lee TARGET_URL, THREADS, TOTAL_REQUESTS
  │   ├─ Crea pool de N hilos
  │   ├─ Distribuye peticiones entre hilos
  │   └─ Reporta resultados en stdout
  │
  ├─ [ddos-02] ... (idéntico, config independiente)
  │
  └─ [ddos-10] ...
```

## Estrategia de Peticiones

1. **Sesiones persistentes** → se crean N sesiones (una por hilo)
2. **Rotación de User-Agent** → 8 perfiles diferentes (Chrome, Firefox, Safari, mobile)
3. **Rutas variadas** → 8 rutas simulando navegación real
4. **Intervalos aleatorios** → evita patrones predecibles
5. **Timeout de 10s** → evita hilos colgados

## Manejo de Rate Limiting

El script clasifica respuestas:
- **200** → Exitosa
- **429** → Rate limited (demasiadas peticiones)
- **503** → Servidor sobrecargado
- **Excepción** → Error de conexión/timeout

## Métricas Capturadas

- Tiempo de respuesta por petición
- Throughput (peticiones/segundo)
- Tasa de éxito/bloqueo/error
- Duración total de la prueba
