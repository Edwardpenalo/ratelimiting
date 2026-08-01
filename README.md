# Load Tester — Pruebas de Carga y Rate Limiting

Herramienta Dockerizada para realizar pruebas de carga distribuidas y evaluar mecanismos de rate limiting en servidores web.

> **Autorizado exclusivamente para pruebas de seguridad autorizadas por escrito.**

## Arquitectura

```
┌─────────────────────────────────────────────────────────┐
│                    Docker Host                            │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐   │
│  │ ddos-01  │ │ ddos-02  │ │ ddos-03  │ │ ddos-10  │   │
│  │ 15 hilos │ │ 12 hilos │ │ 20 hilos │ │ 16 hilos │   │
│  │ 50k req  │ │ 50k req  │ │ 50k req  │ │ 50k req  │   │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘   │
│         │           │           │           │            │
│         └───────────┴───────────┴───────────┘            │
│                        │  (HTTP)                         │
│                        ▼                                 │
│              ┌──────────────────┐                        │
│              │   TARGET_URL     │                        │
│              │  (Servidor Web)  │                        │
│              └──────────────────┘                        │
└─────────────────────────────────────────────────────────┘
```

- **10 contenedores** ejecutándose en paralelo
- **50,000 peticiones** por contenedor (500,000 totales)
- **10–30 hilos** concurrentes por contenedor
- **Intervalos aleatorios** entre peticiones (0–80ms)

## Requisitos

- Docker Engine 24+
- Docker Compose v2
- Conexión a internet

## Instalación

```bash
git clone https://github.com/Edwardpenalo/ratelimiting.git
cd load-tester
```

## Uso

### Personalizar objetivo

Define un objetivo desde la variable de entorno `TARGET_URL` o `URL_OBJETIVO`:

```bash
export TARGET_URL=https://tu-objetivo.com
```

O en Docker Compose:

```yaml
environment:
  - TARGET_URL=${TARGET_URL:-https://example.com}
```

### Ejecutar pruebas

```bash
docker compose up -d --build
```

### Monitorear en tiempo real

```bash
docker compose logs -f
```

### Detener todo

```bash
docker compose down
```

### Ejecutar un solo contenedor (modo desarrollo)

```bash
docker compose up ddos-01 --build
```

## Variables de Entorno

| Variable         | Descripción                     | Default                                           |
|------------------|---------------------------------|---------------------------------------------------|
| `TARGET_URL`     | URL objetivo                    | `https://example.com`                              |
| `TOTAL_REQUESTS` | Peticiones por instancia        | `50000`                                           |
| `THREADS`        | Hilos concurrentes              | `15`                                              |
| `INTERVAL_MIN`   | Intervalo mínimo entre requests | `0` (segundos)                                    |
| `INTERVAL_MAX`   | Intervalo máximo entre requests | `0.01` (segundos)                                 |

## Estructura del Proyecto

```
load-tester/
├── src/
│   ├── load_test.py        # Script principal de pruebas
│   └── __init__.py
├── config/
│   └── profiles.yml        # Perfiles de configuración
├── docs/
│   ├── architecture.md     # Documentación técnica
│   └── usage.md            # Guía de uso avanzado
├── results/                # Output de pruebas (gitignored)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .gitignore
├── .dockerignore
└── README.md
```

## Perfiles de Carga

| Perfil     | Contenedores | Hilos/Inst | Reqs Totales | Uso                          |
|------------|-------------|------------|-------------|------------------------------|
| `light`    | 2           | 5          | 20,000      | Smoke test rápido            |
| `medium`   | 5           | 10         | 100,000     | Prueba moderada              |
| `aggressive` | 10        | 15–30      | 500,000     | Prueba de stress completa    |

```bash
# Usar perfil específico
docker compose --profile aggressive up -d --build
```

## Interpretación de Resultados

Al finalizar, cada contenedor muestra:

```
==================================================
  RESUMEN FINAL
==================================================
  Duracion total:     45.23s
  Exitosas (200):      42,000 (84.0%)
  Bloqueadas (429/503): 7,500 (15.0%)
  Errores:               500 (1.0%)
  Tiempo promedio:    0.123s
  Peticiones/segundo: 1105
```

- **200 OK** → Petición exitosa
- **429 Too Many Requests** → Rate limiting activo
- **503 Service Unavailable** → Servidor sobrecargado
- **Errores** → Timeouts o fallos de conexión

## Disclaimer

Esta herramienta debe usarse **exclusivamente** en entornos donde se tenga **autorización explícita por escrito** del propietario del sistema. El uso no autorizado constituye un delito informático en la mayoría de jurisdicciones.

## Licencia

MIT — Solo para fines educativos y de seguridad autorizada.
