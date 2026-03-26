# No-RespondAI — Backend

> Agente IA de ventas para WhatsApp. Responde automáticamente los mensajes de tus clientes como un experto en ventas.

## Stack

- **Python 3.12** + **FastAPI**
- **Firestore** (NoSQL - GCP free tier)
- **Gemini 2.5 Flash-Lite** (LLM - Google AI Studio free tier)
- **WhatsApp Cloud API** (Meta)

---

## Configuración rápida

### 1. Clonar y crear entorno

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### 2. Configurar variables de entorno

```bash
cp .env.example .env
```

Editá `.env` con tus credenciales (ver secciones abajo para obtener cada una):

```env
# Auth
JWT_SECRET_KEY=genera-un-string-aleatorio-largo

# WhatsApp (ver sección "Configurar WhatsApp Cloud API")
WA_VERIFY_TOKEN=un-token-que-vos-elegís
WA_PHONE_NUMBER_ID=tu-phone-number-id
WA_ACCESS_TOKEN=tu-access-token-permanente

# Gemini (ver sección "Configurar Gemini API")
GEMINI_API_KEY=tu-api-key
GEMINI_MODEL=gemini-2.5-flash-lite

# Agent
AGENT_RESPONSE_DELAY_MIN=5
AGENT_RESPONSE_DELAY_MAX=15
```

### 3. Levantar el servidor

```bash
source .venv/bin/activate
uvicorn app.main:app --reload --port 8080
```

Abrir en http://localhost:8080/docs para ver la documentación interactiva de la API (Swagger).

---

## 🔑 Configurar API Keys

### WhatsApp Cloud API (Meta)

La WhatsApp Cloud API es la forma oficial de enviar y recibir mensajes de WhatsApp programáticamente. Es gratis — solo pagás por mensaje enviado.

#### Paso 1: Crear Meta App

