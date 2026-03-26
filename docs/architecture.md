# No-RespondAI — Arquitectura SaaS

## Estado Actual vs. Objetivo

| Aspecto | Hoy (PoC) | Objetivo (SaaS) |
|---------|-----------|-----------------|
| Fuente de datos | 1 Google Sheet hardcodeado por negocio | Upload Excel + Google Drive dinámico |
| Multi-tenant | Manual (1 doc Firestore por business) | Onboarding self-service, aislamiento total |
| Consulta de datos | Dump completo del sheet al modelo | JSON cacheado + lectura inteligente |
| Tools del agente | 3 funciones fijas | Registro dinámico de herramientas por negocio |
| Frontend | No existe | Dashboard completo |
| APIs externas | Ninguna | Agendamiento, CRM, etc. |

---

## Arquitectura Propuesta

```mermaid
graph TB
    subgraph "Frontend (React/Next.js)"
        FE_DASH[Dashboard]
        FE_CHAT[Chat Preview]
        FE_FILES[Gestión de Archivos]
        FE_CONFIG[Configuración del Agente]
    end

    subgraph "Backend (FastAPI - Cloud Run)"
        API[API Gateway + Auth]
        AGENT[Agent Orchestrator]
        INGEST[Ingestion Service]
        TOOLS[Tool Registry]
    end

    subgraph "Data Layer"
        FS[(Firestore - Config/Conversations)]
        GCS[(Cloud Storage - JSON Parseado)]
    end

    subgraph "AI Layer"
        GEMINI[Gemini 2.5 Flash]
        EMB[Embedding API]
    end

    subgraph "Integrations"
        WA[WhatsApp Cloud API]
        DRIVE[Google Drive API]
        CAL[Calendly / AgendaPro]
    end

    FE_DASH --> API
    FE_CHAT --> API
    FE_FILES --> API
    FE_CONFIG --> API

    API --> AGENT
    API --> INGEST
    AGENT --> TOOLS
    AGENT --> GEMINI
    INGEST --> GCS
    TOOLS --> GCS
    TOOLS --> DRIVE
    TOOLS --> CAL
    GEMINI --> EMB

    WA --> API
    AGENT --> WA
    AGENT --> FS
```

---

## Decisión Técnica: JSON Semi-Estructurado

### Enfoque elegido: **Texto plano + JSON cacheado**

| Tamaño | Estrategia | Ejemplo |
|--------|-----------|---------|
| **< 500 filas** | Pasar todo como texto al LLM | Agenda semanal, lista de servicios |
| **500 - 10K filas** | JSON en GCS, pasar headers + muestra, LLM pide hojas específicas | Catálogo grande, historial |
| **> 10K filas** | NL2SQL (futuro, Fase 5) | Datasets analíticos |

### Justificación

- Los clientes típicos (centros médicos, peluquerías) tienen sheets de **50-500 filas**
- El LLM interpreta tablas en texto plano sorprendentemente bien
- No se necesita SQL ni schemas — el modelo entiende "columna vacía = slot libre"
- Almacenar JSON parseado en Cloud Storage evita releer el sheet en cada mensaje
- **No usar RAG/embeddings** para datos tabulares: es para texto libre (docs, FAQs)

---

## Diseño de Ingesta de Datos

### Flujo de Upload Excel

```mermaid
sequenceDiagram
    participant U as Usuario (Frontend)
    participant API as Backend API
    participant GCS as Cloud Storage
    participant FS as Firestore

    U->>API: POST /data-sources/upload (archivo Excel)
    API->>API: Parsear Excel (openpyxl)
    API->>GCS: Guardar JSON parseado
    API->>FS: Crear data_source doc (metadata + schema)
    API->>U: Response 201 (datos listos)
```

### Flujo Google Drive

```mermaid
sequenceDiagram
    participant U as Usuario
    participant API as Backend
    participant GD as Google Drive API
    participant ING as Ingestion

    U->>API: POST /data-sources/drive (file_id, tipo)
    API->>GD: Descargar archivo
    GD-->>API: Contenido del archivo
    API->>API: Parsear y guardar como JSON
    Note over API: Excel → JSON en GCS<br/>Sheet → Sync periódico<br/>Doc → Embeddings (futuro)
    API-->>U: Data source creado
```

