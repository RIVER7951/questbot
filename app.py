"""QuestBot: Sitio web medieval escolar con paleta Tierra Media, animaciones 8-bit, JSON+JWT y GLM."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import gradio as gr
from dotenv import load_dotenv

from auth import (
    authenticate_user,
    load_user_chat_history,
    register_user,
    save_user_chat_history,
    verify_access_token,
)
from glm_client import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    DEFAULT_SYSTEM_PROMPT,
    PRESET_ENDPOINTS,
    PRESET_MODELS,
    get_effective_api_key,
    has_env_api_key,
    stream_glm_response,
    test_glm_connection,
)

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
ASSETS_DIR = BASE_DIR / "assets"
BOT_AVATAR = str(ASSETS_DIR / "questbot-logo.svg")
USER_AVATAR = str(ASSETS_DIR / "user-avatar.svg")

QUESTBOT_SVG_SMALL = """
<svg width="36" height="36" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg" style="flex-shrink:0;">
  <defs>
    <linearGradient id="qbShieldNav" x1="0" y1="0" x2="64" y2="64" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#3F5A3C"/>
      <stop offset="100%" stop-color="#2A3D28"/>
    </linearGradient>
    <linearGradient id="qbGoldNav" x1="8" y1="6" x2="56" y2="58" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#D4B06A"/>
      <stop offset="100%" stop-color="#8C672B"/>
    </linearGradient>
  </defs>
  <path d="M32 4L54 12V30C54 45.2 44.5 55.2 32 60C19.5 55.2 10 45.2 10 30V12L32 4Z" fill="url(#qbShieldNav)" stroke="url(#qbGoldNav)" stroke-width="3.5"/>
  <path d="M18 24C22.5 22.5 27.5 23.2 32 26C36.5 23.2 41.5 22.5 46 24V41.5C41.5 40 36.5 40.7 32 43.5C27.5 40.7 22.5 40 18 41.5V24Z" fill="#F4EEE1" stroke="#B68D40" stroke-width="2" stroke-linejoin="round"/>
  <path d="M32 26V43.5" stroke="#9A7438" stroke-width="2"/>
  <rect x="30" y="13" width="4" height="4" fill="#E3C17A"/>
  <rect x="27" y="16" width="10" height="3" fill="#D4B06A"/>
  <rect x="30" y="19" width="4" height="3" fill="#B68D40"/>
</svg>
""".strip()

PIXEL_SIDE_DECOR_HTML = """
<!-- Decoraciones 8-bit medievales fijas a los costados -->
<div class="pixel-rail pixel-rail-left" aria-hidden="true">
  <!-- Antorcha 8-bit animada -->
  <div class="pixel-sprite sprite-torch">
    <svg width="56" height="84" viewBox="0 0 16 24" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">
      <!-- Partículas / chispas pixel -->
      <rect class="px-ember-1" x="7" y="1" width="2" height="2" fill="#D4A657"/>
      <rect class="px-ember-2" x="10" y="2" width="1" height="1" fill="#C47A3A"/>
      <!-- Llama exterior (frame animado) -->
      <g class="px-flame-outer">
        <rect x="6" y="4" width="4" height="2" fill="#B96532"/>
        <rect x="5" y="6" width="6" height="3" fill="#C87B3B"/>
        <rect x="6" y="9" width="4" height="2" fill="#B96532"/>
      </g>
      <!-- Llama interior -->
      <g class="px-flame-inner">
        <rect x="7" y="5" width="2" height="2" fill="#E6C574"/>
        <rect x="6" y="7" width="4" height="2" fill="#DCAC53"/>
        <rect x="7" y="9" width="2" height="1" fill="#F0D898"/>
      </g>
      <!-- Cazoleta de hierro -->
      <rect x="4" y="11" width="8" height="2" fill="#52483E"/>
      <rect x="5" y="13" width="6" height="1" fill="#3B332C"/>
      <!-- Mango de madera -->
      <rect x="6" y="14" width="4" height="2" fill="#6E5238"/>
      <rect x="7" y="16" width="2" height="6" fill="#5B422C"/>
      <rect x="6" y="22" width="4" height="1" fill="#463322"/>
    </svg>
  </div>

  <!-- Espada y Escudo 8-bit -->
  <div class="pixel-sprite sprite-bob-slow">
    <svg width="60" height="60" viewBox="0 0 16 16" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">
      <!-- Espada detrás -->
      <rect x="12" y="1" width="2" height="2" fill="#9E978B"/>
      <rect x="11" y="3" width="2" height="2" fill="#B5AEA2"/>
      <rect x="10" y="5" width="2" height="2" fill="#9E978B"/>
      <rect x="2" y="12" width="2" height="2" fill="#7D5E34"/>
      <rect x="1" y="13" width="2" height="2" fill="#B68D40"/>
      <!-- Escudo medieval -->
      <rect x="4" y="3" width="8" height="1" fill="#9A7438"/>
      <rect x="3" y="4" width="10" height="6" fill="#3F5A3C"/>
      <rect x="4" y="10" width="8" height="2" fill="#3F5A3C"/>
      <rect x="5" y="12" width="6" height="2" fill="#2E442C"/>
      <rect x="7" y="14" width="2" height="1" fill="#9A7438"/>
      <!-- Borde dorado y cruz -->
      <rect x="3" y="4" width="1" height="6" fill="#9A7438"/>
      <rect x="12" y="4" width="1" height="6" fill="#9A7438"/>
      <rect x="7" y="5" width="2" height="7" fill="#D4B06A"/>
      <rect x="5" y="7" width="6" height="2" fill="#D4B06A"/>
    </svg>
  </div>

  <!-- Estrellas / runas 8-bit flotando -->
  <div class="pixel-sprite sprite-twinkle">
    <svg width="44" height="44" viewBox="0 0 12 12" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">
      <rect x="5" y="1" width="2" height="10" fill="#B68D40"/>
      <rect x="1" y="5" width="10" height="2" fill="#B68D40"/>
      <rect x="4" y="4" width="4" height="4" fill="#E3C17A"/>
      <rect x="5" y="5" width="2" height="2" fill="#F4EEE1"/>
    </svg>
  </div>
</div>

