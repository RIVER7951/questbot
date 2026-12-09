# QuestBot

Aplicación web de un chatbot escolar hecha con Python y Gradio. Incluye registro e inicio de sesión de usuarios (guardados en JSON y validados con JWT) y conexión directa a la API de GLM para responder preguntas desde el chat.

## Qué incluye el proyecto

- Registro y login de usuarios en `data/users.json` con contraseñas encriptadas (PBKDF2-SHA256) y sesiones con JWT (`auth.py`).
- Historial de conversaciones por usuario guardado en `data/chats.json`.
- Conexión a la API de GLM (Z.ai / BigModel) usando el cliente compatible con OpenAI (`glm_client.py`).
- Interfaz web hecha con Gradio y estilos personalizados (`app.py`).

## Archivos principales

- `app.py` - interfaz web (login, registro, chat y perfil de cuenta)
- `auth.py` - manejo de usuarios en JSON, hash de contraseñas y tokens JWT
- `glm_client.py` - conexión y streaming con la API de GLM
- `assets/` - logo y avatares en SVG
- `requirements.txt` - dependencias del proyecto
- `render.yaml` - configuración para desplegar en Render

## Cómo correrlo en local

1. Instalar dependencias (recomendado usar entorno virtual):

```bash
pip install -r requirements.txt
```

2. Crear un archivo `.env` tomando como base `.env.example`:

```env
GLM_API_KEY=tu_api_key
GLM_BASE_URL=https://api.z.ai/api/paas/v4/
GLM_MODEL=glm-4.5-flash
JWT_SECRET=clave_secreta_jwt
JWT_EXPIRE_HOURS=24
```

3. Ejecutar la aplicación:

```bash
python app.py
```

4. Abrir en el navegador `http://127.0.0.1:7860`.

## Despliegue en Render

El proyecto detecta automáticamente el puerto `PORT` al ejecutarse en Render. Solo se conecta el repositorio de GitHub en Render (como Web Service o Blueprint con `render.yaml`) y se configuran las variables de entorno `GLM_API_KEY`, `GLM_BASE_URL`, `GLM_MODEL` y `JWT_SECRET`.
