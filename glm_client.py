"""Cliente OpenAI-compatible para conectarse a la API de GLM (Z.ai / Zhipu BigModel)."""

from __future__ import annotations

import os
import time
from collections.abc import Generator
from typing import Any

from dotenv import load_dotenv
from openai import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    BadRequestError,
    NotFoundError,
    OpenAI,
    RateLimitError,
)

load_dotenv()

DEFAULT_BASE_URL = os.getenv("GLM_BASE_URL", "https://api.z.ai/api/paas/v4/").strip()
DEFAULT_MODEL = os.getenv("GLM_MODEL", "glm-4.5-flash").strip()
DEFAULT_SYSTEM_PROMPT = os.getenv(
    "GLM_SYSTEM_PROMPT",
    (
        "Eres QuestBot, un asistente escolar amigable, claro y curioso creado para responder "
        "preguntas sobre cualquier tema que el usuario quiera saber (matemáticas, ciencias, "
        "programación, historia, redacción, idiomas y cultura general). Explica paso a paso con "
        "ejemplos sencillos, usa un tono cercano y estructurado, y responde en el idioma en que te hablen."
    ),
).strip()

PRESET_ENDPOINTS: dict[str, str] = {
    "Z.ai Internacional (Estándar)": "https://api.z.ai/api/paas/v4/",
    "Z.ai Internacional (Coding Plan)": "https://api.z.ai/api/coding/paas/v4/",
    "BigModel / Zhipu AI (China Estándar)": "https://open.bigmodel.cn/api/paas/v4/",
    "BigModel / Zhipu AI (Coding Plan)": "https://open.bigmodel.cn/api/coding/paas/v4/",
}

PRESET_MODELS: list[str] = [
    "glm-4.5-flash",
    "glm-4.7-flash",
    "glm-4.7",
    "glm-4.6",
    "glm-4.5",
    "glm-5.3-flash",
    "glm-5.3",
    "glm-5.4",
    "glm-4-flash",
]


def get_effective_api_key(override_key: str | None = None) -> str:
    """Devuelve la API key ingresada en la UI o, en su defecto, la configurada en .env."""
    if override_key and override_key.strip():
        return override_key.strip()
    return (os.getenv("GLM_API_KEY") or os.getenv("ZAI_API_KEY") or "").strip()


def has_env_api_key() -> bool:
    """Indica si existe una API key configurada en las variables de entorno / .env."""
    return bool((os.getenv("GLM_API_KEY") or os.getenv("ZAI_API_KEY") or "").strip())