<div class="pixel-rail pixel-rail-right" aria-hidden="true">
  <!-- Antorcha 8-bit derecha -->
  <div class="pixel-sprite sprite-torch sprite-delay-1">
    <svg width="56" height="84" viewBox="0 0 16 24" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">
      <rect class="px-ember-2" x="5" y="1" width="2" height="2" fill="#D4A657"/>
      <rect class="px-ember-1" x="9" y="2" width="1" height="1" fill="#C47A3A"/>
      <g class="px-flame-outer">
        <rect x="6" y="4" width="4" height="2" fill="#B96532"/>
        <rect x="5" y="6" width="6" height="3" fill="#C87B3B"/>
        <rect x="6" y="9" width="4" height="2" fill="#B96532"/>
      </g>
      <g class="px-flame-inner">
        <rect x="7" y="5" width="2" height="2" fill="#E6C574"/>
        <rect x="6" y="7" width="4" height="2" fill="#DCAC53"/>
        <rect x="7" y="9" width="2" height="1" fill="#F0D898"/>
      </g>
      <rect x="4" y="11" width="8" height="2" fill="#52483E"/>
      <rect x="5" y="13" width="6" height="1" fill="#3B332C"/>
      <rect x="6" y="14" width="4" height="2" fill="#6E5238"/>
      <rect x="7" y="16" width="2" height="6" fill="#5B422C"/>
      <rect x="6" y="22" width="4" height="1" fill="#463322"/>
    </svg>
  </div>

  <!-- Pergamino / Grimorio 8-bit flotante -->
  <div class="pixel-sprite sprite-bob-alt">
    <svg width="60" height="60" viewBox="0 0 16 16" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">
      <!-- Rodillos de madera -->
      <rect x="2" y="2" width="12" height="2" fill="#7D5E34"/>
      <rect x="1" y="2" width="1" height="2" fill="#B68D40"/>
      <rect x="14" y="2" width="1" height="2" fill="#B68D40"/>
      <!-- Pergamino -->
      <rect x="3" y="4" width="10" height="8" fill="#EFE5CF"/>
      <rect x="3" y="4" width="1" height="8" fill="#CBB894"/>
      <rect x="12" y="4" width="1" height="8" fill="#CBB894"/>
      <!-- Líneas de escritura rúnica -->
      <rect x="5" y="6" width="6" height="1" fill="#6B5B45"/>
      <rect x="5" y="8" width="5" height="1" fill="#6B5B45"/>
      <rect x="5" y="10" width="4" height="1" fill="#8C672B"/>
      <!-- Sello de lacre -->
      <rect x="10" y="9" width="2" height="2" fill="#8C3B34"/>
      <!-- Rodillo inferior -->
      <rect x="2" y="12" width="12" height="2" fill="#7D5E34"/>
      <rect x="1" y="12" width="1" height="2" fill="#B68D40"/>
      <rect x="14" y="12" width="1" height="2" fill="#B68D40"/>
    </svg>
  </div>

  <!-- Búho sabio 8-bit -->
  <div class="pixel-sprite sprite-owl">
    <svg width="56" height="56" viewBox="0 0 16 16" shape-rendering="crispEdges" xmlns="http://www.w3.org/2000/svg">
      <!-- Orejas / plumas -->
      <rect x="4" y="2" width="2" height="2" fill="#6B5640"/>
      <rect x="10" y="2" width="2" height="2" fill="#6B5640"/>
      <!-- Cabeza y cuerpo -->
      <rect x="4" y="4" width="8" height="4" fill="#836A4E"/>
      <rect x="3" y="8" width="10" height="5" fill="#6B5640"/>
      <rect x="5" y="8" width="6" height="5" fill="#D5C5A6"/>
      <rect x="6" y="9" width="1" height="1" fill="#836A4E"/>
      <rect x="9" y="9" width="1" height="1" fill="#836A4E"/>
      <rect x="7" y="11" width="2" height="1" fill="#836A4E"/>
      <!-- Ojos -->
      <rect x="5" y="5" width="2" height="2" fill="#F4EEE1"/>
      <rect x="9" y="5" width="2" height="2" fill="#F4EEE1"/>
      <rect class="px-owl-pupil" x="6" y="5" width="1" height="2" fill="#2C241B"/>
      <rect class="px-owl-pupil" x="9" y="5" width="1" height="2" fill="#2C241B"/>
      <!-- Pico y patitas -->
      <rect x="7" y="7" width="2" height="1" fill="#C99B44"/>
      <rect x="5" y="13" width="2" height="1" fill="#B68D40"/>
      <rect x="9" y="13" width="2" height="1" fill="#B68D40"/>
    </svg>
  </div>
</div>
"""

STARTER_EXAMPLES = [
    {
        "display_text": "📐 Ecuaciones cuadráticas paso a paso",
        "text": "Explícame paso a paso cómo resolver ecuaciones cuadráticas con un ejemplo fácil",
    },
    {
        "display_text": "🧬 Fotosíntesis explicada para examen",
        "text": "¿Cómo funciona la fotosíntesis? Resúmelo de forma clara para estudiar para un examen",
    },
    {
        "display_text": "💻 ¿Qué es un sistema inteligente?",
        "text": "¿Qué es un sistema inteligente para la toma de decisiones y qué ejemplos existen?",
    },
    {
        "display_text": "🏛️ Resumen de la Revolución Industrial",
        "text": "Resúmeme las causas y consecuencias principales de la Revolución Industrial en 5 puntos",
    },
]

HEAD_HTML = """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Cinzel:wght@600;700;800&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<script>
(function () {
  function enforceLightTheme() {
    document.documentElement.classList.remove('dark');
    if (document.body) {
      document.body.classList.remove('dark');
    }
  }
  enforceLightTheme();
  document.addEventListener('DOMContentLoaded', function () {
    enforceLightTheme();
    const observer = new MutationObserver(enforceLightTheme);
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
    if (document.body) {
      observer.observe(document.body, { attributes: true, attributeFilter: ['class'] });
    }
  });
})();
</script>
"""

CUSTOM_CSS = """
:root {
    color-scheme: light !important;
    --font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
    --font-medieval: 'Cinzel', Georgia, 'Times New Roman', serif;
    --me-canvas: #e5dcc9;
    --me-canvas-edge: #d7ccb4;
    --me-parchment: #f4eee1;
    --me-parchment-soft: #ede5d4;
    --me-border: #bfa987;
    --me-border-soft: #d2c2a6;
    --me-ink: #2c241b;
    --me-ink-muted: #5e503f;
    --me-ink-faint: #7d6d58;
    --me-moss: #3f5a3c;
    --me-moss-hover: #334a31;
    --me-moss-soft: #e3eadf;
    --me-gold: #9a7438;
    --me-gold-soft: #efe4cc;
    --me-crimson: #823630;
}