1. Ir a [Meta for Developers](https://developers.facebook.com/)
2. Click en **"My Apps"** → **"Create App"**
3. Seleccionar **"Other"** → **"Business"**
4. Nombrar la app (ej: "No-RespondAI") y seleccionar tu Meta Business Account

#### Paso 2: Agregar WhatsApp

1. En tu app, ir a **"Add Products"** → buscar **"WhatsApp"** → **"Set up"**
2. Vas a ver el panel de WhatsApp con un **número de teléfono de prueba** (test number)
3. Anotá estos valores del panel:
   - **Phone Number ID** → va en `WA_PHONE_NUMBER_ID`
   - **WhatsApp Business Account ID** (WABA ID)

#### Paso 3: Token de acceso temporal (para testing)

1. En el panel de WhatsApp, bajo **"API Setup"**, vas a ver un **Temporary Access Token**
2. Copialo → va en `WA_ACCESS_TOKEN`
3. ⚠️ Este token expira en 24 horas. Para producción necesitás un token permanente (paso 5).

#### Paso 4: Configurar Webhook

1. En **"Configuration"** → **"Webhook"**
2. **Callback URL**: Tu URL pública + `/webhook`
   - Local con ngrok: `https://tu-id.ngrok-free.app/webhook`
   - Producción: `https://tu-cloud-run-url/webhook`
3. **Verify Token**: El mismo valor que pusiste en `WA_VERIFY_TOKEN` del `.env`
4. Click **"Verify and Save"**
5. Suscribirse a: **messages** (en Webhook Fields)

#### Paso 5: Token permanente (para producción)

1. Ir a **Meta Business Suite** → **"Settings"** → **"System Users"**
2. Crear un System User con rol **Admin**
3. Asignarle la app y permisos: `whatsapp_business_messaging`, `whatsapp_business_management`
4. Generar token → va en `WA_ACCESS_TOKEN` (este no expira)

#### Paso 6: Agregar número de teléfono real (producción)

1. En el panel de WhatsApp → **"Phone Numbers"** → **"Add Phone Number"**
2. Ingresar un número que NO esté registrado en WhatsApp personal
3. Verificar con código SMS o llamada
4. Actualizar `WA_PHONE_NUMBER_ID` con el ID del nuevo número

#### Testing local con ngrok

Para recibir webhooks localmente:

```bash
# Terminal 1: levantar backend
uvicorn app.main:app --reload --port 8080

# Terminal 2: exponer con ngrok
ngrok http 8080
```

Copiar la URL de ngrok (ej: `https://abc123.ngrok-free.app`) y configurarla como Callback URL en el paso 4.

---

### Gemini API (Google AI Studio)

Gemini es el LLM que usa el agente para generar respuestas de ventas. El free tier incluye ~1000 requests/día.

#### Paso 1: Obtener API Key

1. Ir a [Google AI Studio](https://aistudio.google.com/)
2. Loguearse con la cuenta de Google
3. Click en **"Get API Key"** (menú lateral izquierdo)
4. **"Create API Key"** → seleccionar un proyecto de GCP (o crear uno nuevo)
5. Copiar la API Key → va en `GEMINI_API_KEY`

Eso es todo. No necesitás configurar billing ni nada más para el free tier.

#### Modelos disponibles

| Modelo | Costo | Uso recomendado |
|---|---|---|
| `gemini-2.5-flash-lite` | **Gratis** (5-15 RPM) | MVP, ideal para arrancar |
| `gemini-2.5-flash` | $0.30/1M input tokens | Si necesitás más calidad |
| `gemini-2.5-pro` | $1.25/1M input tokens | Respuestas premium |

Configurar el modelo en `.env`:
```env
GEMINI_MODEL=gemini-2.5-flash-lite
```

---

### GCP / Firestore (para desarrollo local)

Para desarrollo local podés usar el **Firestore Emulator** (no necesitás cuenta GCP):

```bash
# Instalar Firebase CLI
npm install -g firebase-tools

# Iniciar emulador de Firestore
firebase emulators:start --only firestore
```

Agregar en `.env`:
```env
FIRESTORE_EMULATOR_HOST=localhost:8080
```

Para conectar a Firestore real en GCP:
```bash
# Autenticar
gcloud auth application-default login

# Configurar proyecto
export GCP_PROJECT_ID=tu-proyecto-gcp
```

---

## API Endpoints

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/health` | Health check |
| `GET` | `/webhook` | Verificación Meta |
| `POST` | `/webhook` | Recibe mensajes WhatsApp |
| `POST` | `/auth/register` | Crear cuenta |
| `POST` | `/auth/login` | Login → JWT |
| `GET` | `/conversations` | Listar conversaciones |
| `GET` | `/conversations/{cid}/{convo_id}` | Historial completo |
| `POST` | `/conversations/{cid}/{convo_id}/takeover` | Humano toma control |
| `POST` | `/conversations/{cid}/{convo_id}/release` | Devolver al agente |
| `POST` | `/conversations/{cid}/{convo_id}/send` | Enviar mensaje manual |
| `GET/POST/PUT/DELETE` | `/products` | CRUD productos |
| `GET/PUT` | `/settings` | Config del agente |
| `GET` | `/settings/stats` | Métricas dashboard |

---

## Estructura del proyecto

```
backend/
├── Dockerfile
├── pyproject.toml
├── .env.example
└── app/
    ├── main.py              # FastAPI app
    ├── config.py            # Settings (env vars)
    ├── db.py                # Firestore client
    ├── core/
    │   ├── security.py      # JWT + bcrypt
    │   └── deps.py          # Auth dependency
    ├── services/
    │   ├── agent.py         # 🧠 Core pipeline
    │   ├── whatsapp.py      # WhatsApp API client
    │   ├── gemini.py        # Gemini LLM client
    │   └── prompts.py       # Sales prompts
    └── api/
        ├── webhook.py       # WhatsApp webhooks
        ├── auth.py          # Register + Login
        ├── conversations.py # Conversaciones
        ├── products.py      # Productos
        └── settings.py      # Configuración
```

---

## Deploy (Cloud Run)

```bash
# Build y push imagen Docker
gcloud builds submit --tag REGION-docker.pkg.dev/PROJECT_ID/no-respondai/backend:latest

# O con Terraform (recomendado)
cd ../infra
terraform apply
```