def _extract_text_content(content: Any) -> str:
    """Normaliza el contenido de mensajes de Gradio (str o lista de bloques) a texto plano."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict) and item.get("type") == "text":
                parts.append(str(item.get("text", "")))
        return "\n".join(p for p in parts if p).strip()
    return str(content or "")


def _is_transient_overload(exc: Exception) -> bool:
    if not isinstance(exc, RateLimitError):
        return False
    detail = str(exc).lower()
    return "overloaded" in detail or "访问量过大" in str(exc) or "rate limit" in detail


def _format_api_error(exc: Exception, base_url: str, model: str) -> str:
    if isinstance(exc, AuthenticationError):
        return (
            "⚠️ **Error de autenticación (401):** La API Key de GLM no es válida o no corresponde "
            f"al endpoint seleccionado (`{base_url}`). Verifica tu clave en la pestaña de **Configuración API** "
            "o cambia entre Z.ai y BigModel."
        )
    if isinstance(exc, NotFoundError):
        return (
            f"⚠️ **Modelo o endpoint no encontrado (404):** El modelo `{model}` o la URL `{base_url}` "
            "no están disponibles para tu cuenta. Prueba con `glm-4.5-flash` o `glm-4.7-flash`."
        )
    if isinstance(exc, RateLimitError):
        detail = str(exc)
        if "overloaded" in detail.lower() or "访问量过大" in detail:
            return (
                "⚠️ **Servicio temporalmente saturado (429):** El modelo gratuito tiene alta demanda en este "
                "instante. Espera unos segundos e inténtalo de nuevo."
            )
        return (
            "⚠️ **Límite de uso o saldo insuficiente (429):** Tu cuenta de GLM alcanzó el límite de "
            f"peticiones o no tiene crédito suficiente para `{model}`. Prueba con el modelo gratuito `glm-4.5-flash`."
        )
    if isinstance(exc, BadRequestError):
        return f"⚠️ **Solicitud inválida (400):** {exc.message}"
    if isinstance(exc, APIConnectionError):
        return (
            f"⚠️ **Error de conexión:** No se pudo conectar con `{base_url}`. "
            "Revisa tu conexión a internet o la URL del endpoint."
        )
    if isinstance(exc, APIStatusError):
        return f"⚠️ **Error de la API ({exc.status_code}):** {exc.message}"
    return f"⚠️ **Error inesperado al consultar GLM:** {exc}"


def stream_glm_response(
    user_message: str,
    history: list[dict[str, Any]],
    *,
    api_key_override: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    system_prompt: str | None = None,
    temperature: float = 0.7,
    enable_thinking: bool = False,
) -> Generator[str, None, None]:
    """Envía la conversación a la API de GLM y devuelve la respuesta en streaming."""
    api_key = get_effective_api_key(api_key_override)
    effective_url = (base_url or DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    effective_model = (model or DEFAULT_MODEL).strip() or DEFAULT_MODEL
    effective_system = (system_prompt or DEFAULT_SYSTEM_PROMPT).strip()

    if not api_key:
        yield (
            "⚠️ **Falta configurar la API Key de GLM.**\n\n"
            "Puedes configurarla de dos maneras:\n"
            "1. En el archivo `.env` del servidor (`GLM_API_KEY=tu_api_key`).\n"
            "2. Directamente desde el panel **Configuración API GLM** en esta misma página."
        )
        return

    messages: list[dict[str, str]] = []
    if effective_system:
        messages.append({"role": "system", "content": effective_system})

    for msg in history:
        if not isinstance(msg, dict):
            continue
        role = msg.get("role")
        if role not in ("user", "assistant"):
            continue
        text = _extract_text_content(msg.get("content", ""))
        if text:
            messages.append({"role": role, "content": text})

    messages.append({"role": "user", "content": user_message})

    client = OpenAI(api_key=api_key, base_url=effective_url, timeout=60.0)
    request_kwargs: dict[str, Any] = {
        "model": effective_model,
        "messages": messages,
        "temperature": float(temperature),
        "stream": True,
        "extra_body": {"thinking": {"type": "enabled" if enable_thinking else "disabled"}},
    }

    max_attempts = 3
    for attempt in range(1, max_attempts + 1):
        try:
            stream = client.chat.completions.create(**request_kwargs)

            accumulated = ""
            reasoning = ""
            for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                reasoning_piece = getattr(delta, "reasoning_content", None)
                content_piece = getattr(delta, "content", None)

                if reasoning_piece:
                    reasoning += reasoning_piece
                    if not accumulated:
                        yield f"💭 *Razonando...*\n\n> {reasoning[-400:].replace(chr(10), ' ')}"
                if content_piece:
                    accumulated += content_piece
                    if enable_thinking and reasoning:
                        yield f"<details><summary>💭 Ver razonamiento</summary>\n\n{reasoning}\n\n</details>\n\n{accumulated}"
                    else:
                        yield accumulated

            if not accumulated and reasoning:
                yield reasoning
            elif not accumulated:
                yield "*(El modelo no devolvió contenido de texto.)*"
            return
        except Exception as exc:  # noqa: BLE001
            if _is_transient_overload(exc) and attempt < max_attempts:
                wait_seconds = attempt * 2.0
                yield f"⏳ *GLM tiene alta demanda momentánea, reintentando automáticamente ({attempt}/{max_attempts - 1})...*"
                time.sleep(wait_seconds)
                continue
            yield _format_api_error(exc, effective_url, effective_model)
            return


def test_glm_connection(
    api_key_override: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
) -> tuple[bool, str]:
    """Realiza una prueba rápida de conexión con la API de GLM."""
    api_key = get_effective_api_key(api_key_override)
    effective_url = (base_url or DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    effective_model = (model or DEFAULT_MODEL).strip() or DEFAULT_MODEL

    if not api_key:
        return False, "⚠️ Ingresa una API Key de GLM o configúrala en el archivo `.env`."

    client = OpenAI(api_key=api_key, base_url=effective_url, timeout=25.0)
    for attempt in range(1, 3):
        try:
            resp = client.chat.completions.create(
                model=effective_model,
                messages=[{"role": "user", "content": "Responde únicamente con: OK"}],
                max_tokens=32,
                temperature=0.0,
                extra_body={"thinking": {"type": "disabled"}},
            )
            reply = (resp.choices[0].message.content or "").strip() if resp.choices else ""
            return True, f"✅ Conexión exitosa con `{effective_model}` ({effective_url}). Respuesta: `{reply or 'OK'}`"
        except Exception as exc:  # noqa: BLE001
            if _is_transient_overload(exc) and attempt < 2:
                time.sleep(2.0)
                continue
            return False, _format_api_error(exc, effective_url, effective_model)
    return False, "⚠️ No se pudo completar la prueba de conexión."