body, .gradio-container {
    background: radial-gradient(circle at top center, var(--me-canvas) 0%, var(--me-canvas-edge) 100%) !important;
    color: var(--me-ink) !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}

.gradio-container {
    max-width: 100% !important;
    padding: 0 !important;
    margin: 0 !important;
    min-height: 100vh !important;
    position: relative !important;
}

footer, .built-with, .show-api {
    display: none !important;
}

/* ── ANIMACIONES 8-BIT MEDIEVALES A LOS LADOS ────────────────────────────── */
.pixel-rail {
    position: fixed;
    top: 86px;
    bottom: 32px;
    width: 88px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: space-around;
    pointer-events: none;
    z-index: 15;
    opacity: 0.9;
}

.pixel-rail-left {
    left: 22px;
}

.pixel-rail-right {
    right: 22px;
}

.pixel-sprite {
    image-rendering: pixelated;
    filter: drop-shadow(0 6px 10px rgba(44, 36, 27, 0.16));
}

.px-flame-outer {
    transform-origin: 8px 11px;
    animation: pxFlameFlicker 0.65s steps(2, end) infinite;
}

.px-flame-inner {
    transform-origin: 8px 10px;
    animation: pxFlameCore 0.45s steps(2, end) infinite;
}

.px-ember-1 {
    animation: pxEmberRise 1.6s steps(4, end) infinite;
}

.px-ember-2 {
    animation: pxEmberRise 2.1s steps(4, end) infinite 0.5s;
}

.sprite-delay-1 .px-flame-outer {
    animation-delay: 0.25s;
}

.sprite-bob-slow {
    animation: pxBob 2.4s steps(4, end) infinite;
}

.sprite-bob-alt {
    animation: pxBob 2.8s steps(4, end) infinite 0.7s;
}

.sprite-twinkle {
    animation: pxTwinkle 1.8s steps(3, end) infinite;
}

.sprite-owl {
    animation: pxBob 3.2s steps(4, end) infinite 0.3s;
}

.px-owl-pupil {
    animation: pxBlink 4.2s steps(1, end) infinite;
}

@keyframes pxFlameFlicker {
    0%   { transform: translateY(0px) scaleY(1); }
    50%  { transform: translateY(-1px) scaleY(1.08); }
    100% { transform: translateY(0px) scaleY(0.96); }
}

@keyframes pxFlameCore {
    0%   { opacity: 1; transform: translateX(0px); }
    50%  { opacity: 0.85; transform: translateX(0.5px); }
    100% { opacity: 1; transform: translateX(-0.5px); }
}

@keyframes pxEmberRise {
    0%   { opacity: 0; transform: translateY(4px); }
    35%  { opacity: 0.95; transform: translateY(1px); }
    75%  { opacity: 0.7; transform: translateY(-2px); }
    100% { opacity: 0; transform: translateY(-4px); }
}

@keyframes pxBob {
    0%   { transform: translateY(0px); }
    50%  { transform: translateY(-7px); }
    100% { transform: translateY(0px); }
}

@keyframes pxTwinkle {
    0%   { opacity: 0.45; transform: scale(0.92); }
    50%  { opacity: 1; transform: scale(1.08); }
    100% { opacity: 0.45; transform: scale(0.92); }
}

@keyframes pxBlink {
    0%, 92%, 100% { opacity: 1; }
    94%, 97%      { opacity: 0.1; }
}

/* Ocultar rieles pixelados en pantallas angostas para no tapar el contenido */
@media (max-width: 1180px) {
    .pixel-rail {
        display: none !important;
    }
}

/* ── LANDING / AUTH PAGE (ESTILO PERGAMINO TIERRA MEDIA) ─────────────────── */
#landing-wrapper {
    max-width: 1020px;
    margin: 0 auto;
    padding: 46px 28px 32px 28px;
    min-height: 100vh;
    justify-content: center;
    position: relative;
    z-index: 20;
}

#landing-grid {
    align-items: center !important;
    gap: 44px !important;
}

.hero-brand-row {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 20px;
}

.hero-brand-name {
    font-family: var(--font-medieval);
    font-size: 1.6rem;
    font-weight: 800;
    color: var(--me-ink);
    letter-spacing: 0.04em;
}

.hero-badge {
    font-size: 0.74rem;
    font-weight: 600;
    color: #6b4f21;
    background: var(--me-gold-soft);
    border: 1px solid #cbb180;
    padding: 4px 11px;
    border-radius: 999px;
    letter-spacing: 0.02em;
}

.hero-title {
    font-family: var(--font-medieval);
    font-size: clamp(1.85rem, 3.1vw, 2.55rem);
    font-weight: 700;
    line-height: 1.22;
    letter-spacing: 0.01em;
    color: var(--me-ink);
    margin: 0 0 16px 0;
}

.hero-title span {
    color: var(--me-moss);
}

.hero-subtitle {
    font-size: 1.0rem;
    line-height: 1.65;
    color: var(--me-ink-muted);
    margin: 0 0 26px 0;
    max-width: 490px;
}

.hero-features {
    display: flex;
    flex-direction: column;
    gap: 14px;
    margin-bottom: 24px;
}

.hero-feature {
    display: flex;
    align-items: flex-start;
    gap: 12px;
}

.hero-feature-icon {
    width: 36px;
    height: 36px;
    border-radius: 10px;
    background: var(--me-parchment);
    border: 1px solid var(--me-border);
    box-shadow: 0 2px 6px rgba(44, 36, 27, 0.08);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1rem;
    flex-shrink: 0;
}

.hero-feature-text strong {
    display: block;
    font-size: 0.93rem;
    color: var(--me-ink);
    font-weight: 600;
    margin-bottom: 2px;
}

