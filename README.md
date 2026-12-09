# 🎓 QuestBot (Python + Gradio + JWT + JSON + GLM)

**QuestBot** es un sitio web de chatbot escolar con diseño medieval estilo Tierra Media y animaciones 8-bit laterales, construido con **Python** y **Gradio 6**, con **registro/login guardado en JSON + autenticación JWT** y conexión en streaming a la **API de GLM (Z.ai / BigModel)**.

## Características

- **Autenticación con JSON + JWT (`auth.py`)**:
  - Registro y login de usuarios con contraseñas hasheadas (`PBKDF2-HMAC-SHA256` + salt) guardadas en `data/users.json`.
  - Emisión y verificación de tokens **JWT (`HS256`)** con sesión persistente en navegador (`gr.BrowserState`) e historial guardado por usuario en `data/chats.json`.
- **Interfaz medieval estilo web app real (`app.py`)**:
  - Página de inicio en dos columnas, barra de navegación fija, avatares vectoriales propios y animaciones 8-bit laterales.
  - Panel de perfil discreto (`🛡️ Mi cuenta`) con detalles de sesión JWT y opciones avanzadas ocultas por defecto.
- **Conexión en streaming con GLM (`glm_client.py`)**:
  - Compatible con **Z.ai Internacional** y **BigModel / Zhipu AI**, con soporte de modo *Thinking* y reintento automático ante saturación temporal (`429`).

## Ejecución local

1. Configura tu archivo `.env` (usa `.env.example` como guía):
   ```env
   GLM_API_KEY=tu_api_key_de_glm
   GLM_BASE_URL=https://api.z.ai/api/paas/v4/
   GLM_MODEL=glm-4.5-flash
   JWT_SECRET=tu_clave_secreta_jwt
   JWT_EXPIRE_HOURS=24
   ```
2. Ejecuta:
   ```powershell
   .\.venv\Scripts\python.exe app.py
   ```
3. Abre [http://127.0.0.1:7860](http://127.0.0.1:7860).

## Despliegue público en GitHub + Render (Gratis)

El proyecto ya incluye `render.yaml` y detección automática de `PORT` y `0.0.0.0` para Render.

1. **Sube este proyecto a un repositorio en GitHub** (`.gitignore` protege automáticamente `.env`, `.venv/` y `data/*.json`).
2. Entra a [https://dashboard.render.com](https://dashboard.render.com) e inicia sesión con GitHub.
3. Haz clic en **New + → Web Service** (o **New + → Blueprint** si prefieres usar `render.yaml` automáticamente) y selecciona tu repositorio.
4. Si eliges **Web Service** manual, configura:
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python app.py`
   - **Instance Type:** `Free`
5. En la sección **Environment Variables**, agrega:
   - `PYTHON_VERSION` = `3.12.8`
   - `GLM_API_KEY` = tu clave de GLM
   - `GLM_BASE_URL` = `https://api.z.ai/api/paas/v4/`
   - `GLM_MODEL` = `glm-4.5-flash`
   - `JWT_SECRET` = una cadena larga y segura (o déjala autogenerar si usas Blueprint)
6. Pulsa **Deploy Web Service**. En 2–3 minutos Render te dará tu URL pública tipo `https://questbot.onrender.com`.