### Modelo de Datos para Data Sources

```python
# Firestore: /businesses/{id}/data_sources/{source_id}
{
    "type": "excel" | "google_sheet" | "google_drive",
    "name": "Agenda Marzo 2026",
    "origin_url": "https://docs.google.com/spreadsheets/d/...",
    "storage_path": "gs://no-respondai-files/biz123/agenda.json",  # JSON parseado
    "sheets": {
        "plani_1": {"headers": ["Profesional", "Lunes", ...], "row_count": 45},
        "plani_2": {"headers": ["Profesional", "Lunes", ...], "row_count": 38},
    },
    "total_rows": 83,
    "status": "ready" | "processing" | "error",
    "sync_mode": "manual" | "on_change" | "hourly",
    "last_synced_at": "2026-03-25T15:00:00Z",
    "created_at": "2026-03-25T14:00:00Z"
}
```

---

## Diseño de Tools (Herramientas del Agente)

### Evolución del Sistema de Tools

**Hoy**: 3 funciones Python hardcodeadas.

**Propuesta**: Registry dinámico donde cada negocio puede tener tools distintos.

```python
# Tool Registry — cada business tiene su set de tools
TOOL_REGISTRY = {
    "consultar_datos": {
        "function": consultar_datos,
        "requires": ["data_sources"],  # solo si hay datos cargados
        "description": "Consulta datos del negocio (agenda, servicios, etc.)"
    },
    "crear_agendamiento": {
        "function": crear_agendamiento,
        "requires": ["integration:calendar"],  # solo si tiene integración
        "description": "Crea una cita/reserva"
    },
    "obtener_fecha_hora": {
        "function": obtener_fecha_hora_actual,
        "requires": [],  # siempre disponible
        "description": "Obtiene fecha y hora actual"
    },
}

# Al momento de llamar a Gemini, filtrar solo los tools aplicables:
def get_tools_for_business(business: dict) -> list:
    available = []
    for name, tool in TOOL_REGISTRY.items():
        if all(req_met(business, r) for r in tool["requires"]):
            available.append(tool["function"])
    return available
```

### Tool: `consultar_datos` (reemplazo de [leer_informacion_negocio](file:///home/daswort/projects/no-respondai/backend/app/services/tools.py#34-50))

```python
def consultar_datos(pregunta: str) -> str:
    """Consulta los datos del negocio para responder una pregunta.

    Args:
        pregunta: Descripción de lo que necesitas saber
                  (ej: 'horarios disponibles del jueves', 'servicios con precio')

    Returns:
        Datos relevantes del negocio en formato texto.
    """
    business_id = _context["business_id"]
    sources = get_data_sources(business_id)

    # Datasets pequeños (<500 filas): pasar todo como texto plano
    if sources.total_rows < 500:
        return read_all_sources_as_text(sources)

    # Datasets medianos: pasar headers + muestra, el LLM pide hojas
    return format_summary_with_headers(sources)
```

### Tool: `crear_agendamiento`

```python
def crear_agendamiento(
    profesional: str,
    fecha: str,
    hora: str,
    nombre_paciente: str,
    motivo: str
) -> str:
    """Crea una cita en la agenda del negocio.

    Args:
        profesional: Nombre exacto del profesional (ej: 'Lic. Valeria Ríos')
        fecha: Fecha en formato DD/MM/YYYY
        hora: Hora en formato HH:MM
        nombre_paciente: Nombre completo del paciente
        motivo: Motivo de la consulta

    Returns:
        Confirmación de la cita creada o error.
    """
    # 1. Verificar disponibilidad real
    # 2. Escribir en el spreadsheet/sistema
    # 3. Opcionalmente: crear en API externa (Calendly, etc.)
```

---

## Contratos API

### Data Sources