.hero-feature-text span {
    font-size: 0.86rem;
    color: var(--me-ink-muted);
    line-height: 1.45;
}

.subject-strip {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}

.subject-tag {
    font-size: 0.79rem;
    font-weight: 500;
    color: var(--me-ink-muted);
    background: var(--me-parchment);
    border: 1px solid var(--me-border-soft);
    padding: 5px 12px;
    border-radius: 999px;
}

#auth-card {
    background: var(--me-parchment) !important;
    border: 1.5px solid var(--me-border) !important;
    border-radius: 18px !important;
    padding: 28px 30px !important;
    box-shadow: 0 18px 44px -10px rgba(44, 36, 27, 0.16), inset 0 1px 0 rgba(255, 252, 245, 0.7) !important;
}

#auth-card .tab-nav {
    border-bottom: 1px solid var(--me-border-soft) !important;
    margin-bottom: 14px !important;
}

#auth-card .tab-nav button {
    color: var(--me-ink-muted) !important;
    font-weight: 600 !important;
    border-bottom: 2px solid transparent !important;
}

#auth-card .tab-nav button.selected {
    color: var(--me-moss) !important;
    border-bottom-color: var(--me-moss) !important;
}

#auth-card .block {
    background: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

#auth-card input,
#auth-card textarea {
    background: #faf6ec !important;
    border: 1px solid var(--me-border) !important;
    color: var(--me-ink) !important;
    border-radius: 10px !important;
}

#auth-card input:focus,
#auth-card textarea:focus {
    border-color: var(--me-moss) !important;
    box-shadow: 0 0 0 3px rgba(63, 90, 60, 0.14) !important;
    outline: none !important;
}

#auth-card label > span,
#auth-card span[data-testid="block-info"] {
    background: transparent !important;
    color: var(--me-ink) !important;
    border: none !important;
    font-weight: 600 !important;
    padding-left: 2px !important;
}

#auth-card button.primary {
    background: linear-gradient(180deg, #4b6948 0%, #385035 100%) !important;
    color: #f7f2e7 !important;
    border: 1px solid #2c402a !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    padding: 11px 18px !important;
    box-shadow: 0 5px 14px rgba(44, 64, 42, 0.25) !important;
}

#auth-card button.primary:hover {
    filter: brightness(1.06);
}

.site-footer-note {
    text-align: center;
    font-size: 0.79rem;
    color: var(--me-ink-faint);
    margin-top: 34px;
    letter-spacing: 0.02em;
}

/* ── MAIN CHAT APPLICATION ───────────────────────────────────────────────── */
#app-shell {
    min-height: 100vh;
    background: transparent !important;
    gap: 0 !important;
    position: relative;
    z-index: 20;
}

#web-navbar {
    background: rgba(244, 238, 225, 0.94) !important;
    backdrop-filter: blur(10px);
    border-bottom: 1.5px solid var(--me-border) !important;
    padding: 11px 28px !important;
    align-items: center !important;
    position: sticky;
    top: 0;
    z-index: 40;
    box-shadow: 0 4px 16px rgba(44, 36, 27, 0.06);
}

.nav-brand {
    display: flex;
    align-items: center;
    gap: 11px;
}

.nav-brand-title {
    font-family: var(--font-medieval);
    font-size: 1.25rem;
    font-weight: 800;
    color: var(--me-ink);
    letter-spacing: 0.04em;
    line-height: 1.1;
}

.nav-status {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    font-size: 0.73rem;
    font-weight: 600;
    color: #2f4d2d;
    background: var(--me-moss-soft);
    border: 1px solid #b5c7b0;
    padding: 2px 10px;
    border-radius: 999px;
    margin-left: 4px;
}

.nav-status-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #4f7d49;
    display: inline-block;
}

#nav-actions {
    display: flex !important;
    flex-wrap: nowrap !important;
    justify-content: flex-end !important;
    align-items: center !important;
    gap: 8px !important;
}

#nav-actions button {
    flex: 0 0 auto !important;
    width: auto !important;
    border-radius: 10px !important;
    font-weight: 500 !important;
    font-size: 0.84rem !important;
    padding: 7px 14px !important;
}

#new-chat-btn {
    background: var(--me-moss-soft) !important;
    color: #2f4d2d !important;
    border: 1px solid #adbfa8 !important;
}

#new-chat-btn:hover {
    background: #d6e2d1 !important;
}

#account-btn {
    background: #faf6ec !important;
    color: var(--me-ink) !important;
    border: 1px solid var(--me-border) !important;
}

#account-btn:hover {
    background: var(--me-gold-soft) !important;
}

#logout-btn {
    background: #f9efed !important;
    color: var(--me-crimson) !important;
    border: 1px solid #d7b2ad !important;
}

#logout-btn:hover {
    background: #f3e0dc !important;
}

#chat-main-container {
    max-width: 840px;
    width: 100%;
    margin: 0 auto;
    padding: 18px 20px 22px 20px;
}

#account-panel {
    background: var(--me-parchment) !important;
    border: 1.5px solid var(--me-border) !important;
    border-radius: 16px !important;
    padding: 18px 22px !important;
    margin-bottom: 16px !important;
    box-shadow: 0 10px 28px rgba(44, 36, 27, 0.10) !important;
}

#chatbot-box {
    background: var(--me-parchment) !important;
    border: 1.5px solid var(--me-border) !important;
    border-radius: 18px !important;
    box-shadow: 0 10px 30px rgba(44, 36, 27, 0.08), inset 0 1px 0 rgba(255, 252, 245, 0.7) !important;
    padding: 10px !important;
}

#chatbot-box .message.user {
    background: #e1e8dc !important;
    border: 1px solid #bccab6 !important;
    color: var(--me-ink) !important;
}

#chatbot-box .message.bot {
    background: #fbf8f1 !important;
    border: 1px solid var(--me-border-soft) !important;
    color: var(--me-ink) !important;
}

#chatbot-box .placeholder,
#chatbot-box .placeholder-content {
    text-align: center !important;
    padding: 12px 28px 0 28px !important;
    margin: 0 auto !important;
    max-width: 600px !important;
}

#chatbot-box .placeholder h2 {
    font-family: var(--font-medieval) !important;
    font-size: 1.58rem !important;
    font-weight: 700 !important;
    color: var(--me-ink) !important;
    letter-spacing: 0.02em !important;
    margin-bottom: 8px !important;
}

