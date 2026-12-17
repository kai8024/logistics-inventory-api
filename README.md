# Nexo Logístico · Gestión Logística e Inventario

Aplicación web responsive y API REST para gestionar un catálogo, ajustar existencias y seguir órdenes de envío. Cada orden solicita una cantidad de un producto. La API descuenta esa cantidad y registra la orden en una sola transacción. Cuando el stock es insuficiente, la solicitud devuelve `409 Conflict` y conserva las existencias.

- **Administrador:** panel de indicadores, inventario, gestión de cuentas y seguimiento de órdenes.
- **Operador:** inventario, registro de órdenes y actualización de estados.
- **Cliente:** catálogo, solicitudes de envío y seguimiento de sus propias órdenes.

## Versión para Windows

Descarga el paquete ZIP de la [versión estable](https://github.com/kai8024/logistics-inventory-api/releases). Instala Docker Desktop con Docker Compose v2, extrae toda la carpeta y abre `NexoLogistico.exe`.

Pulsa **Iniciar** en el lanzador para construir y arrancar los servicios. El primer arranque requiere conexión a Internet para descargar las imágenes y dependencias. El lanzador genera `.env` con una clave propia y selecciona puertos locales disponibles. Abre el navegador al completar el arranque y permite consultar `credenciales_usuarios.txt` o detener los servicios conservando sus datos.

El paquete incluye además `NexoLogistico-CLI.exe` para iniciar, consultar y detener los servicios desde PowerShell, sin instalar Python ni Node.js en el equipo.

```powershell
.\NexoLogistico-CLI.exe start
.\NexoLogistico-CLI.exe status
.\NexoLogistico-CLI.exe credentials
.\NexoLogistico-CLI.exe stop
```

Los ejecutables se utilizan desde la carpeta extraída del paquete. Docker Desktop ejecuta la API y PostgreSQL. El código fuente, los artefactos de la interfaz, el lanzador y los archivos de configuración se incluyen en el paquete, mientras que las cuentas y claves se generan en el equipo que lo ejecute.

## Arquitectura

```mermaid
flowchart LR
    Consumer["Navegador"] --> Web
    Client["Cliente HTTP / Swagger UI"] --> Routes
    Database[("PostgreSQL")]
    subgraph Application["Nexo Logístico · contenedor Docker"]
        Web["React · TypeScript · Tailwind CSS"] --> Routes
        Routes["app/api · rutas y dependencias"]
        Schemas["app/schemas · validación Pydantic"]
        Core["app/core · sesión, JWT y errores"]
        Services["app/services · inventario, órdenes y usuarios"]
        Models["app/models · entidades SQLAlchemy"]
        Routes --> Schemas
        Routes --> Core
        Routes --> Services
        Services --> Models
    end
    Core --> Database
    Models --> Database
```

La aplicación ejecuta `Base.metadata.create_all` al iniciar para crear las tablas que falten. Los cambios a tablas existentes requieren una migración de esquema.

| Capa | Tecnología |
| --- | --- |
| Interfaz web | React, TypeScript, Vite y Tailwind CSS |
| Servidor HTTP | Python 3.11+, FastAPI y Uvicorn |
| Validación | Pydantic v2 y Pydantic Settings |
| Persistencia | PostgreSQL, SQLAlchemy 2.0 y Psycopg 3 |
| Autenticación | JWT firmado con PyJWT y contraseñas con Passlib y bcrypt-SHA256 |
| Desarrollo y despliegue | Docker Compose para la aplicación local, Docker para Render y Neon para PostgreSQL remoto |
| Pruebas | Pytest, HTTPX y SQLite en memoria. Playwright para los flujos web |

## Instalación local

Necesitas Git, Python 3.11 o posterior y Docker con Compose v2.

```bash
git clone https://github.com/kai8024/logistics-inventory-api.git
cd logistics-inventory-api
```

### macOS y Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

### Windows PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Reemplaza el valor de `SECRET_KEY` en `.env` con la clave generada. El `DATABASE_URL` de ejemplo coincide con el servicio de desarrollo en `docker-compose.yml`.

| Variable | Valor o formato |
| --- | --- |
| `DATABASE_URL` | Requerida. Acepta `postgres://`, `postgresql://` y `postgresql+psycopg://`, incluidos sus parámetros de conexión. |
| `SECRET_KEY` | Requerida. Clave de firma JWT, de al menos 32 caracteres. |
| `ACCESS_TOKEN_MINUTES` | Opcional. Duración del JWT en minutos, con valor predeterminado de `30`. |
| `PORT` | Puerto HTTP del contenedor. Render lo define y Docker usa `8000` por defecto. |
| `WEB_PORT` | Opcional. Puerto publicado en desarrollo por Compose, con valor predeterminado `8002`. |
| `DB_PORT` | Opcional. Puerto local de PostgreSQL, con valor predeterminado `5432`. Ajusta también `DATABASE_URL` cuando conectes desde el equipo anfitrión. |

### Ejecutar la aplicación web completa

Con `.env` configurado y Docker Desktop activo, construye la interfaz y la API y espera a que PostgreSQL y el servicio web estén saludables.

```bash
docker compose --profile web up -d --build --wait web
```

Genera las cuentas de demostración desde la raíz del repositorio con el entorno virtual activo.

```bash
python -m app.demo
```

En PowerShell usa `.\.venv\Scripts\python.exe -m app.demo`. El comando genera tres cuentas, una de cada rol, con contraseñas aleatorias en `credenciales_usuarios.txt`. El archivo es local y está excluido de Git y del contenedor. Las ejecuciones posteriores reutilizan las mismas cuentas.

Accede a la aplicación en [http://127.0.0.1:8002](http://127.0.0.1:8002) y usa el correo y la contraseña del rol que quieras probar. Swagger continúa disponible en `/docs`.

Para detener los contenedores conservando los datos, ejecuta `docker compose --profile web stop`.

### Desarrollo de la API y de la interfaz

Inicia la base de datos y espera a que pase su comprobación de salud.

```bash
docker compose up -d --wait db
```

Arranca la API desde la raíz del repositorio.

```bash
python -m uvicorn app.main:app --reload
```

En PowerShell, ejecuta `.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload` con el intérprete del entorno virtual.

Abre [Swagger UI](http://127.0.0.1:8000/docs) o [ReDoc](http://127.0.0.1:8000/redoc). `GET /health` ejecuta una consulta contra la base de datos y responde `200` con `{"status":"ok"}` cuando está disponible. Si falla la consulta, responde `503`.

Para editar la interfaz con recarga automática, instala Node.js 22 o posterior y ejecuta desde `frontend/`.

```bash
npm ci
npm run dev
```

Vite usa por defecto `http://127.0.0.1:8000` como API. Si usas otro puerto, define `VITE_API_TARGET` en `frontend/.env.local`. Accede a Vite en [http://127.0.0.1:5173](http://127.0.0.1:5173). `npm run build` genera `frontend/dist`, que FastAPI sirve en `/` cuando existe.

### Cuentas internas

Después del primer arranque, ejecuta el comando en otra terminal desde la raíz del repositorio con el entorno virtual activo. El comando pide y confirma la contraseña sin mostrarla. En PowerShell, también puedes invocarlo con `.\.venv\Scripts\python.exe`.

```bash
python -m app.cli --role admin --email admin@example.com
python -m app.cli --role operador --email operador@example.com
```

El registro público asigna siempre el rol `cliente`. El login recibe `username` con el correo y `password` como formulario. Los endpoints protegidos reciben el token en `Authorization: Bearer <token>`.

## Endpoints y permisos

| Método y ruta | Permiso | Operación |
| --- | --- | --- |
| `GET /health` | Público | Comprueba la conexión a la base de datos. |
| `POST /auth/register` | Público | Crea una cuenta `cliente`. |
| `POST /auth/login` | Público | Emite un JWT de acceso. |
| `GET /auth/me` | Autenticado | Devuelve el perfil de la cuenta. |
| `GET /dashboard` | Autenticado | Indicadores de inventario y órdenes según el rol. |
| `GET /users`, `POST /users` | `admin` | Consulta y crea cuentas con el rol indicado. |
| `GET /products`, `GET /products/{id}` | Autenticado | Consulta el catálogo y el stock. |
| `POST /products` | `admin`, `operador` | Crea un producto con un SKU único y stock inicial. |
| `PUT /products/{id}` | `admin`, `operador` | Reemplaza el SKU, el nombre y la descripción del producto. |
| `PATCH /products/{id}/stock` | `admin`, `operador` | Ajusta el stock mediante `delta`, positivo para ingresos y negativo para salidas. |
| `DELETE /products/{id}` | `admin` | Elimina un producto sin órdenes asociadas. |
| `POST /orders` | Autenticado | Crea una orden propia en estado `pendiente` y descuenta el stock. |
| `GET /orders`, `GET /orders/{id}` | Autenticado | Muestra las órdenes propias al cliente y todas las órdenes a los roles internos. |
| `PATCH /orders/{id}/status` | `admin`, `operador` | Avanza el estado del envío. |

El flujo de envío es `pendiente` → `en_transito` → `entregado`. Repetir el estado actual devuelve la orden y una transición que omite o retrocede estados devuelve `409`.

Los listados ordenan por ID ascendente y aceptan `page` desde 1 y `page_size` entre 1 y 100. El tamaño predeterminado es 20 y la respuesta contiene `items`, `page`, `page_size` y `total`. Los productos y los usuarios admiten `search`, y las órdenes admiten `status`. Los errores incluyen `code` y `detail`. Las validaciones `422` devuelven en `detail` una lista con la ubicación, el mensaje y el tipo de cada error.

## Ejemplos con curl

Ejecuta los ejemplos en Bash, incluido Git Bash en Windows. Inicia la API y crea la cuenta `admin@example.com` antes de seguir el flujo. Usa la URL de tu servicio para probar un despliegue.

### Consultar salud y registrar un cliente

```bash
API_URL=http://127.0.0.1:8000
curl -fsS "$API_URL/health"

CLIENT_PASSWORD=$(python -c 'import secrets; print(secrets.token_urlsafe(24))')
curl -fsS "$API_URL/auth/register" \
  -H 'Content-Type: application/json' \
  --data "{\"email\":\"cliente@example.com\",\"password\":\"$CLIENT_PASSWORD\"}"
```

### Obtener tokens para cliente y administrador

```bash
CLIENT_TOKEN=$(curl -fsS "$API_URL/auth/login" \
  --data-urlencode 'grant_type=password' \
  --data-urlencode 'username=cliente@example.com' \
  --data-urlencode "password=$CLIENT_PASSWORD" | \
  python -c 'import json, sys; print(json.load(sys.stdin)["access_token"])')
unset CLIENT_PASSWORD

read -rsp 'Contraseña del administrador: ' ADMIN_PASSWORD
printf '\n'
ADMIN_TOKEN=$(curl -fsS "$API_URL/auth/login" \
  --data-urlencode 'grant_type=password' \
  --data-urlencode 'username=admin@example.com' \
  --data-urlencode "password=$ADMIN_PASSWORD" | \
  python -c 'import json, sys; print(json.load(sys.stdin)["access_token"])')
unset ADMIN_PASSWORD
```

### Crear un producto, registrar un envío y consultar las órdenes

```bash
PRODUCT_ID=$(curl -fsS "$API_URL/products" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  --data '{"sku":"CAJA-01","name":"Caja de embalaje","stock":20}' | \
  python -c 'import json, sys; print(json.load(sys.stdin)["id"])')

ORDER_ID=$(curl -fsS "$API_URL/orders" \
  -H "Authorization: Bearer $CLIENT_TOKEN" \
  -H 'Content-Type: application/json' \
  --data "{\"product_id\":$PRODUCT_ID,\"quantity\":3,\"delivery_address\":\"Calle 10 #20-30, Bogot\\u00e1\"}" | \
  python -c 'import json, sys; print(json.load(sys.stdin)["id"])')

curl -fsS "$API_URL/orders?page=1&page_size=10" \
  -H "Authorization: Bearer $CLIENT_TOKEN"
```

### Actualizar el estado de un envío

```bash
curl -fsS -X PATCH "$API_URL/orders/$ORDER_ID/status" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H 'Content-Type: application/json' \
  --data '{"status":"en_transito"}'
```

## Despliegue en Render con PostgreSQL en Neon

### 1. Crear la base de datos en Neon

1. Crea un proyecto de PostgreSQL en el plan **Free** desde la consola de Neon. Elige una región cercana a la que usarás en Render. [Planes de Neon](https://neon.com/docs/introduction/plans)
2. Pulsa **Connect**, selecciona la rama, la base de datos y un rol con permiso de creación de tablas. Desactiva **Connection pooling** en el cuadro de conexión para obtener la URL directa. [Conexión desde la consola](https://neon.com/docs/connect/connect-from-any-app#get-a-connection-string-from-the-neon-console)
3. Copia la URL completa, incluidos los parámetros que proporcione Neon, como `sslmode=require` y `channel_binding=require`. Guárdala como `DATABASE_URL` en Render. [Formato de conexión de Neon](https://neon.com/docs/connect/connect-from-any-app#how-do-i-connect-my-application-using-the-connection-string)

### 2. Crear el Web Service en Render

El archivo `render.yaml` define un Blueprint que puede crear el servicio Docker en el plan gratuito. Selecciona **New → Blueprint** en Render, conecta este repositorio y proporciona `DATABASE_URL` cuando se solicite. Render genera `SECRET_KEY` automáticamente. [Blueprints de Render](https://render.com/docs/blueprint-spec)

También puedes crear el servicio manualmente mediante los siguientes pasos.

1. En el dashboard de Render, elige **New → Web Service**, conecta GitHub y selecciona `logistics-inventory-api`. [Creación de un servicio desde GitHub](https://render.com/docs/your-first-deploy)
2. Configura la rama `main`, selecciona `Docker` en **Language** y conserva la raíz del repositorio como directorio de trabajo. Usa el `Dockerfile` de la raíz y deja **Docker Command** vacío para que se ejecute el `CMD` de la imagen. [Despliegue con Docker en Render](https://render.com/docs/docker)
3. Selecciona **Free** para una demostración. Considera el tiempo de arranque tras la inactividad y los límites de tráfico hacia servicios externos en este plan. [Límites del plan gratuito de Render](https://render.com/docs/free)
4. Agrega `DATABASE_URL` con la URL de Neon y `SECRET_KEY` con una clave nueva generada con `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Uvicorn escucha en `0.0.0.0` y usa el `PORT` que publica Render. [Configuración de puertos de Render](https://render.com/docs/web-services#port-binding)
5. Pulsa **Deploy**. En **Settings → Health Checks**, configura `/health` y guarda. Revisa los logs del primer arranque para confirmar que la API se conectó a Neon. [Health checks en Render](https://render.com/docs/health-checks)
6. Copia el dominio `onrender.com` que Render asigna al servicio y abre `/` para utilizar la interfaz web. Comprueba `/health` y `/docs`.

```bash
API_URL=https://tu-servicio.onrender.com
curl -fsS "$API_URL/health"
```

### 3. Provisionar el administrador en Neon

Una vez que `/health` responda `200`, usa el comando de administración desde tu equipo. En el entorno virtual local, con una `SECRET_KEY` válida en `.env`, carga temporalmente la URL de Neon para que el comando escriba en la base del despliegue.

```bash
read -rsp 'DATABASE_URL de Neon: ' DATABASE_URL
printf '\n'
export DATABASE_URL
python -m app.cli --role admin --email admin@example.com
unset DATABASE_URL
```

Prueba el login contra la URL pública y repite el flujo de inventario y envíos con la cuenta recién creada.

Para habilitar los tres perfiles de demostración en el despliegue, usa `python -m app.demo` en el paso anterior, con la URL de Neon cargada en `DATABASE_URL`. El comando reutiliza `credenciales_usuarios.txt` si ya existe.

## Pruebas automatizadas

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

En PowerShell, ejecuta ambos comandos con `.\.venv\Scripts\python.exe`. La suite usa una instancia de SQLite en memoria por aplicación de prueba. Comprueba registro, login, permisos, paginación, métricas, administración de usuarios, transiciones de envío e integridad del descuento de stock cuando falla la creación de una orden.

La prueba de navegador crea cuentas y datos temporales para comprobar el flujo de los tres roles. Desde `frontend/` instala las dependencias, compila el proyecto e instala el navegador de prueba.

```bash
npm ci
npm run build
npx playwright install chromium
```

Regresa a la raíz y ejecuta `python -m tests.run_web`. Puedes usar `--postgres` para realizar la prueba contra un esquema temporal de la base PostgreSQL configurada. Los datos de prueba se eliminan al terminar. En PowerShell, puedes definir `E2E_BROWSER_PATH` con la ruta a Chrome o Edge para utilizar el navegador instalado.

## Construir el paquete de release

En Windows x64, con Python, Node.js y Git disponibles, ejecuta desde la raíz del repositorio con el entorno virtual activo y los cambios publicados en Git.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-release.txt
.\.venv\Scripts\python.exe -m launcher.build_release
```

Los dos ejecutables, el ZIP portable y su manifiesto SHA-256 se generan en `release/v1.0.0/`. El historial de la versión está en [CHANGELOG.md](CHANGELOG.md).