```
POST   /api/data-sources                    # Crear fuente de datos
GET    /api/data-sources                    # Listar fuentes
GET    /api/data-sources/{id}               # Detalle de una fuente
DELETE /api/data-sources/{id}               # Eliminar fuente
POST   /api/data-sources/{id}/sync          # Forzar re-sincronización
POST   /api/data-sources/upload             # Upload archivo Excel
POST   /api/data-sources/connect-drive      # Conectar archivo de Drive
```

#### Payloads

```jsonc
// POST /api/data-sources/upload
// Content-Type: multipart/form-data
{
    "file": "<binary>",
    "name": "Agenda Marzo"    // opcional
}

// Response 201
{
    "id": "ds_abc123",
    "name": "Agenda Marzo",
    "type": "excel",
    "status": "processing",
    "schema": null,  // se llena al procesar
    "row_count": null
}

// POST /api/data-sources/connect-drive
{
    "file_id": "1_tNdjcHSKsI1TXEhu8W7Q7NKjWpmbdyoKSZ_mWKPI30",
    "sync_mode": "hourly"
}
```

### Settings (extender existente)

```jsonc
// PUT /settings
{
    "name": "Centro Psicológico Mente Sana",
    "tone": "friendly",
    "agent_active": true,
    "custom_rules": "Las sesiones duran 50 minutos...",
    "integrations": {
        "calendar": {
            "provider": "google_calendar",
            "calendar_id": "abc@group.calendar.google.com"
        }
    }
}
```

### Conversations (extender existente)

```
GET /api/conversations                      # Lista con filtros
GET /api/conversations/{id}/messages        # Mensajes de una conv.
POST /api/conversations/{id}/takeover       # Human takeover
POST /api/conversations/{id}/release        # Devolver al agente
```

---

## Stack Tecnológico

| Componente | Tecnología | Justificación |
|-----------|-----------|---------------|
| **Backend** | FastAPI (Python) | Ya implementado, async, tipado |
| **Frontend** | Next.js 14 (React) | SSR, App Router, rápido de iterar |
| **Base config** | Firestore | Ya implementado, buen fit para docs/config |
| **Storage** | Cloud Storage | JSON parseado de Excel/Sheets |
| **AI** | Gemini 2.5 Flash | Ya integrado, function calling, buen costo |
| **Auth** | JWT (existente) → Firebase Auth | Migrar progresivamente para OAuth/social |
| **Deploy** | Cloud Run | Ya configurado en Terraform |
| **Infra** | Terraform | Ya implementado |

> [!TIP]
> **Sin PostgreSQL ni base vectorial.** Los datos tabulares se parsean a JSON y el LLM los interpreta directamente. SQL solo se agregaría en Fase 5 si un cliente tiene >10K filas.

---

## Multi-Tenancy

### Modelo de Aislamiento

```
Firestore:
  /businesses/{biz_id}/              → Config, settings
  /businesses/{biz_id}/contacts/     → Contactos del negocio
  /businesses/{biz_id}/data_sources/ → Metadata de fuentes

Cloud Storage:
  gs://no-respondai-files/{biz_id}/  → JSON parseado por tenant
```

### Control de Acceso

- Cada request del frontend lleva JWT con `business_id`
- Middleware valida que el recurso pertenece al business
- Archivos en GCS usan paths con `business_id` como prefijo

---

## Frontend — Vistas Clave

### 1. Dashboard Principal
- Métricas: conversaciones activas, contactos, mensajes hoy
- Estado del agente (activo/pausado)
- Últimas conversaciones

### 2. Fuentes de Datos (`/data-sources`)
- Lista de fuentes conectadas con estado (ready/processing/error)
- Botón "Subir Excel" → upload modal
- Botón "Conectar Google Drive" → OAuth flow → file picker
- Preview de datos (primeras 10 filas)
- Acciones: re-sync, eliminar

### 3. Configuración del Agente (`/settings`)
- Nombre del negocio
- Tono (selector: formal/friendly/salesman)
- Reglas personalizadas (textarea)
- Conexión WhatsApp (phone_number_id, access_token)
- Integraciones (calendario, CRM)

