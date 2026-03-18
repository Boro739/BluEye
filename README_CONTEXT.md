# BluEye — Contexto del Proyecto y Cambios Recientes

Este documento resume el contexto funcional y técnico del repositorio para acelerar futuras sesiones de trabajo.

## 1) ¿De qué trata BluEye?

BluEye es una plataforma de prevención y respuesta ante riesgos climáticos (en especial huracanes), compuesta por:

- `frontend/`: app móvil/web con React Native + Expo.
- `backend/`: API Node.js/Express histórica.
- `backend-python/`: API FastAPI (en evolución) con módulos de alertas, notificaciones, feedback y usuarios.

Objetivo principal:

- Consultar condiciones meteorológicas y alertas.
- Calcular/mostrar niveles de riesgo.
- Entregar información accionable al usuario final.

## 2) Arquitectura actual (resumen)

- **Frontend** consume endpoints del backend para alertas y funciones de usuario.
- **Backend Python** usa:
  - FastAPI como framework HTTP.
  - SQLAlchemy async (`asyncpg`) para PostgreSQL.
  - Integración con OpenWeather (One Call 3.0) para alertas meteorológicas.
  - Integración Firebase en módulos de notificaciones.

## 3) Cambios recientes detectados (working tree)

### 3.1 Alertas v1 + OpenWeather

Se añadieron endpoints versionados y un endpoint de clima:

- `GET /api/v1/alerts`
- `GET /api/v1/alerts/{id}`
- `GET /api/v1/alerts/weather?lat=...&lon=...&exclude=...`

Archivos involucrados:

- `backend-python/app/features/alerts/router.py`
- `backend-python/app/features/alerts/schemas.py`
- `backend-python/app/features/alerts/openweather_service.py` (nuevo)

Qué hace el servicio nuevo:

- Llama a `https://api.openweathermap.org/data/3.0/onecall`.
- Normaliza ubicación, clima actual y alertas.
- Calcula `risk_level` en base a velocidad de viento (categoría tipo Saffir-Simpson).

### 3.2 Módulo de usuarios (nuevo)

Se creó módulo completo de usuarios en FastAPI:

- `POST /api/v1/users`
- `GET /api/v1/users`
- `GET /api/v1/users/{user_id}`
- `PATCH /api/v1/users/{user_id}`
- `DELETE /api/v1/users/{user_id}`

Archivos nuevos:

- `backend-python/app/features/users/router.py`
- `backend-python/app/features/users/schemas.py`
- `backend-python/app/features/users/service.py`

Persistencia:

- Tabla `users` creada automáticamente al iniciar app (`ensure_users_table`).
- Campos: `id`, `name`, `email` (único), `city`, `lat`, `lon`, `created_at`, `updated_at`.

### 3.3 Integración en arranque

`backend-python/app/main.py` ahora:

- Registra el router de usuarios.
- Ejecuta `ensure_users_table(engine)` en `lifespan`.

## 4) Variables de entorno relevantes (backend-python)

Definidas en `backend-python/app/core/config.py`:

- `DATABASE_URL`
- `FIREBASE_PROJECT_ID`
- `FIREBASE_CLIENT_EMAIL`
- `FIREBASE_PRIVATE_KEY`
- `NOTIF_API_KEY`
- `OPENWEATHER_API_KEY`

## 5) Estado de calidad rápida

Resultado de revisión estática rápida:

- Sin errores de análisis en los archivos modificados.
- `requirements.txt` incluye dependencias clave (`fastapi`, `sqlalchemy`, `httpx`, `email-validator`, etc.).

Riesgos técnicos a considerar:

- En `PATCH /api/v1/users/{user_id}`, uso de `COALESCE` impide “limpiar” valores a `null` de forma explícita.
- `limit/offset` no tienen restricciones de rango en router.
- Errores de OpenWeather actualmente pueden exponer detalle textual del upstream.

## 6) Próximos pasos recomendados

1. Agregar validaciones de paginación (`limit >= 1`, `offset >= 0`, tope máximo).
2. Ajustar `PATCH` para diferenciar “no enviado” vs `null` explícito.
3. Sanitizar mensajes de error de OpenWeather para producción.
4. Añadir tests de integración mínimos para `users` y `alerts/weather`.

## 7) Cómo usar este documento en próximas sesiones

Al iniciar una nueva sesión, revisar primero:

1. Este archivo (`README_CONTEXT.md`).
2. `README.md` (visión general).
3. `backend-python/app/main.py` (routers activos y lifecycle).
4. `git diff`/`git status` para cambios en curso.