#chatbot-box .placeholder p {
    color: var(--me-ink-muted) !important;
    font-size: 0.95rem !important;
    line-height: 1.55 !important;
}

/* Cuadrícula simétrica 2x2 para sugerencias */
#chatbot-box .examples-content,
#chatbot-box .example-container,
#chatbot-box [class*="examples"] > div {
    display: grid !important;
    grid-template-columns: repeat(2, minmax(0, 1fr)) !important;
    gap: 10px !important;
    max-width: 650px !important;
    margin: 14px auto 8px auto !important;
    padding: 0 16px !important;
}

#chatbot-box button.example {
    background: #fbf7ee !important;
    border: 1px solid var(--me-border-soft) !important;
    border-radius: 12px !important;
    padding: 12px 14px !important;
    text-align: left !important;
    font-size: 0.87rem !important;
    font-weight: 500 !important;
    color: var(--me-ink) !important;
    transition: all 0.16s ease !important;
    box-shadow: 0 2px 6px rgba(44, 36, 27, 0.04) !important;
}

#chatbot-box button.example:hover {
    background: var(--me-gold-soft) !important;
    border-color: var(--me-gold) !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 14px rgba(154, 116, 56, 0.14) !important;
}

#composer-row {
    margin-top: 14px !important;
    padding: 8px 10px 8px 16px !important;
    border-radius: 16px !important;
    border: 1.5px solid var(--me-border) !important;
    background: #faf6ec !important;
    box-shadow: 0 8px 22px rgba(44, 36, 27, 0.07) !important;
    align-items: center !important;
    gap: 10px !important;
    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}

#composer-row:focus-within {
    border-color: var(--me-moss) !important;
    box-shadow: 0 0 0 3px rgba(63, 90, 60, 0.16), 0 8px 22px rgba(44, 36, 27, 0.08) !important;
}

#composer-row textarea,
#composer-row textarea:focus,
#composer-row textarea:focus-visible,
#composer-row .block,
#composer-row label {
    border: none !important;
    box-shadow: none !important;
    outline: none !important;
    background: transparent !important;
}

#composer-row textarea {
    font-size: 0.95rem !important;
    color: var(--me-ink) !important;
    padding: 6px 0 !important;
}

#send-btn {
    background: linear-gradient(180deg, #4b6948 0%, #385035 100%) !important;
    color: #f7f2e7 !important;
    border: 1px solid #2c402a !important;
    border-radius: 11px !important;
    font-weight: 600 !important;
    font-size: 0.9rem !important;
    padding: 10px 18px !important;
    box-shadow: 0 4px 12px rgba(44, 64, 42, 0.25) !important;
}

#send-btn:hover {
    filter: brightness(1.07);
}

.chat-disclaimer {
    text-align: center;
    font-size: 0.77rem;
    color: var(--me-ink-faint);
    margin-top: 10px;
}

.status-msg p {
    margin: 0.25rem 0;
}