### 4. Conversaciones (`/conversations`)
- Lista de conversaciones con filtros (activas, cerradas, takeover)
- Vista de chat con mensajes
- Botón "Tomar control" / "Devolver al agente"

### 5. Chat Preview (`/chat-preview`)
- Simulador del agente (sin WhatsApp)
- Para probar respuestas antes de activar

---

## Flujo Completo: Pregunta → Respuesta

```mermaid
sequenceDiagram
    participant P as Paciente (WhatsApp)
    participant WA as WhatsApp API
    participant API as Backend
    participant FS as Firestore
    participant AG as Agent
    participant TR as Tool Registry
    participant GCS as Cloud Storage/Sheets
    participant GEM as Gemini

    P->>WA: "Quiero agendar con psicóloga"
    WA->>API: POST /webhook
    API->>FS: Buscar business por phone_number_id
    API->>FS: Find/create contact + conversation
    API->>FS: Guardar mensaje inbound
    API->>AG: process_incoming_message()

    AG->>FS: Cargar historial de conversación
    AG->>TR: get_tools_for_business()
    TR-->>AG: [consultar_datos, crear_agendamiento, fecha_hora]

    AG->>GEM: System prompt + historial + tools
    GEM->>GEM: Decide llamar consultar_datos("disponibilidad psicóloga")
    GEM->>TR: consultar_datos("disponibilidad psicóloga")
    TR->>GCS: Leer JSON cacheado (o Sheet directo)
    GCS-->>TR: Datos de disponibilidad
    TR-->>GEM: "Lic. Valeria Ríos: Jue 10:00, Vie 14:00..."
    GEM-->>AG: "¡Hola! La Lic. Valeria Ríos tiene disponible jueves 10:00..."

    AG->>AG: Simular delay humano (5-15s)
    AG->>WA: Enviar respuesta
    WA->>P: Mensaje de WhatsApp
    AG->>FS: Guardar mensaje outbound
```

---

## Plan de Implementación por Fases

### Fase 1 — Estabilizar el PoC (1-2 semanas)
- [x] Integración Google Sheets
- [x] Function calling con Gemini
- [x] Fix: asegurar que el tool se llame y devuelva datos reales
- [x] Agregar retry con backoff para errores 503
- [x] Logging estructurado

### Fase 2 — Multi-tenant + API (2-3 semanas)
- [x] Endpoint de onboarding (registro de business)
- [x] Upload Excel → parseo → JSON en Cloud Storage
- [x] Endpoint CRUD de data sources
- [x] Tool `consultar_datos` dinámico

### Fase 3 — Frontend MVP (2-3 semanas)
- [x] Next.js scaffold
- [x] Auth (login/registro)
- [x] Dashboard con métricas
- [x] Gestión de fuentes de datos
- [x] Vista de conversaciones

### Fase 4 — Integraciones (2 semanas)
- [ ] Google Calendar / Calendly
- [ ] Tool `crear_agendamiento` con API real (skeleton registrado, falta integración)
- [ ] Sync automático de Google Drive

### Fase 5 — Escala (ongoing)
- [ ] NL2SQL con PostgreSQL para datasets >10K filas
- [ ] RAG con embeddings para documentos no estructurados
- [ ] Analytics de conversaciones
- [ ] Billing / planes

---

## Decisiones Clave Justificadas

| Decisión | Alternativa descartada | Por qué |
|----------|----------------------|---------|
| JSON en GCS para datos | PostgreSQL / base vectorial | El LLM interpreta tablas en texto plano; SQL y embeddings son overkill para <500 filas |
| Next.js para frontend | Flutter Web | Más rápido de iterar, mejor SEO, ecosystem más maduro para dashboards |
| Firestore para config | PostgreSQL para todo | Ya implementado, excelente para docs/real-time |
| Gemini function calling | LangChain/LlamaIndex | SDK nativo de Google, menos abstracciones, menor latencia |
| Multi-tenant por prefijo GCS | Schema por tenant | Más simple de implementar, suficiente hasta ~1000 tenants |
