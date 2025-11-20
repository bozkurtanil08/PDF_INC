#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v2.0 - Konfigürasyon Ayarları
Tüm sistem ayarları ve varsayılan değerler
"""

import os
from pathlib import Path

# =============================================================================
# TEMEL AYARLAR
# =============================================================================

# Uygulama Bilgileri
APP_NAME = "Dijital Ürün Fabrikası v2.0"
APP_VERSION = "2.0.0"
APP_AUTHOR = "PDF INC"

# Dizin Yapısı
BASE_DIR = Path(__file__).parent
OUTPUTS_DIR = BASE_DIR / "outputs"
LOGS_DIR = BASE_DIR / "logs"
TEMP_DIR = BASE_DIR / "temp"
STATE_DIR = BASE_DIR / "state"

# Otomatik dizin oluşturma
for directory in [OUTPUTS_DIR, LOGS_DIR, TEMP_DIR, STATE_DIR]:
    directory.mkdir(exist_ok=True)

# =============================================================================
# OLLAMA LLM AYARLARI
# =============================================================================

# Sunucu Ayarları
SERVER_OLLAMA = "http://127.0.0.1:11434"
OLLAMA_MODEL_PRIMARY = "llama3"
OLLAMA_FALLBACKS = ["llama3.1", "qwen2.5:7b", "mistral:7b"]

# Timeout Ayarları
CONNECT_TIMEOUT = 5  # saniye
READ_TIMEOUT = 120   # saniye
WATCHDOG_IDLE = 20   # saniye - akış durma süresi

# Retry Ayarları
RETRIES = 5
BACKOFF_MAX = 20     # saniye - maksimum bekleme
BACKOFF_BASE = 1     # saniye - temel bekleme
JITTER_MAX = 2       # saniye - rastgele ekleme

# =============================================================================
# SDXL GÖRSEL ÜRETIM AYARLARI
# =============================================================================

# Backend Seçimi
SDXL_BACKEND = "comfyui"  # "comfyui" veya "auto1111"
SDXL_URL = "http://127.0.0.1:8188"  # ComfyUI
AUTO1111_URL = "http://127.0.0.1:7860"  # Automatic1111

# SDXL Varsayılan Parametreler
SDXL_DEFAULTS = {
    "steps": 30,
    "cfg": 6.5,
    "width": 1024,
    "height": 1024,
    "sampler": "DPM++ 2M Karras",
    "scheduler": "karras",
    "seed": -1,
    "batch_size": 1
}

# Görsel Üretim Ayarları
IMAGE_TIMEOUT = 120      # saniye
IMAGE_RETRIES = 3
IMAGE_CONCURRENCY = 1    # eşzamanlı üretim sayısı
IMAGE_FORMATS = ["png", "jpg"]
IMAGE_QUALITY = 95       # JPEG kalitesi

# =============================================================================
# PDF EXPORT AYARLARI
# =============================================================================

# PDF Kalite Ayarları
PDF_DPI = 300
PDF_QUALITY = "high"
PDF_COMPRESSION = True

# Sayfa Boyutları (inch)
PDF_SIZES = {
    "A4": (8.27, 11.69),
    "A3": (11.69, 16.54),
    "A2": (16.54, 23.39),
    "Letter": (8.5, 11),
    "Legal": (8.5, 14),
    "Tabloid": (11, 17),
    "Poster_18x24": (18, 24),
    "Poster_24x36": (24, 36),
    "KDP_6x9": (6, 9),
    "KDP_8x10": (8, 10),
    "KDP_8.5x11": (8.5, 11)
}

# Margin Ayarları (inch)
PDF_MARGINS = {
    "top": 0.5,
    "bottom": 0.5,
    "left": 0.5,
    "right": 0.5
}

# =============================================================================
# TREND ANALİZİ AYARLARI
# =============================================================================

# Kaynak Ağırlıkları
TREND_WEIGHTS = {
    "google": 0.4,
    "reddit": 0.2,
    "pinterest": 0.2,
    "rss": 0.2
}

# Google Trends
GOOGLE_TRENDS_REGIONS = ["US", "GB", "CA", "AU"]
GOOGLE_TRENDS_TIMEFRAME = "today 3-m"  # son 3 ay
GOOGLE_TRENDS_CATEGORIES = [0, 13, 18, 71]  # Genel, Hobi, Sanat, Alışveriş

# Reddit Ayarları
REDDIT_SUBREDDITS = [
    "crafts", "DIY", "printables", "etsysellers", 
    "entrepreneur", "passive_income", "digitalart",
    "coloring", "planners", "stickers"
]
REDDIT_LIMIT = 100
REDDIT_TIME_FILTER = "week"

# RSS Feed Kaynakları
RSS_FEEDS = [
    "https://feeds.feedburner.com/etsyblog",
    "https://blog.canva.com/feed/",
    "https://www.creativebloq.com/feed",
    "https://www.designboom.com/feed/"
]

# Pinterest (Web Scraping)
PINTEREST_SEARCH_TERMS = [
    "printable", "digital download", "planner", "wall art",
    "coloring pages", "stickers", "templates", "worksheets"
]

# =============================================================================
# ÜRÜN TİPLERİ VE KATEGORİLER
# =============================================================================

PRODUCT_TYPES = {
    "Coloring Books": {
        "category": "Entertainment",
        "platforms": ["KDP", "Etsy", "Gumroad"],
        "file_types": ["pdf"],
        "target_audience": ["kids", "adults"]
    },
    "Minimalist Maps": {
        "category": "Wall Art",
        "platforms": ["Etsy", "Gumroad", "Shopify"],
        "file_types": ["pdf", "png", "svg"],
        "target_audience": ["adults"]
    },
    "Wall Art Collection": {
        "category": "Home Decor",
        "platforms": ["Etsy", "Gumroad", "Shopify"],
        "file_types": ["pdf", "png", "jpg"],
        "target_audience": ["adults"]
    },
    "Digital Planners": {
        "category": "Productivity",
        "platforms": ["Etsy", "Gumroad"],
        "file_types": ["pdf"],
        "target_audience": ["adults"]
    },
    "Worksheets": {
        "category": "Education",
        "platforms": ["KDP", "Etsy", "Gumroad"],
        "file_types": ["pdf"],
        "target_audience": ["kids", "adults"]
    },
    "Stickers": {
        "category": "Craft Supplies",
        "platforms": ["Etsy", "Gumroad"],
        "file_types": ["png", "svg", "pdf"],
        "target_audience": ["kids", "adults"]
    },
    "Templates": {
        "category": "Business",
        "platforms": ["Etsy", "Gumroad", "Shopify"],
        "file_types": ["pdf", "docx", "pptx"],
        "target_audience": ["adults"]
    }
}

# =============================================================================
# PLATFORM AYARLARI
# =============================================================================

# Etsy Ayarları
ETSY_SETTINGS = {
    "title_max_length": 140,
    "description_max_length": 13000,
    "tags_count": 13,
    "tag_max_length": 20,
    "required_fields": ["title", "description", "tags", "price", "materials"]
}

# KDP Ayarları
KDP_SETTINGS = {
    "title_max_length": 200,
    "subtitle_max_length": 200,
    "description_max_length": 4000,
    "keywords_count": 7,
    "categories_count": 2,
    "required_fields": ["title", "description", "keywords", "categories"]
}

# Gumroad Ayarları
GUMROAD_SETTINGS = {
    "title_max_length": 60,
    "description_max_length": 10000,
    "tags_count": 10,
    "required_fields": ["title", "description", "price", "tags"]
}

# Shopify Ayarları
SHOPIFY_SETTINGS = {
    "title_max_length": 255,
    "description_max_length": 65535,
    "handle_max_length": 255,
    "seo_title_max_length": 70,
    "seo_description_max_length": 320,
    "required_fields": ["title", "description", "handle", "price"]
}

# =============================================================================
# LOG AYARLARI
# =============================================================================

# Log Dosyası Ayarları
LOG_FILE = LOGS_DIR / "fabrika.log"
LOG_MAX_SIZE = 1024 * 1024  # 1 MB
LOG_BACKUP_COUNT = 5
LOG_LEVEL = "INFO"

# Log Format
LOG_FORMAT = "{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}"

# Emoji Standartları
LOG_EMOJIS = {
    "health": "✅",
    "pull": "⬇️",
    "prompt": "🧠",
    "stream": "📡",
    "sdxl": "🖼️",
    "pdf": "📄",
    "meta": "🏷️",
    "retry": "🔁",
    "idle": "⚠️",
    "cancel": "🛑",
    "finish": "🏁",
    "error": "❌",
    "warning": "⚠️",
    "info": "ℹ️",
    "success": "✅"
}

# =============================================================================
# GUI AYARLARI
# =============================================================================

# Pencere Ayarları
WINDOW_TITLE = APP_NAME
WINDOW_SIZE = (1200, 800)
WINDOW_MIN_SIZE = (800, 600)

# Tema Ayarları
THEME = "dark"  # "light" veya "dark"
PRIMARY_COLOR = "#2196F3"
SECONDARY_COLOR = "#FFC107"
SUCCESS_COLOR = "#4CAF50"
ERROR_COLOR = "#F44336"
WARNING_COLOR = "#FF9800"

# Font Ayarları
FONT_FAMILY = "Segoe UI"
FONT_SIZE = 10
FONT_SIZE_LARGE = 12
FONT_SIZE_SMALL = 8

# =============================================================================
# PERFORMANS AYARLARI
# =============================================================================

# Thread Pool Ayarları
MAX_WORKERS = 4
THREAD_TIMEOUT = 300  # saniye

# Bellek Ayarları
MAX_MEMORY_MB = 1024  # MB
GARBAGE_COLLECT_INTERVAL = 60  # saniye

# Cache Ayarları
CACHE_SIZE = 100
CACHE_TTL = 3600  # saniye

# =============================================================================
# GÜVENLİK AYARLARI
# =============================================================================

# API Rate Limiting
RATE_LIMIT_REQUESTS = 100
RATE_LIMIT_WINDOW = 3600  # saniye

# File Upload Limits
MAX_FILE_SIZE_MB = 50
ALLOWED_EXTENSIONS = [".png", ".jpg", ".jpeg", ".pdf", ".svg", ".txt", ".json"]

# =============================================================================
# ENVIRONMENT VARIABLES
# =============================================================================

# Çevre değişkenlerinden ayarları oku
if os.getenv("OLLAMA_HOST"):
    SERVER_OLLAMA = os.getenv("OLLAMA_HOST")

if os.getenv("SDXL_HOST"):
    SDXL_URL = os.getenv("SDXL_HOST")

if os.getenv("LOG_LEVEL"):
    LOG_LEVEL = os.getenv("LOG_LEVEL")

if os.getenv("THEME"):
    THEME = os.getenv("THEME")

# =============================================================================
# VALIDATION
# =============================================================================

def validate_settings():
    """Ayarları doğrula ve gerekli düzeltmeleri yap"""
    errors = []
    
    # Timeout değerleri pozitif olmalı
    if CONNECT_TIMEOUT <= 0:
        errors.append("CONNECT_TIMEOUT pozitif olmalı")
    
    if READ_TIMEOUT <= 0:
        errors.append("READ_TIMEOUT pozitif olmalı")
    
    # Retry sayısı makul olmalı
    if RETRIES < 1 or RETRIES > 10:
        errors.append("RETRIES 1-10 arasında olmalı")
    
    # DPI değeri makul olmalı
    if PDF_DPI < 72 or PDF_DPI > 600:
        errors.append("PDF_DPI 72-600 arasında olmalı")
    
    if errors:
        raise ValueError(f"Ayar hataları: {', '.join(errors)}")

# Başlangıçta ayarları doğrula
validate_settings()