@media (max-width: 760px) {
    #landing-wrapper {
        padding: 24px 16px;
    }
    #web-navbar {
        padding: 10px 14px !important;
    }
    #chatbot-box .examples-content,
    #chatbot-box .example-container,
    #chatbot-box [class*="examples"] > div {
        grid-template-columns: 1fr !important;
    }
}
"""


def _default_endpoint_label() -> str:
    for label, url in PRESET_ENDPOINTS.items():
        if url.rstrip("/") == DEFAULT_BASE_URL.rstrip("/"):
            return label
    return next(iter(PRESET_ENDPOINTS.keys()))


def _format_api_status(override_key: str | None) -> str:
    if override_key and override_key.strip():
        masked = f"...{override_key.strip()[-4:]}" if len(override_key.strip()) >= 4 else "****"
        return f"🔑 **API Key activa:** personalizada (`{masked}`)"
    if has_env_api_key():
        key = get_effective_api_key()
        masked = f"...{key[-4:]}" if len(key) >= 4 else "****"
        return f"🔒 **Conexión activa:** configurada en el servidor (`{masked}`)"
    return "⚠️ **Sin API Key:** agrega `GLM_API_KEY` en `.env` o ingrésala abajo."


def _format_account_button_label(payload: dict[str, Any]) -> str:
    name = str(payload.get("name") or payload.get("sub") or "Mi cuenta").strip()
    first = name.split()[0] if name else "Mi cuenta"
    return f"🛡️ {first}"


def _format_profile_summary(token: str, payload: dict[str, Any]) -> str:
    exp_ts = payload.get("exp")
    if isinstance(exp_ts, (int, float)):
        exp_dt = datetime.fromtimestamp(exp_ts, tz=timezone.utc).astimezone()
        exp_str = exp_dt.strftime("%Y-%m-%d %H:%M")
    else:
        exp_str = "Activa"
    preview = f"{token[:18]}...{token[-10:]}" if len(token) > 32 else token
    return (
        f"**{payload.get('name') or payload.get('sub', '')}** (`@{payload.get('sub', '')}`) · "
        f"{payload.get('email', '')}\n\n"
        f"🔐 Sesión protegida con JWT (`{preview}`) · Válida hasta `{exp_str}`"
    )


def _restore_session(jwt_token: str | None, api_key_override: str):
    valid, result = verify_access_token(jwt_token)
    if valid and isinstance(result, dict):
        username = str(result.get("sub", ""))
        history = load_user_chat_history(username)
        return (
            gr.update(visible=False),  # auth_view
            gr.update(visible=True),  # chat_view
            False,  # account_open_state
            gr.update(visible=False),  # account_panel
            gr.update(value=_format_account_button_label(result)),  # account_btn
            _format_profile_summary(jwt_token or "", result),
            _format_api_status(api_key_override),
            history,
            "",
        )
    return (
        gr.update(visible=True),
        gr.update(visible=False),
        False,
        gr.update(visible=False),
        gr.update(value="🛡️ Mi cuenta"),
        "",
        _format_api_status(api_key_override),
        [],
        "",
    )


def _handle_login(identifier: str, password: str, api_key_override: str):
    ok, message, token, _ = authenticate_user(identifier, password)
    if not ok or not token:
        return (
            "",
            gr.update(visible=True),
            gr.update(visible=False),
            False,
            gr.update(visible=False),
            f"❌ {message}",
            gr.update(value="🛡️ Mi cuenta"),
            "",
            _format_api_status(api_key_override),
            [],
            gr.update(value=""),
        )

    _, payload = verify_access_token(token)
    payload_dict = payload if isinstance(payload, dict) else {}
    username = str(payload_dict.get("sub", ""))
    history = load_user_chat_history(username)
    return (
        token,
        gr.update(visible=False),
        gr.update(visible=True),
        False,
        gr.update(visible=False),
        "",
        gr.update(value=_format_account_button_label(payload_dict)),
        _format_profile_summary(token, payload_dict),
        _format_api_status(api_key_override),
        history,
        gr.update(value=""),
    )


def _handle_register(
    full_name: str,
    username: str,
    email: str,
    password: str,
    confirm_password: str,
    api_key_override: str,
):
    ok, message, token, _ = register_user(username, email, password, confirm_password, full_name)
    if not ok or not token:
        return (
            "",
            gr.update(visible=True),
            gr.update(visible=False),
            False,
            gr.update(visible=False),
            f"❌ {message}",
            gr.update(value="🛡️ Mi cuenta"),
            "",
            _format_api_status(api_key_override),
            [],
            gr.update(),
            gr.update(),
        )

    _, payload = verify_access_token(token)
    payload_dict = payload if isinstance(payload, dict) else {}
    return (
        token,
        gr.update(visible=False),
        gr.update(visible=True),
        False,
        gr.update(visible=False),
        "",
        gr.update(value=_format_account_button_label(payload_dict)),
        _format_profile_summary(token, payload_dict),
        _format_api_status(api_key_override),
        [],
        gr.update(value=""),
        gr.update(value=""),
    )


def _handle_logout():
    return (
        "",  # jwt_state
        gr.update(visible=True),  # auth_view
        gr.update(visible=False),  # chat_view
        gr.update(selected="login_tab"),  # auth_tabs
        False,  # account_open_state
        gr.update(visible=False),  # account_panel
        "ℹ️ Has cerrado sesión correctamente.",  # auth_feedback
        gr.update(value="🛡️ Mi cuenta"),  # account_btn
        "",  # profile_summary_md
        [],  # chatbot
        "",  # msg_input
        "",  # reg_name
        "",  # reg_username
        "",  # reg_email
    )


def _toggle_account_panel(is_open: bool):
    new_state = not bool(is_open)
    return new_state, gr.update(visible=new_state)


def _close_account_panel():
    return False, gr.update(visible=False)


def _handle_clear_chat(jwt_token: str | None):
    valid, payload = verify_access_token(jwt_token)
    if valid and isinstance(payload, dict):
        save_user_chat_history(str(payload.get("sub", "")), [])
    return []


def _handle_endpoint_preset(preset_label: str) -> str:
    return PRESET_ENDPOINTS.get(preset_label, DEFAULT_BASE_URL)


def _handle_api_key_change(api_key_override: str) -> str:
    return _format_api_status(api_key_override)


def _handle_test_connection(api_key_override: str, base_url: str, model: str) -> str:
    _, msg = test_glm_connection(api_key_override=api_key_override, base_url=base_url, model=model)
    return msg


def _handle_send_message(
    user_message: str,
    history: list[dict[str, Any]] | None,
    jwt_token: str | None,
    api_key_override: str,
    base_url: str,
    model: str,
    system_prompt: str,
    temperature: float,
    enable_thinking: bool,
):
    valid, payload = verify_access_token(jwt_token)
    if not valid or not isinstance(payload, dict):
        yield (
            history or [],
            gr.update(),
            gr.update(visible=True),
            gr.update(visible=False),
            f"⚠️ {payload}",
            "",
        )
        return

    text = (user_message or "").strip()
    if not text:
        yield (
            history or [],
            gr.update(value=""),
            gr.update(visible=False),
            gr.update(visible=True),
            "",
            jwt_token or "",
        )
        return

    username = str(payload.get("sub", ""))
    prior_history = list(history or [])
    updated_history = prior_history + [
        {"role": "user", "content": text},
        {"role": "assistant", "content": "⏳ Consultando los pergaminos..."},
    ]
    yield (
        updated_history,
        gr.update(value=""),
        gr.update(visible=False),
        gr.update(visible=True),
        "",
        jwt_token or "",
    )

    final_reply = ""
    for partial in stream_glm_response(
        text,
        prior_history,
        api_key_override=api_key_override,
        base_url=base_url,
        model=model,
        system_prompt=system_prompt,
        temperature=temperature,
        enable_thinking=enable_thinking,
    ):
        final_reply = partial
        updated_history[-1] = {"role": "assistant", "content": partial}
        yield (
            updated_history,
            gr.update(),
            gr.update(visible=False),
            gr.update(visible=True),
            "",
            jwt_token or "",
        )

    if final_reply:
        save_user_chat_history(username, updated_history)


def _handle_example_select(
    evt: gr.SelectData,
    history: list[dict[str, Any]] | None,
    jwt_token: str | None,
    api_key_override: str,
    base_url: str,
    model: str,
    system_prompt: str,
    temperature: float,
    enable_thinking: bool,
):
    selected = evt.value
    text = selected.get("text", "") if isinstance(selected, dict) else str(selected or "")
    yield from _handle_send_message(
        text,
        history,
        jwt_token,
        api_key_override,
        base_url,
        model,
        system_prompt,
        temperature,
        enable_thinking,
    )


def build_app() -> gr.Blocks:
    with gr.Blocks(title="QuestBot — Sabiduría Escolar") as demo:
        jwt_state = gr.BrowserState(default_value="", storage_key="questbot_jwt_v2")
        account_open_state = gr.State(False)

        # Decoraciones 8-bit medievales fijas en los costados
        gr.HTML(PIXEL_SIDE_DECOR_HTML)

        # ── PÁGINA DE INICIO / ACCESO (ESTILO MEDIEVAL TIERRA MEDIA) ──────────
        with gr.Column(visible=True, elem_id="landing-wrapper") as auth_view:
            with gr.Row(elem_id="landing-grid"):
                with gr.Column(scale=6, min_width=320):
                    gr.HTML(
                        f"""
                        <div>
                            <div class="hero-brand-row">
                                {QUESTBOT_SVG_SMALL}
                                <span class="hero-brand-name">QuestBot</span>
                                <span class="hero-badge">Oráculo Escolar · IA</span>
                            </div>
                            <h1 class="hero-title">
                                Explora el saber y resuelve cada duda <span>en tu aventura.</span>
                            </h1>
                            <p class="hero-subtitle">
                                Tu compañero de estudio para preguntar sobre cualquier tema:
                                matemáticas, ciencias, tecnología, historia, redacción y preparación de exámenes.
                            </p>
                            <div class="hero-features">
                                <div class="hero-feature">
                                    <div class="hero-feature-icon">📜</div>
                                    <div class="hero-feature-text">
                                        <strong>Explicaciones claras paso a paso</strong>
                                        <span>Respuestas bien ordenadas y fáciles de comprender al instante.</span>
                                    </div>
                                </div>
                                <div class="hero-feature">
                                    <div class="hero-feature-icon">🧭</div>
                                    <div class="hero-feature-text">
                                        <strong>Pregunta todo lo que quieras saber</strong>
                                        <span>Resúmenes, ejercicios, conceptos complejos y apoyo para tus proyectos.</span>
                                    </div>
                                </div>
                                <div class="hero-feature">
                                    <div class="hero-feature-icon">🗝️</div>
                                    <div class="hero-feature-text">
                                        <strong>Tu bitácora personal segura</strong>
                                        <span>Inicia sesión y conserva tu historial de consultas siempre a mano.</span>
                                    </div>
                                </div>
                            </div>
                            <div class="subject-strip">
                                <span class="subject-tag">📐 Matemáticas</span>
                                <span class="subject-tag">🔬 Ciencias</span>
                                <span class="subject-tag">💻 Programación</span>
                                <span class="subject-tag">🏛️ Historia</span>
                                <span class="subject-tag">✍️ Redacción</span>
                            </div>
                        </div>
                        """
                    )

                with gr.Column(scale=5, min_width=340, elem_id="auth-card"):
                    auth_feedback = gr.Markdown("", elem_classes=["status-msg"])
                    with gr.Tabs(selected="login_tab") as auth_tabs:
                        with gr.Tab("Iniciar sesión", id="login_tab"):
                            login_identifier = gr.Textbox(
                                label="Usuario o correo electrónico",
                                placeholder="ej. ana_garcia o ana@escuela.edu",
                            )
                            login_password = gr.Textbox(
                                label="Contraseña",
                                type="password",
                                placeholder="Ingresa tu contraseña",
                            )
                            login_btn = gr.Button("Entrar al portal", variant="primary", size="lg")

                        with gr.Tab("Crear cuenta", id="register_tab"):
                            reg_name = gr.Textbox(
                                label="Nombre completo",
                                placeholder="ej. Ana García",
                            )
                            reg_username = gr.Textbox(
                                label="Nombre de usuario",
                                placeholder="ej. ana_garcia",
                            )
                            reg_email = gr.Textbox(
                                label="Correo electrónico",
                                placeholder="ej. ana@escuela.edu",
                            )
                            reg_password = gr.Textbox(
                                label="Contraseña",
                                type="password",
                                placeholder="Mínimo 6 caracteres",
                            )
                            reg_confirm = gr.Textbox(
                                label="Confirmar contraseña",
                                type="password",
                                placeholder="Repite tu contraseña",
                            )
                            reg_btn = gr.Button("Crear cuenta gratis", variant="primary", size="lg")

            gr.HTML('<div class="site-footer-note">QuestBot © 2026 · Crónica Inteligente de Consultas Escolares</div>')

        # ── APLICACIÓN PRINCIPAL DEL CHAT (ESTILO PERGAMINO TIERRA MEDIA) ─────
        with gr.Column(visible=False, elem_id="app-shell") as chat_view:
            with gr.Row(elem_id="web-navbar"):
                with gr.Column(scale=5, min_width=220):
                    gr.HTML(
                        f"""
                        <div class="nav-brand">
                            {QUESTBOT_SVG_SMALL}
                            <span class="nav-brand-title">QuestBot</span>
                            <span class="nav-status"><span class="nav-status-dot"></span>En línea</span>
                        </div>
                        """
                    )
                with gr.Row(scale=5, elem_id="nav-actions"):
                    clear_btn = gr.Button("＋ Nuevo chat", size="sm", elem_id="new-chat-btn")
                    account_btn = gr.Button("🛡️ Mi cuenta", size="sm", elem_id="account-btn")
                    logout_btn = gr.Button("Cerrar sesión", size="sm", elem_id="logout-btn")

            with gr.Column(elem_id="chat-main-container"):
                with gr.Column(visible=False, elem_id="account-panel") as account_panel:
                    with gr.Row():
                        gr.Markdown("#### 🛡️ Mi cuenta")
                        close_account_btn = gr.Button("✕ Cerrar", variant="secondary", size="sm", scale=0)
                    profile_summary_md = gr.Markdown("", elem_classes=["status-msg"])

                    with gr.Accordion("Opciones avanzadas del asistente", open=False):
                        api_status_md = gr.Markdown(_format_api_status(None), elem_classes=["status-msg"])
                        with gr.Row():
                            thinking_checkbox = gr.Checkbox(
                                label="Modo razonamiento profundo (Thinking)",
                                value=False,
                                info="Analiza más a fondo antes de responder.",
                            )
                            temperature_slider = gr.Slider(
                                label="Creatividad",
                                minimum=0.0,
                                maximum=1.5,
                                step=0.1,
                                value=0.7,
                            )
                        with gr.Row():
                            api_key_input = gr.Textbox(
                                label="API Key de GLM (opcional, sobrescribe .env)",
                                type="password",
                                placeholder="Deja vacío para usar la clave del servidor",
                            )
                            model_dropdown = gr.Dropdown(
                                label="Modelo GLM",
                                choices=PRESET_MODELS if DEFAULT_MODEL in PRESET_MODELS else [DEFAULT_MODEL, *PRESET_MODELS],
                                value=DEFAULT_MODEL,
                                allow_custom_value=True,
                            )
                        with gr.Row():
                            endpoint_preset = gr.Dropdown(
                                label="Servidor GLM",
                                choices=list(PRESET_ENDPOINTS.keys()),
                                value=_default_endpoint_label(),
                            )
                            base_url_input = gr.Textbox(
                                label="Base URL",
                                value=DEFAULT_BASE_URL,
                            )
                        system_prompt_input = gr.Textbox(
                            label="Personalidad del asistente",
                            value=DEFAULT_SYSTEM_PROMPT,
                            lines=2,
                        )
                        with gr.Row():
                            test_conn_btn = gr.Button("Probar conexión", variant="secondary", size="sm", scale=0)
                            test_conn_output = gr.Markdown("", elem_classes=["status-msg"])

                chatbot = gr.Chatbot(
                    show_label=False,
                    elem_id="chatbot-box",
                    height="67vh",
                    min_height=460,
                    layout="bubble",
                    avatar_images=(USER_AVATAR, BOT_AVATAR),
                    buttons=["copy"],
                    examples=STARTER_EXAMPLES,
                    placeholder=(
                        "## ¿Qué saber buscas hoy?\n"
                        "Pregúntale a QuestBot sobre cualquier materia, tarea o misterio que desees resolver."
                    ),
                )

                with gr.Row(elem_id="composer-row"):
                    msg_input = gr.Textbox(
                        placeholder="Escribe tu consulta para QuestBot...",
                        show_label=False,
                        scale=9,
                        container=False,
                        autofocus=True,
                    )
                    send_btn = gr.Button("Enviar ↑", variant="primary", scale=1, min_width=106, elem_id="send-btn")

                gr.HTML(
                    '<div class="chat-disclaimer">'
                    "QuestBot puede cometer errores. Verifica los datos importantes para tus tareas y exámenes."
                    "</div>"
                )

        # ── EVENTOS ───────────────────────────────────────────────────────────
        demo.load(
            fn=_restore_session,
            inputs=[jwt_state, api_key_input],
            outputs=[
                auth_view,
                chat_view,
                account_open_state,
                account_panel,
                account_btn,
                profile_summary_md,
                api_status_md,
                chatbot,
                auth_feedback,
            ],
        )

        login_outputs = [
            jwt_state,
            auth_view,
            chat_view,
            account_open_state,
            account_panel,
            auth_feedback,
            account_btn,
            profile_summary_md,
            api_status_md,
            chatbot,
            login_password,
        ]
        login_btn.click(
            fn=_handle_login,
            inputs=[login_identifier, login_password, api_key_input],
            outputs=login_outputs,
        )
        login_password.submit(
            fn=_handle_login,
            inputs=[login_identifier, login_password, api_key_input],
            outputs=login_outputs,
        )

        reg_outputs = [
            jwt_state,
            auth_view,
            chat_view,
            account_open_state,
            account_panel,
            auth_feedback,
            account_btn,
            profile_summary_md,
            api_status_md,
            chatbot,
            reg_password,
            reg_confirm,
        ]
        reg_btn.click(
            fn=_handle_register,
            inputs=[
                reg_name,
                reg_username,
                reg_email,
                reg_password,
                reg_confirm,
                api_key_input,
            ],
            outputs=reg_outputs,
        )
        reg_confirm.submit(
            fn=_handle_register,
            inputs=[
                reg_name,
                reg_username,
                reg_email,
                reg_password,
                reg_confirm,
                api_key_input,
            ],
            outputs=reg_outputs,
        )

        logout_btn.click(
            fn=_handle_logout,
            outputs=[
                jwt_state,
                auth_view,
                chat_view,
                auth_tabs,
                account_open_state,
                account_panel,
                auth_feedback,
                account_btn,
                profile_summary_md,
                chatbot,
                msg_input,
                reg_name,
                reg_username,
                reg_email,
            ],
        )

        account_btn.click(
            fn=_toggle_account_panel,
            inputs=[account_open_state],
            outputs=[account_open_state, account_panel],
        )
        close_account_btn.click(
            fn=_close_account_panel,
            outputs=[account_open_state, account_panel],
        )

        send_inputs = [
            msg_input,
            chatbot,
            jwt_state,
            api_key_input,
            base_url_input,
            model_dropdown,
            system_prompt_input,
            temperature_slider,
            thinking_checkbox,
        ]
        send_outputs = [chatbot, msg_input, auth_view, chat_view, auth_feedback, jwt_state]
        send_btn.click(fn=_handle_send_message, inputs=send_inputs, outputs=send_outputs)
        msg_input.submit(fn=_handle_send_message, inputs=send_inputs, outputs=send_outputs)

        chatbot.example_select(
            fn=_handle_example_select,
            inputs=[
                chatbot,
                jwt_state,
                api_key_input,
                base_url_input,
                model_dropdown,
                system_prompt_input,
                temperature_slider,
                thinking_checkbox,
            ],
            outputs=send_outputs,
        )

        clear_btn.click(fn=_handle_clear_chat, inputs=[jwt_state], outputs=[chatbot])

        endpoint_preset.change(
            fn=_handle_endpoint_preset,
            inputs=[endpoint_preset],
            outputs=[base_url_input],
        )
        api_key_input.change(
            fn=_handle_api_key_change,
            inputs=[api_key_input],
            outputs=[api_status_md],
        )
        test_conn_btn.click(
            fn=_handle_test_connection,
            inputs=[api_key_input, base_url_input, model_dropdown],
            outputs=[test_conn_output],
        )

    return demo


if __name__ == "__main__":
    app = build_app()
    is_cloud = bool(os.getenv("RENDER") or os.getenv("PORT"))
    host = os.getenv("GRADIO_SERVER_NAME") or ("0.0.0.0" if is_cloud else "127.0.0.1")
    port = int(os.getenv("PORT") or os.getenv("GRADIO_SERVER_PORT", "7860"))
    theme = gr.themes.Soft(
        primary_hue="emerald",
        secondary_hue="amber",
        neutral_hue="stone",
    )
    app.launch(
        server_name=host,
        server_port=port,
        theme=theme,
        css=CUSTOM_CSS,
        head=HEAD_HTML,
        favicon_path=BOT_AVATAR,
        allowed_paths=[str(ASSETS_DIR)],
        footer_links=[],
    )
