# Guía de Uso Avanzado

## Ejecución Selectiva de Contenedores

```bash
# Solo instancias impares
docker compose up ddos-01 ddos-03 ddos-05 ddos-07 ddos-09 -d --build

# Una sola instancia con config custom
docker compose run --rm -e TARGET_URL=https://example.com -e THREADS=5 ddos-01
```

## Modo Desarrollo (Build Local)

```bash
docker compose build --no-cache
docker compose up -d
```

## Visualización de Logs

```bash
# Todos los contenedores
docker compose logs -f --tail=100

# Un contenedor específico
docker compose logs -f ddos-05

# Con timestamps
docker compose logs -f -t
```

## Escalar Manualmente

```bash
# Escalar a 20 instancias del mismo perfil
docker compose up -d --build --scale ddos-01=20
```

## Análisis de Resultados

Los logs contienen datos estructurados. Para extraer y analizar:

```bash
# Extraer resúmenes de todos los contenedores
docker compose logs | grep "RESUMEN" -A 10

# Guardar logs a archivo
docker compose logs > results/test-$(Get-Date -Format yyyyMMdd-HHmmss).log
```

## Limpieza Total

```bash
# Eliminar contenedores, redes e imágenes
docker compose down --rmi all -v
```

## Configuración de Red Personalizada

Crea una red aislada si el objetivo está en un entorno controlado:

```bash
docker network create --driver bridge load-test-net
```

Luego en `docker-compose.yml`:

```yaml
networks:
  default:
    external:
      name: load-test-net
```

## Personalización de User-Agents

Edita `src/load_test.py` en la variable `USER_AGENTS` para agregar o modificar perfiles de navegador.

## Headers Personalizados

Modifica la función `crear_sesion()` en `src/load_test.py` para agregar headers específicos (tokens, cookies, etc.).
