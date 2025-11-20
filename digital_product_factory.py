#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v3.0.0
Tek dosyalık PyQt5 tabanlı kapsamlı dijital ürün üretim sistemi
macOS Apple Silicon uyumlu

Gereksinimler:
pip install PyQt5 pillow reportlab requests beautifulsoup4 feedparser newspaper3k wordfreq pytrends
"""

import sys
import os
import json
import sqlite3
import random
import string
import time
import threading
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
import re
import urllib.parse
import hashlib

# GUI imports
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QComboBox, QListWidget, QTextEdit,
    QProgressBar, QStatusBar, QCheckBox, QGroupBox, QGridLayout,
    QScrollArea, QFrame, QSplitter, QMessageBox, QFileDialog,
    QLineEdit, QSpinBox, QSlider, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer, QSize
from PyQt5.QtGui import QFont, QPixmap, QPalette, QColor, QIcon

# Data processing imports
try:
    import requests
    from bs4 import BeautifulSoup
    import feedparser
    from newspaper import Article
    from wordfreq import word_frequency
    from pytrends.request import TrendReq
except ImportError as e:
    print(f"Uyarı: Bazı kütüphaneler eksik: {e}")
    print("Lütfen şu komutu çalıştırın: pip install requests beautifulsoup4 feedparser newspaper3k wordfreq pytrends")

# PDF generation imports
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.utils import ImageReader
    from reportlab.lib.colors import Color
    from PIL import Image, ImageDraw, ImageFont
except ImportError as e:
    print(f"Uyarı: PDF/Görsel kütüphaneleri eksik: {e}")
    print("Lütfen şu komutu çalıştırın: pip install reportlab pillow")

# Sabitler
VERSION = "3.0.0"
APP_NAME = "Dijital Ürün Fabrikası"

# 200+ Ürün Kategorisi
PRODUCT_TYPES = [
    "MINIMALIST MAP", "STICKERS", "T-SHIRT DESIGN", "COLORING PAGES", "COLORING BOOK",
    "PUZZLE BOOKS", "PUZZLE SUBSCRIPTION APP AND WEBSITE", "MATH DOKUS", "SUDOKU",
    "WALL ART COLLECTION", "AI INFLUENCER", "PERSONALIZED MAP", "DIFFERENT MOCKUPS",
    "INVITATIONS", "BUSINESS CARD", "TEMPLATES", "PERSONALIZED SONG", "EARRING CARDS",
    "PRINTABLE STREET SIGN", "PERSONALIZED SILHOUETTE PORTRAIT", "HALLOWEEN PORTRAIT",
    "TYPOGRAPHY POSTER", "CANVA BOX TEMPLATES", "CUSTOM EMBROIDERY DIGITIZING",
    "SPIRAL TEXT", "NICHE NOTION TEMPLATE", "NICHE GOOGLE SHEET TEMPLATES",
    "SPIRAL HUMAN PHOTOS", "FRAME PHOTOS", "DIGITAL PRODUCTS", "PROMPT PACKS",
    "VIDEOS AND EFFECTS", "BIRTHDAY POSTER - REKABET AZ", "CUSTOM SVG", "CUSTOM POSTER",
    "CANVA TEMPLATE", "TOPPER", "PERSONALIZED NAME PRINT", "WEDDING INVITATION",
    "WORDPRESS THEME", "SHOPIFY THEME", "CMS THEME", "HTML", "PSD", "VECTOR CLIP ART",
    "TINY HOUSE PLAN", "DIGITAL PLANNER", "RESUME", "DXF PLANS", "TUMBLER WRAP",
    "POWERPOINT TEMPLATE", "ONLINE COURSE", "AI COMIC FACTORY", "DIKIŞ KALIPLARI",
    "ÖRGÜ VE TIĞ İŞİ MODELLERİ", "NAKIŞ DESENLERİ", "YAZDIRIBILIR KARTLAR",
    "YAZDIRIBILIR DAVETIYELER", "YAZDIRIBILIR ETIKETLER", "YAZDIRIBILIR HEDIYE ETIKETLERI",
    "SERTIFIKA", "CARTOON VIDEOS", "TRAVEL VIDEOS", "ADVERTISING BASED GAMES",
    "PRESENTATION TEMPLATES", "PDF BUSINESS", "VIBE CODING", "COURSE CREATION",
    "TIME AND DATE NICHE PRODUCT", "BIRTHDAY POSTER", "PATTERN", "FRAME",
    "GOOGLE BOOKS E BOOK SELL", "PLR EBOOKS", "BACKDROP", "STICKERS",
    "T-SHIRT PNG - VECTORIZER", "GROOVY", "SVG TASARIM", "THEMED TYPOGRAPHIC DESIGNER",
    "KARİKATÜRİZE DAVETİYE", "SERTIFIKA", "MEDSPA MARKETING REELS",
    "BACKGROUND INCLUDED MOCKUP", "GRADUATE FLYER", "PERSONAL BRAND INSTAGRAM TEMPLATE",
    "THEY NOT LIKE USE MOCKUP", "T-SHIRT MOCKUP", "BIRTHDAY NEWSPAPER TEMPLATE",
    "TOPPERS TEMPLATE", "OPEN HOUSE TEMPLATE", "CAR COASTER TEMPLATE",
    "VALENTINES NEWSPAPER", "SNACK IDEAS TEMPLATE", "MUG WRAP MOCKUP",
    "WEDDING DAY BINDER TEMPLATE", "KIDS INVITATION TEMPLATE", "PHOTO TABLE NUMBERS TEMPLATE",
    "CALENDAR TEMPLATE", "COLLAGE FRAME", "VIDEO INVITATION TEMPLATE", "BOOKSTAGRAM COVER",
    "FUNERAL TEMPLATE", "INSTAGRAM TEMPLATE BUNDLE", "AIRBNB WELCOME BOOK TEMPLATE",
    "WEDDING NEWSPAPER", "BOOTLEG TEMPLATE", "SOCIAL MEDIA TEMPLATE", "WALL ART MOCKUP",
    "POLAR EXPRESS TICKET", "GIFT TAGS TEMPLATE", "CUSTOMIZE TICKET", "JUNK JOURNAL TEMPLATE",
    "TUMBLER WRAP MOCKUP", "GATEFOLD INVITATION", "THANK YOU CARDS", "BOARDING TICKET",
    "RECIPE TEMPLATE", "DINNER TICKET", "INSTAGRAM BUSINESS CARD", "MOTHERHOOD VIDEOS",
    "YOUTUBE BRANDING KIT", "LETTER FRAME TEMPLATE", "MAKEUP ARTIST CONTRACT",
    "MENTAL HEALTH TEMPLATE", "BASEBALL CARD TEMPLATE", "MUSIC PLAYER TEMPLATE",
    "WEDDING PHOTOGRAPHY TEMPLATE", "DIGITAL PAPER MOCKUP", "SPORTS PANEL TEMPLATE",
    "MUG BOX TEMPLATE", "PHONE CASE TEMPLATE", "BLANKET MOCKUP",
    "EDITABLE TOY CAR TAG TEMPLATE", "MONEY HOLDER CARD TEMPLATE", "SIZE TEMPLATE",
    "BOLD INSTAGRAM REELS COVER", "WEDDING PROGRAM", "ENVELOPE LINER TEMPLATE",
    "MINI BOOK COVERS", "BABY SHOWER WELCOME SIGN", "BOOKSHELF BUNDLE",
    "FULLY YEAR POSTCARD", "FLASH SALE FLYER", "COOK BOOK TEMPLATE",
    "HAIRSTYLIST BUSINESS CARD", "BASKETBALL POSTER TEMPLATE", "EUROPE PHOTO BOOKS",
    "INFORMED CONSENT FORMS", "BABY SHOWER INVITATION", "BRIDESMAID PROPOSAL TEMPLATE",
    "CARDBOARD TEMPLATE", "PARTY FAVOR TEMPLATE", "REAL ESTATE NEWSLETTER",
    "FITNESS COACH EBOOK TEMPLATE", "THANK CARD TEMPLATE", "TREAT CARD TEMPLATE",
    "TRAVEL ITINERARY TEMPLATE", "GIRL BOSS REELS TEMPLATE", "OVERSIZE SET",
    "WORKBOOK TEMPLATE", "COLLAGE FRAME", "EMAIL NEWSLETTER TEMPLATE", "INVOICE TEMPLATE",
    "BALLOON MENU", "SALON FLYER", "INVITATION SUITE TEMPLATE", "BRIDESMAID INFORMATION CARD",
    "WEDDING DETAILS CARD", "BINGO TEMPLATE", "BRIDESMAID PROPOSAL CARD", "GUESS WHO TEMPLATE",
    "BIRTHDAY INVITATION POSTER", "QR CODE BUSINESS CARD", "PRINTING TEMPLATE",
    "FOLD CARD TEMPLATE", "CUSTOM BUSINESS CARD", "CREDIT CARD TEMPLATE",
    "TAX BUSINESS CARD", "CUSTOM MOVIE POSTER TEMPLATE CARD", "RSVP ŞABLONU",
    "MENÜ ŞABLONU", "DÜĞÜN HEDİYESİ ŞABLONU", "DÜĞÜN GAZETESİ", "DÜĞÜN DAVETİYESİ"
]

# Prompt şablonları
PROMPT_TEMPLATES = {
    "MINIMALIST MAP": {
        "template": "Create a minimalist map design for {location} with clean lines, simple typography, and modern aesthetic. Focus on key landmarks and streets with a monochromatic color scheme.",
        "parameters": ["location", "style", "color_scheme", "landmarks"]
    },
    "PERSONALIZED MAP": {
        "template": "Design a personalized map for {location} highlighting {special_places} with custom markers, personal touches, and meaningful locations. Include {names} and {date} for personalization.",
        "parameters": ["location", "special_places", "names", "date", "style"]
    },
    "DEFAULT": {
        "template": "Create a professional {product_type} design with modern aesthetics, high-quality visuals, and commercial appeal. Focus on {target_audience} preferences and current market trends.",
        "parameters": ["product_type", "target_audience", "style", "color_scheme"]
    }
}

# Platform meta şablonları
PLATFORM_META = {
    "ETSY": {
        "title_max": 140,
        "description_max": 1000,
        "tags_max": 13,
        "tag_length_max": 20
    },
    "KDP": {
        "title_max": 200,
        "description_max": 4000,
        "keywords_max": 7,
        "keyword_length_max": 50
    },
    "GUMROAD": {
        "title_max": 100,
        "description_max": 2000,
        "tags_max": 10,
        "tag_length_max": 25
    },
    "SHOPIFY": {
        "title_max": 255,
        "description_max": 5000,
        "tags_max": 250,
        "tag_length_max": 255
    }
}

class WNEQDatabase:
    """WNEQ (Word/Number/Emoji/Quote) SQLite veritabanı yöneticisi"""
    
    def __init__(self, db_path: str = "wneq_database.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Veritabanını başlat"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tablolar oluştur
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS words (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                word TEXT UNIQUE NOT NULL,
                frequency REAL DEFAULT 0.0,
                language TEXT DEFAULT 'en',
                category TEXT DEFAULT 'general',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS numbers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                number TEXT UNIQUE NOT NULL,
                type TEXT DEFAULT 'integer',
                category TEXT DEFAULT 'general',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS emojis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                emoji TEXT UNIQUE NOT NULL,
                unicode_name TEXT,
                category TEXT DEFAULT 'general',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quote TEXT UNIQUE NOT NULL,
                author TEXT,
                category TEXT DEFAULT 'general',
                language TEXT DEFAULT 'en',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        conn.commit()
        conn.close()
    
    def add_words(self, words: List[str], category: str = "general") -> int:
        """Kelime listesi ekle"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        added = 0
        
        for word in words:
            try:
                freq = word_frequency(word, 'en') if 'wordfreq' in sys.modules else 0.0
                cursor.execute(
                    "INSERT OR IGNORE INTO words (word, frequency, category) VALUES (?, ?, ?)",
                    (word.lower().strip(), freq, category)
                )
                if cursor.rowcount > 0:
                    added += 1
            except Exception:
                continue
        
        conn.commit()
        conn.close()
        return added
    
    def add_numbers(self, numbers: List[str], category: str = "general") -> int:
        """Sayı listesi ekle"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        added = 0
        
        for number in numbers:
            try:
                num_type = "float" if "." in str(number) else "integer"
                cursor.execute(
                    "INSERT OR IGNORE INTO numbers (number, type, category) VALUES (?, ?, ?)",
                    (str(number), num_type, category)
                )
                if cursor.rowcount > 0:
                    added += 1
            except Exception:
                continue
        
        conn.commit()
        conn.close()
        return added
    
    def add_emojis(self, emojis: List[str], category: str = "general") -> int:
        """Emoji listesi ekle"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        added = 0
        
        for emoji in emojis:
            try:
                cursor.execute(
                    "INSERT OR IGNORE INTO emojis (emoji, category) VALUES (?, ?)",
                    (emoji, category)
                )
                if cursor.rowcount > 0:
                    added += 1
            except Exception:
                continue
        
        conn.commit()
        conn.close()
        return added
    
    def add_quotes(self, quotes: List[Dict], category: str = "general") -> int:
        """Alıntı listesi ekle"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        added = 0
        
        for quote_data in quotes:
            try:
                quote = quote_data.get('quote', '')
                author = quote_data.get('author', 'Unknown')
                cursor.execute(
                    "INSERT OR IGNORE INTO quotes (quote, author, category) VALUES (?, ?, ?)",
                    (quote, author, category)
                )
                if cursor.rowcount > 0:
                    added += 1
            except Exception:
                continue
        
        conn.commit()
        conn.close()
        return added
    
    def get_stats(self) -> Dict[str, int]:
        """Veritabanı istatistikleri"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        stats = {}
        for table in ['words', 'numbers', 'emojis', 'quotes']:
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            stats[table] = cursor.fetchone()[0]
        
        conn.close()
        return stats

class TrendAnalyzer:
    """Trend analizi sınıfı"""
    
    def __init__(self):
        self.pytrends = None
        self.init_pytrends()
    
    def init_pytrends(self):
        """PyTrends başlat"""
        try:
            self.pytrends = TrendReq(hl='en-US', tz=360)
        except Exception as e:
            print(f"PyTrends başlatılamadı: {e}")
    
    def get_trend_keywords(self, product_name: str) -> List[str]:
        """Ürün için trend anahtar kelimeleri al"""
        keywords = []
        
        # Ürün adından seed kelimeler üret
        seed_keywords = self.generate_seed_keywords(product_name)
        keywords.extend(seed_keywords)
        
        # PyTrends ile trend verisi al
        if self.pytrends:
            try:
                trend_keywords = self.get_pytrends_data(seed_keywords[:5])
                keywords.extend(trend_keywords)
            except Exception as e:
                print(f"PyTrends hatası: {e}")
        
        # RSS feedlerinden trend al
        rss_keywords = self.get_rss_trends(product_name)
        keywords.extend(rss_keywords)
        
        # Fallback: rastgele kelimeler
        if len(keywords) < 10:
            fallback_keywords = self.generate_fallback_keywords(product_name)
            keywords.extend(fallback_keywords)
        
        # Temizle ve döndür
        return list(set([k.lower().strip() for k in keywords if k and len(k) > 2]))[:50]
    
    def generate_seed_keywords(self, product_name: str) -> List[str]:
        """Ürün adından seed kelimeler üret"""
        seeds = []
        
        # Ürün adını parçala
        words = re.findall(r'\b\w+\b', product_name.lower())
        seeds.extend(words)
        
        # Ürün kategorisine göre ek kelimeler
        category_keywords = {
            'map': ['location', 'city', 'travel', 'geography', 'custom', 'personalized'],
            'design': ['creative', 'art', 'graphic', 'visual', 'modern', 'trendy'],
            'template': ['design', 'layout', 'format', 'structure', 'professional'],
            'printable': ['print', 'download', 'instant', 'digital', 'pdf'],
            'wedding': ['marriage', 'ceremony', 'celebration', 'romantic', 'elegant'],
            'business': ['professional', 'corporate', 'commercial', 'brand', 'marketing']
        }
        
        for category, keywords in category_keywords.items():
            if category in product_name.lower():
                seeds.extend(keywords)
        
        return seeds
    
    def get_pytrends_data(self, keywords: List[str]) -> List[str]:
        """PyTrends'den veri al"""
        trend_keywords = []
        
        try:
            # İlgili konular al
            for keyword in keywords[:3]:  # İlk 3 kelime
                self.pytrends.build_payload([keyword], cat=0, timeframe='today 3-m')
                
                # İlgili sorguları al
                related_queries = self.pytrends.related_queries()
                if keyword in related_queries and related_queries[keyword]['top'] is not None:
                    queries = related_queries[keyword]['top']['query'].tolist()
                    trend_keywords.extend(queries[:5])
                
                time.sleep(1)  # Rate limiting
        except Exception as e:
            print(f"PyTrends veri alma hatası: {e}")
        
        return trend_keywords
    
    def get_rss_trends(self, product_name: str) -> List[str]:
        """RSS feedlerinden trend kelimeler al"""
        rss_keywords = []
        
        # Popüler RSS feedleri
        rss_feeds = [
            'https://trends.google.com/trends/trendingsearches/daily/rss?geo=US',
            'https://rss.cnn.com/rss/edition.rss',
            'https://feeds.bbci.co.uk/news/rss.xml'
        ]
        
        try:
            for feed_url in rss_feeds:
                try:
                    feed = feedparser.parse(feed_url)
                    for entry in feed.entries[:5]:  # İlk 5 haber
                        title_words = re.findall(r'\b\w+\b', entry.title.lower())
                        rss_keywords.extend([w for w in title_words if len(w) > 3])
                except Exception:
                    continue
        except Exception as e:
            print(f"RSS trend alma hatası: {e}")
        
        return rss_keywords[:20]
    
    def generate_fallback_keywords(self, product_name: str) -> List[str]:
        """Fallback anahtar kelimeler üret"""
        fallback_pools = {
            'adjectives': ['modern', 'vintage', 'elegant', 'creative', 'unique', 'professional', 
                          'stylish', 'trendy', 'minimalist', 'luxury', 'premium', 'custom'],
            'actions': ['create', 'design', 'make', 'build', 'craft', 'generate', 
                       'produce', 'develop', 'customize', 'personalize'],
            'targets': ['business', 'wedding', 'home', 'office', 'personal', 'commercial',
                       'digital', 'print', 'online', 'instant', 'download']
        }
        
        fallback = []
        for category, words in fallback_pools.items():
            fallback.extend(random.sample(words, min(3, len(words))))
        
        return fallback

class PromptFactory:
    """Prompt üretim fabrikası"""
    
    def __init__(self):
        self.templates = PROMPT_TEMPLATES
    
    def generate_prompt(self, product_type: str, **kwargs) -> Dict[str, Any]:
        """Ürün tipi için prompt üret"""
        # Şablon seç
        template_key = product_type if product_type in self.templates else "DEFAULT"
        template_data = self.templates[template_key]
        
        # Parametreleri doldur
        prompt_text = template_data["template"]
        
        # Varsayılan değerler
        defaults = {
            'product_type': product_type,
            'location': 'New York',
            'style': 'modern',
            'color_scheme': 'monochromatic',
            'target_audience': 'general public',
            'landmarks': 'major attractions',
            'special_places': 'meaningful locations',
            'names': 'Custom Names',
            'date': datetime.now().strftime('%Y')
        }
        
        # Kullanıcı parametreleri ile birleştir
        params = {**defaults, **kwargs}
        
        # Prompt'u formatla
        try:
            formatted_prompt = prompt_text.format(**params)
        except KeyError as e:
            formatted_prompt = f"Create a professional {product_type} design with high quality and commercial appeal."
        
        return {
            'product_type': product_type,
            'prompt': formatted_prompt,
            'parameters': template_data['parameters'],
            'template_used': template_key,
            'generated_at': datetime.now().isoformat()
        }
    
    def generate_batch_prompts(self, product_type: str, count: int = 5) -> List[Dict[str, Any]]:
        """Toplu prompt üret"""
        prompts = []
        
        # Farklı varyasyonlar için parametreler
        variations = [
            {'style': 'modern', 'color_scheme': 'monochromatic'},
            {'style': 'vintage', 'color_scheme': 'warm tones'},
            {'style': 'minimalist', 'color_scheme': 'black and white'},
            {'style': 'artistic', 'color_scheme': 'vibrant colors'},
            {'style': 'professional', 'color_scheme': 'corporate colors'}
        ]
        
        for i in range(min(count, len(variations))):
            prompt_data = self.generate_prompt(product_type, **variations[i])
            prompt_data['variation_id'] = i + 1
            prompts.append(prompt_data)
        
        return prompts

class MetaGenerator:
    """Platform meta verisi üreticisi"""
    
    def __init__(self):
        self.platforms = PLATFORM_META
    
    def generate_meta(self, product_type: str, platform: str, **kwargs) -> Dict[str, Any]:
        """Platform için meta veri üret"""
        if platform not in self.platforms:
            raise ValueError(f"Desteklenmeyen platform: {platform}")
        
        platform_config = self.platforms[platform]
        
        # Temel bilgiler
        base_title = kwargs.get('title', f"Professional {product_type}")
        base_description = kwargs.get('description', f"High-quality {product_type} design for commercial use")
        base_keywords = kwargs.get('keywords', self.generate_keywords(product_type))
        
        # Platform sınırlarına göre ayarla
        title = self.truncate_text(base_title, platform_config['title_max'])
        description = self.truncate_text(base_description, platform_config.get('description_max', 1000))
        
        # Etiketler/anahtar kelimeler
        if 'tags_max' in platform_config:
            tags = self.process_tags(base_keywords, platform_config['tags_max'], platform_config.get('tag_length_max', 50))
            meta_data = {'title': title, 'description': description, 'tags': tags}
        else:
            keywords = self.process_keywords(base_keywords, platform_config.get('keywords_max', 10), platform_config.get('keyword_length_max', 50))
            meta_data = {'title': title, 'description': description, 'keywords': keywords}
        
        # Platform özel alanlar
        if platform == 'ETSY':
            meta_data.update({
                'category': self.get_etsy_category(product_type),
                'materials': self.get_materials(product_type),
                'occasion': self.get_occasion(product_type)
            })
        elif platform == 'KDP':
            meta_data.update({
                'subtitle': f"Premium {product_type} Collection",
                'series': f"{product_type} Series",
                'language': 'English'
            })
        
        meta_data.update({
            'platform': platform,
            'product_type': product_type,
            'generated_at': datetime.now().isoformat()
        })
        
        return meta_data
    
    def truncate_text(self, text: str, max_length: int) -> str:
        """Metni belirtilen uzunlukta kes"""
        if len(text) <= max_length:
            return text
        return text[:max_length-3] + "..."
    
    def generate_keywords(self, product_type: str) -> List[str]:
        """Ürün tipi için anahtar kelimeler üret"""
        base_keywords = product_type.lower().split()
        
        additional_keywords = {
            'design': ['creative', 'art', 'graphic', 'visual'],
            'template': ['layout', 'format', 'professional', 'business'],
            'printable': ['instant download', 'digital', 'pdf', 'print'],
            'wedding': ['marriage', 'ceremony', 'romantic', 'elegant'],
            'map': ['custom', 'personalized', 'location', 'travel']
        }
        
        keywords = base_keywords.copy()
        for key, values in additional_keywords.items():
            if key in product_type.lower():
                keywords.extend(values)
        
        # Genel popüler kelimeler ekle
        general_keywords = ['high quality', 'commercial use', 'modern', 'unique', 'professional']
        keywords.extend(general_keywords)
        
        return list(set(keywords))[:20]
    
    def process_tags(self, keywords: List[str], max_tags: int, max_length: int) -> List[str]:
        """Etiketleri işle"""
        processed_tags = []
        for keyword in keywords[:max_tags]:
            tag = keyword.strip().lower()
            if len(tag) <= max_length and tag not in processed_tags:
                processed_tags.append(tag)
        return processed_tags
    
    def process_keywords(self, keywords: List[str], max_keywords: int, max_length: int) -> List[str]:
        """Anahtar kelimeleri işle"""
        processed_keywords = []
        for keyword in keywords[:max_keywords]:
            kw = keyword.strip()
            if len(kw) <= max_length and kw not in processed_keywords:
                processed_keywords.append(kw)
        return processed_keywords
    
    def get_etsy_category(self, product_type: str) -> str:
        """Etsy kategorisi belirle"""
        category_mapping = {
            'art': 'Art & Collectibles',
            'design': 'Craft Supplies & Tools',
            'wedding': 'Weddings',
            'business': 'Craft Supplies & Tools',
            'template': 'Craft Supplies & Tools',
            'printable': 'Craft Supplies & Tools'
        }
        
        for key, category in category_mapping.items():
            if key in product_type.lower():
                return category
        
        return 'Craft Supplies & Tools'
    
    def get_materials(self, product_type: str) -> List[str]:
        """Malzeme listesi"""
        if 'digital' in product_type.lower() or 'printable' in product_type.lower():
            return ['Digital Download', 'PDF', 'Instant Download']
        return ['Paper', 'Digital']
    
    def get_occasion(self, product_type: str) -> List[str]:
        """Etkinlik listesi"""
        occasion_mapping = {
            'wedding': ['Wedding', 'Anniversary', 'Engagement'],
            'birthday': ['Birthday', 'Party', 'Celebration'],
            'business': ['Business', 'Professional', 'Corporate'],
            'holiday': ['Christmas', 'Halloween', 'Valentine\'s Day']
        }
        
        for key, occasions in occasion_mapping.items():
            if key in product_type.lower():
                return occasions
        
        return ['Any Occasion', 'General Use']

class PDFExporter:
    """PDF export sınıfı"""
    
    def __init__(self, assets_folder: str = "assets"):
        self.assets_folder = Path(assets_folder)
        self.assets_folder.mkdir(exist_ok=True)
    
    def create_product_pdf(self, product_type: str, images: List[str], output_path: str) -> bool:
        """Ürün PDF'i oluştur"""
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter, A4
            
            # PDF oluştur
            c = canvas.Canvas(output_path, pagesize=A4)
            width, height = A4
            
            # Kapak sayfası
            self.create_cover_page(c, product_type, width, height)
            c.showPage()
            
            # İçerik sayfaları
            for i, image_path in enumerate(images):
                if os.path.exists(image_path):
                    self.add_image_page(c, image_path, width, height, i + 1)
                    c.showPage()
            
            # Mockup sayfası
            self.create_mockup_page(c, product_type, width, height)
            
            c.save()
            return True
            
        except Exception as e:
            print(f"PDF oluşturma hatası: {e}")
            return False
    
    def create_cover_page(self, canvas_obj, product_type: str, width: float, height: float):
        """Kapak sayfası oluştur"""
        # Başlık
        canvas_obj.setFont("Helvetica-Bold", 24)
        title = f"Professional {product_type}"
        title_width = canvas_obj.stringWidth(title, "Helvetica-Bold", 24)
        canvas_obj.drawString((width - title_width) / 2, height - 100, title)
        
        # Alt başlık
        canvas_obj.setFont("Helvetica", 16)
        subtitle = "High-Quality Digital Design"
        subtitle_width = canvas_obj.stringWidth(subtitle, "Helvetica", 16)
        canvas_obj.drawString((width - subtitle_width) / 2, height - 140, subtitle)
        
        # Tarih
        canvas_obj.setFont("Helvetica", 12)
        date_str = datetime.now().strftime("%B %Y")
        date_width = canvas_obj.stringWidth(date_str, "Helvetica", 12)
        canvas_obj.drawString((width - date_width) / 2, height - 180, date_str)
        
        # Dekoratif çerçeve
        canvas_obj.rect(50, 50, width - 100, height - 100, stroke=1, fill=0)
    
    def add_image_page(self, canvas_obj, image_path: str, width: float, height: float, page_num: int):
        """Görsel sayfası ekle"""
        try:
            # Görseli yükle ve boyutlandır
            img = Image.open(image_path)
            img_width, img_height = img.size
            
            # Sayfa boyutlarına sığdır
            max_width = width - 100
            max_height = height - 150
            
            scale = min(max_width / img_width, max_height / img_height)
            new_width = img_width * scale
            new_height = img_height * scale
            
            # Görseli merkeze yerleştir
            x = (width - new_width) / 2
            y = (height - new_height) / 2
            
            canvas_obj.drawImage(image_path, x, y, new_width, new_height)
            
            # Sayfa numarası
            canvas_obj.setFont("Helvetica", 10)
            canvas_obj.drawString(width - 50, 30, f"Page {page_num}")
            
        except Exception as e:
            print(f"Görsel ekleme hatası: {e}")
            # Hata durumunda placeholder
            canvas_obj.setFont("Helvetica", 14)
            canvas_obj.drawString(100, height / 2, f"Image not found: {os.path.basename(image_path)}")
    
    def create_mockup_page(self, canvas_obj, product_type: str, width: float, height: float):
        """Mockup sayfası oluştur"""
        canvas_obj.setFont("Helvetica-Bold", 18)
        title = f"{product_type} Mockup"
        title_width = canvas_obj.stringWidth(title, "Helvetica-Bold", 18)
        canvas_obj.drawString((width - title_width) / 2, height - 100, title)
        
        # Mockup açıklaması
        canvas_obj.setFont("Helvetica", 12)
        description = [
            "This mockup demonstrates how your design will look",
            "in real-world applications and usage scenarios.",
            "",
            "Features:",
            "• High-resolution output",
            "• Professional presentation",
            "• Commercial use ready",
            "• Multiple format support"
        ]
        
        y_pos = height - 150
        for line in description:
            canvas_obj.drawString(100, y_pos, line)
            y_pos -= 20
        
        # Dekoratif mockup çerçevesi
        canvas_obj.rect(100, 200, width - 200, 200, stroke=1, fill=0)
        canvas_obj.setFont("Helvetica", 14)
        canvas_obj.drawString((width - 100) / 2, 290, "Mockup Preview")

class WNEQGenerator:
    """WNEQ (Word/Number/Emoji/Quote) üretici"""
    
    def __init__(self, database: WNEQDatabase):
        self.db = database
        self.emoji_list = self.load_emoji_list()
        self.quote_sources = [
            "https://api.quotable.io/quotes",
            "https://zenquotes.io/api/quotes"
        ]
    
    def load_emoji_list(self) -> List[str]:
        """Emoji listesi yükle"""
        # Temel emoji kategorileri
        emojis = [
            # Yüzler
            "😀", "😃", "😄", "😁", "😆", "😅", "😂", "🤣", "😊", "😇",
            "🙂", "🙃", "😉", "😌", "😍", "🥰", "😘", "😗", "😙", "😚",
            # Kalpler
            "❤️", "🧡", "💛", "💚", "💙", "💜", "🖤", "🤍", "🤎", "💔",
            # Doğa
            "🌟", "⭐", "🌙", "☀️", "🌈", "🌸", "🌺", "🌻", "🌷", "🌹",
            # Objeler
            "🎉", "🎊", "🎈", "🎁", "🏆", "🥇", "🎯", "🎨", "📚", "💎"
        ]
        return emojis
    
    def generate_words(self, count: int = 10000, category: str = "general") -> List[str]:
        """Kelime üret"""
        words = []
        
        # Temel kelime havuzları
        word_pools = {
            'adjectives': ['amazing', 'beautiful', 'creative', 'dynamic', 'elegant', 'fantastic',
                          'gorgeous', 'incredible', 'magnificent', 'outstanding', 'perfect',
                          'remarkable', 'stunning', 'wonderful', 'brilliant', 'exceptional'],
            'nouns': ['design', 'art', 'creation', 'masterpiece', 'innovation', 'inspiration',
                     'beauty', 'elegance', 'style', 'quality', 'excellence', 'perfection',
                     'vision', 'dream', 'success', 'achievement'],
            'verbs': ['create', 'design', 'build', 'make', 'craft', 'develop', 'produce',
                     'generate', 'inspire', 'achieve', 'succeed', 'excel', 'innovate',
                     'transform', 'enhance', 'improve']
        }
        
        # Kombinasyonlar oluştur
        for _ in range(count):
            if random.random() < 0.3:  # %30 tek kelime
                pool = random.choice(list(word_pools.values()))
                word = random.choice(pool)
            else:  # %70 kombinasyon
                adj = random.choice(word_pools['adjectives'])
                noun = random.choice(word_pools['nouns'])
                word = f"{adj} {noun}"
            
            words.append(word)
        
        return list(set(words))  # Tekrarları kaldır
    
    def generate_numbers(self, count: int = 10000, category: str = "general") -> List[str]:
        """Sayı üret"""
        numbers = []
        
        for _ in range(count):
            num_type = random.choice(['integer', 'float', 'percentage', 'currency'])
            
            if num_type == 'integer':
                num = str(random.randint(1, 999999))
            elif num_type == 'float':
                num = f"{random.uniform(1, 1000):.2f}"
            elif num_type == 'percentage':
                num = f"{random.randint(1, 100)}%"
            else:  # currency
                num = f"${random.randint(1, 9999)}"
            
            numbers.append(num)
        
        return list(set(numbers))
    
    def generate_emojis(self, count: int = 1000, category: str = "general") -> List[str]:
        """Emoji kombinasyonları üret"""
        emoji_combinations = []
        
        for _ in range(count):
            combo_length = random.randint(1, 5)
            combo = ''.join(random.choices(self.emoji_list, k=combo_length))
            emoji_combinations.append(combo)
        
        return list(set(emoji_combinations))
    
    def generate_quotes(self, count: int = 1000, category: str = "general") -> List[Dict[str, str]]:
        """Alıntı üret"""
        quotes = []
        
        # Temel alıntı şablonları
        quote_templates = [
            "Success is {adjective} when you {verb} with {noun}.",
            "The best {noun} comes from {adjective} {verb}.",
            "Every {noun} is a chance to {verb} something {adjective}.",
            "{adjective} {noun} leads to {adjective} success.",
            "To {verb} is to create {adjective} {noun}."
        ]
        
        adjectives = ['amazing', 'incredible', 'outstanding', 'remarkable', 'exceptional']
        nouns = ['opportunity', 'moment', 'design', 'creation', 'innovation']
        verbs = ['create', 'design', 'build', 'innovate', 'inspire']
        
        for _ in range(count):
            template = random.choice(quote_templates)
            quote_text = template.format(
                adjective=random.choice(adjectives),
                noun=random.choice(nouns),
                verb=random.choice(verbs)
            )
            
            quotes.append({
                'quote': quote_text,
                'author': 'Digital Product Factory',
                'category': category
            })
        
        return quotes
    
    def generate_batch_wneq(self, batch_size: int = 50000) -> Dict[str, int]:
        """Toplu WNEQ üret"""
        results = {
            'words_added': 0,
            'numbers_added': 0,
            'emojis_added': 0,
            'quotes_added': 0
        }
        
        # Kelimeler
        words = self.generate_words(batch_size // 4)
        results['words_added'] = self.db.add_words(words)
        
        # Sayılar
        numbers = self.generate_numbers(batch_size // 4)
        results['numbers_added'] = self.db.add_numbers(numbers)
        
        # Emojiler
        emojis = self.generate_emojis(batch_size // 8)
        results['emojis_added'] = self.db.add_emojis(emojis)
        
        # Alıntılar
        quotes = self.generate_quotes(batch_size // 8)
        results['quotes_added'] = self.db.add_quotes(quotes)
        
        return results
    
    def export_to_jsonl(self, output_dir: str, table_name: str, limit: int = 100000) -> str:
        """JSONL formatında export et"""
        output_path = Path(output_dir) / f"{table_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jsonl"
        
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        
        cursor.execute(f"SELECT * FROM {table_name} LIMIT {limit}")
        rows = cursor.fetchall()
        
        # Sütun adlarını al
        cursor.execute(f"PRAGMA table_info({table_name})")
        columns = [col[1] for col in cursor.fetchall()]
        
        # JSONL dosyası yaz
        with open(output_path, 'w', encoding='utf-8') as f:
            for row in rows:
                row_dict = dict(zip(columns, row))
                f.write(json.dumps(row_dict, ensure_ascii=False) + '\n')
        
        conn.close()
        return str(output_path)

class N8NWorkflowGenerator:
    """n8n workflow JSON üreticisi"""
    
    def __init__(self):
        self.workflow_templates = {
            'basic_automation': self.create_basic_workflow,
            'data_processing': self.create_data_processing_workflow,
            'content_generation': self.create_content_generation_workflow
        }
    
    def create_basic_workflow(self, product_type: str) -> Dict[str, Any]:
        """Temel otomasyon workflow'u"""
        return {
            "name": f"{product_type} Basic Automation",
            "nodes": [
                {
                    "parameters": {},
                    "name": "Start",
                    "type": "n8n-nodes-base.start",
                    "typeVersion": 1,
                    "position": [240, 300]
                },
                {
                    "parameters": {
                        "httpMethod": "POST",
                        "path": "webhook",
                        "responseMode": "onReceived"
                    },
                    "name": "Webhook",
                    "type": "n8n-nodes-base.webhook",
                    "typeVersion": 1,
                    "position": [460, 300]
                },
                {
                    "parameters": {
                        "values": {
                            "string": [
                                {
                                    "name": "product_type",
                                    "value": product_type
                                }
                            ]
                        }
                    },
                    "name": "Set",
                    "type": "n8n-nodes-base.set",
                    "typeVersion": 1,
                    "position": [680, 300]
                }
            ],
            "connections": {
                "Start": {
                    "main": [[{"node": "Webhook", "type": "main", "index": 0}]]
                },
                "Webhook": {
                    "main": [[{"node": "Set", "type": "main", "index": 0}]]
                }
            }
        }
    
    def create_data_processing_workflow(self, product_type: str) -> Dict[str, Any]:
        """Veri işleme workflow'u"""
        return {
            "name": f"{product_type} Data Processing",
            "nodes": [
                {
                    "parameters": {},
                    "name": "Start",
                    "type": "n8n-nodes-base.start",
                    "typeVersion": 1,
                    "position": [240, 300]
                },
                {
                    "parameters": {
                        "url": "https://api.example.com/data",
                        "options": {}
                    },
                    "name": "HTTP Request",
                    "type": "n8n-nodes-base.httpRequest",
                    "typeVersion": 1,
                    "position": [460, 300]
                },
                {
                    "parameters": {
                        "code": f"// Process data for {product_type}\nreturn items.map(item => {{\n  return {{\n    json: {{\n      ...item.json,\n      processed: true,\n      product_type: '{product_type}'\n    }}\n  }};\n}});"
                    },
                    "name": "Code",
                    "type": "n8n-nodes-base.code",
                    "typeVersion": 1,
                    "position": [680, 300]
                }
            ],
            "connections": {
                "Start": {
                    "main": [[{"node": "HTTP Request", "type": "main", "index": 0}]]
                },
                "HTTP Request": {
                    "main": [[{"node": "Code", "type": "main", "index": 0}]]
                }
            }
        }
    
    def create_content_generation_workflow(self, product_type: str) -> Dict[str, Any]:
        """İçerik üretim workflow'u"""
        return {
            "name": f"{product_type} Content Generation",
            "nodes": [
                {
                    "parameters": {},
                    "name": "Start",
                    "type": "n8n-nodes-base.start",
                    "typeVersion": 1,
                    "position": [240, 300]
                },
                {
                    "parameters": {
                        "values": {
                            "string": [
                                {
                                    "name": "prompt",
                                    "value": f"Generate content for {product_type}"
                                }
                            ]
                        }
                    },
                    "name": "Set Prompt",
                    "type": "n8n-nodes-base.set",
                    "typeVersion": 1,
                    "position": [460, 300]
                },
                {
                    "parameters": {
                        "url": "https://api.openai.com/v1/completions",
                        "authentication": "predefinedCredentialType",
                        "nodeCredentialType": "openAiApi",
                        "options": {},
                        "bodyParametersUi": {
                            "parameter": [
                                {
                                    "name": "model",
                                    "value": "text-davinci-003"
                                },
                                {
                                    "name": "prompt",
                                    "value": "={{$json.prompt}}"
                                },
                                {
                                    "name": "max_tokens",
                                    "value": "150"
                                }
                            ]
                        }
                    },
                    "name": "OpenAI",
                    "type": "n8n-nodes-base.httpRequest",
                    "typeVersion": 1,
                    "position": [680, 300]
                }
            ],
            "connections": {
                "Start": {
                    "main": [[{"node": "Set Prompt", "type": "main", "index": 0}]]
                },
                "Set Prompt": {
                    "main": [[{"node": "OpenAI", "type": "main", "index": 0}]]
                }
            }
        }
    
    def generate_workflow(self, workflow_type: str, product_type: str) -> Dict[str, Any]:
        """Workflow üret"""
        if workflow_type not in self.workflow_templates:
            workflow_type = 'basic_automation'
        
        workflow = self.workflow_templates[workflow_type](product_type)
        workflow.update({
            "active": False,
            "settings": {},
            "versionId": "1",
            "createdAt": datetime.now().isoformat(),
            "updatedAt": datetime.now().isoformat()
        })
        
        return workflow

class WorkerThread(QThread):
    """Arka plan işlemleri için worker thread"""
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, task_type: str, **kwargs):
        super().__init__()
        self.task_type = task_type
        self.kwargs = kwargs
        self.is_running = True
    
    def run(self):
        """Thread ana fonksiyonu"""
        try:
            if self.task_type == 'trend_analysis':
                self.run_trend_analysis()
            elif self.task_type == 'prompt_generation':
                self.run_prompt_generation()
            elif self.task_type == 'meta_generation':
                self.run_meta_generation()
            elif self.task_type == 'pdf_export':
                self.run_pdf_export()
            elif self.task_type == 'wneq_generation':
                self.run_wneq_generation()
        except Exception as e:
            self.error.emit(str(e))
    
    def run_trend_analysis(self):
        """Trend analizi çalıştır"""
        product_type = self.kwargs.get('product_type', '')
        self.status.emit(f"{product_type} için trend analizi başlatılıyor...")
        
        analyzer = TrendAnalyzer()
        self.progress.emit(25)
        
        keywords = analyzer.get_trend_keywords(product_type)
        self.progress.emit(75)
        
        self.status.emit(f"{len(keywords)} anahtar kelime bulundu")
        self.progress.emit(100)
        
        self.finished.emit({'keywords': keywords})
    
    def run_prompt_generation(self):
        """Prompt üretimi çalıştır"""
        product_type = self.kwargs.get('product_type', '')
        count = self.kwargs.get('count', 5)
        
        self.status.emit(f"{product_type} için prompt üretiliyor...")
        
        factory = PromptFactory()
        self.progress.emit(30)
        
        prompts = factory.generate_batch_prompts(product_type, count)
        self.progress.emit(80)
        
        # JSON olarak kaydet
        output_dir = Path("outputs") / product_type.lower().replace(" ", "_")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / f"prompts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(prompts, f, indent=2, ensure_ascii=False)
        
        self.progress.emit(100)
        self.status.emit(f"Promptlar kaydedildi: {output_file}")
        
        self.finished.emit({'prompts': prompts, 'file': str(output_file)})
    
    def run_meta_generation(self):
        """Meta üretimi çalıştır"""
        product_type = self.kwargs.get('product_type', '')
        platforms = self.kwargs.get('platforms', ['ETSY'])
        
        self.status.emit(f"{product_type} için meta veriler üretiliyor...")
        
        generator = MetaGenerator()
        results = {}
        
        for i, platform in enumerate(platforms):
            self.progress.emit(int((i + 1) / len(platforms) * 80))
            meta_data = generator.generate_meta(product_type, platform)
            results[platform] = meta_data
        
        # JSON olarak kaydet
        output_dir = Path("outputs") / product_type.lower().replace(" ", "_")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / f"meta_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        self.progress.emit(100)
        self.status.emit(f"Meta veriler kaydedildi: {output_file}")
        
        self.finished.emit({'meta': results, 'file': str(output_file)})
    
    def run_pdf_export(self):
        """PDF export çalıştır"""
        product_type = self.kwargs.get('product_type', '')
        images = self.kwargs.get('images', [])
        
        self.status.emit(f"{product_type} için PDF oluşturuluyor...")
        
        exporter = PDFExporter()
        self.progress.emit(30)
        
        output_dir = Path("outputs") / product_type.lower().replace(" ", "_")
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / f"product_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        success = exporter.create_product_pdf(product_type, images, str(output_file))
        self.progress.emit(100)
        
        if success:
            self.status.emit(f"PDF oluşturuldu: {output_file}")
            self.finished.emit({'success': True, 'file': str(output_file)})
        else:
            self.error.emit("PDF oluşturma başarısız")
    
    def run_wneq_generation(self):
        """WNEQ üretimi çalıştır"""
        batch_size = self.kwargs.get('batch_size', 50000)
        
        self.status.emit("WNEQ veritabanı başlatılıyor...")
        
        db = WNEQDatabase()
        generator = WNEQGenerator(db)
        
        self.progress.emit(20)
        self.status.emit("WNEQ verileri üretiliyor...")
        
        results = generator.generate_batch_wneq(batch_size)
        
        self.progress.emit(80)
        self.status.emit("JSONL dosyaları export ediliyor...")
        
        # Export işlemleri
        output_dir = Path("outputs") / "wneq"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        export_files = {}
        for table in ['words', 'numbers', 'emojis', 'quotes']:
            if results[f'{table}_added'] > 0:
                file_path = generator.export_to_jsonl(str(output_dir), table)
                export_files[table] = file_path
        
        self.progress.emit(100)
        self.status.emit(f"WNEQ üretimi tamamlandı. Toplam: {sum(results.values())} kayıt")
        
        self.finished.emit({'results': results, 'files': export_files})
    
    def stop(self):
        """Thread'i durdur"""
        self.is_running = False
        self.quit()
        self.wait()

class WorkerThread(QThread):
    """Background işlemler için worker thread"""
    progress = pyqtSignal(int)
    status = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, task_type, **kwargs):
        super().__init__()
        self.task_type = task_type
        self.kwargs = kwargs
        self._stop_flag = False
    
    def stop(self):
        """Thread'i durdur"""
        self._stop_flag = True
    
    def run(self):
        """Thread ana fonksiyonu"""
        try:
            if self.task_type == 'trend_analysis':
                result = self.run_trend_analysis()
            elif self.task_type == 'prompt_generation':
                result = self.run_prompt_generation()
            elif self.task_type == 'meta_generation':
                result = self.run_meta_generation()
            elif self.task_type == 'pdf_export':
                result = self.run_pdf_export()
            elif self.task_type == 'wneq_generation':
                result = self.run_wneq_generation()
            else:
                raise ValueError(f"Bilinmeyen task_type: {self.task_type}")
            
            if not self._stop_flag:
                self.finished.emit(result)
        
        except Exception as e:
            self.error.emit(str(e))
    
    def run_trend_analysis(self):
        """Trend analizi çalıştır"""
        product_type = self.kwargs.get('product_type')
        self.status.emit(f"{product_type} için trend analizi başlatılıyor...")
        
        analyzer = TrendAnalyzer()
        keywords = analyzer.get_comprehensive_trends(product_type)
        
        self.progress.emit(50)
        
        # Sonuçları kaydet
        output_dir = Path("outputs") / "trends" / slugify(product_type)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / f"trends_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'product_type': product_type,
                'keywords': keywords,
                'generated_at': datetime.now().isoformat(),
                'total_keywords': len(keywords)
            }, f, indent=2, ensure_ascii=False)
        
        self.progress.emit(100)
        self.status.emit(f"Trend analizi tamamlandı: {len(keywords)} anahtar kelime")
        
        return {'keywords': keywords, 'output_file': str(output_file)}
    
    def run_prompt_generation(self):
        """Prompt üretimi çalıştır"""
        product_type = self.kwargs.get('product_type')
        count = self.kwargs.get('count', 5)
        
        self.status.emit(f"{product_type} için {count} prompt üretiliyor...")
        
        factory = PromptFactory()
        prompts = factory.generate_prompts(product_type, count)
        
        self.progress.emit(50)
        
        # Sonuçları kaydet
        output_dir = Path("outputs") / "prompts" / slugify(product_type)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / f"prompts_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'product_type': product_type,
                'prompts': prompts,
                'generated_at': datetime.now().isoformat(),
                'total_prompts': len(prompts)
            }, f, indent=2, ensure_ascii=False)
        
        self.progress.emit(100)
        self.status.emit(f"Prompt üretimi tamamlandı: {len(prompts)} prompt")
        
        return {'prompts': prompts, 'output_file': str(output_file)}
    
    def run_meta_generation(self):
        """Meta üretimi çalıştır"""
        product_type = self.kwargs.get('product_type')
        platforms = self.kwargs.get('platforms', ['ETSY'])
        
        self.status.emit(f"{product_type} için meta veriler üretiliyor...")
        
        generator = MetaGenerator()
        meta_data = {}
        
        for i, platform in enumerate(platforms):
            if self._stop_flag:
                break
            
            meta_data[platform] = generator.generate_meta(product_type, platform)
            progress = int((i + 1) / len(platforms) * 80)
            self.progress.emit(progress)
        
        # Sonuçları kaydet
        output_dir = Path("outputs") / "meta" / slugify(product_type)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / f"meta_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({
                'product_type': product_type,
                'platforms': platforms,
                'meta_data': meta_data,
                'generated_at': datetime.now().isoformat()
            }, f, indent=2, ensure_ascii=False)
        
        self.progress.emit(100)
        self.status.emit(f"Meta üretimi tamamlandı: {len(platforms)} platform")
        
        return {'meta': meta_data, 'output_file': str(output_file)}
    
    def run_pdf_export(self):
        """PDF export çalıştır"""
        product_type = self.kwargs.get('product_type')
        images = self.kwargs.get('images', [])
        
        self.status.emit(f"{product_type} için PDF oluşturuluyor...")
        
        exporter = PDFExporter()
        
        # Görsel dosya yollarını hazırla
        image_paths = []
        assets_dir = Path("assets")
        
        for image_name in images:
            image_path = assets_dir / image_name
            if image_path.exists():
                image_paths.append(str(image_path))
        
        if not image_paths:
            raise ValueError("Geçerli görsel bulunamadı!")
        
        self.progress.emit(30)
        
        # PDF oluştur
        output_dir = Path("outputs") / "pdf" / slugify(product_type)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / f"{slugify(product_type)}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        
        exporter.create_product_pdf(
            product_type=product_type,
            image_paths=image_paths,
            output_path=str(output_file)
        )
        
        self.progress.emit(100)
        self.status.emit(f"PDF oluşturuldu: {output_file.name}")
        
        return {'pdf_file': str(output_file), 'images_used': len(image_paths)}
    
    def run_wneq_generation(self):
        """WNEQ üretimi çalıştır"""
        batch_size = self.kwargs.get('batch_size', 50000)
        
        self.status.emit(f"{batch_size:,} WNEQ kaydı üretiliyor...")
        
        db = WNEQDatabase()
        
        # Her tür için üretim
        types_to_generate = ['words', 'numbers', 'emojis', 'quotes']
        total_generated = 0
        
        for i, wneq_type in enumerate(types_to_generate):
            if self._stop_flag:
                break
            
            self.status.emit(f"{wneq_type.capitalize()} üretiliyor...")
            
            if wneq_type == 'words':
                generated = db.generate_words_batch(batch_size // 4)
            elif wneq_type == 'numbers':
                generated = db.generate_numbers_batch(batch_size // 4)
            elif wneq_type == 'emojis':
                generated = db.generate_emojis_batch(batch_size // 4)
            elif wneq_type == 'quotes':
                generated = db.generate_quotes_batch(batch_size // 4)
            
            total_generated += generated
            progress = int((i + 1) / len(types_to_generate) * 100)
            self.progress.emit(progress)
        
        self.status.emit(f"WNEQ üretimi tamamlandı: {total_generated:,} kayıt")
        
        return {'total_generated': total_generated, 'batch_size': batch_size}

class DigitalProductFactory(QMainWindow):
    """Ana uygulama sınıfı"""
    
    def __init__(self):
        super().__init__()
        self.current_product = ""
        self.worker_thread = None
        self.init_ui()
        self.init_directories()
    
    def init_directories(self):
        """Gerekli klasörleri oluştur"""
        directories = ['outputs', 'assets', 'exports']
        for directory in directories:
            Path(directory).mkdir(exist_ok=True)
    
    def init_ui(self):
        """Kullanıcı arayüzünü başlat"""
        self.setWindowTitle(f"{APP_NAME} v{VERSION}")
        self.setGeometry(100, 100, 1200, 800)
        
        # Ana widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Ana layout
        main_layout = QVBoxLayout(central_widget)
        
        # Başlık
        title_label = QLabel(f"{APP_NAME} v{VERSION}")
        title_label.setFont(QFont("Arial", 18, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #2c3e50; margin: 10px;")
        main_layout.addWidget(title_label)
        
        # Tab widget
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background-color: #f0f0f0;
            }
            QTabBar::tab {
                background-color: #e0e0e0;
                padding: 8px 16px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        
        # Sekmeleri oluştur
        self.create_trend_tab()
        self.create_prompt_tab()
        self.create_meta_tab()
        self.create_pdf_tab()
        self.create_wneq_tab()
        
        main_layout.addWidget(self.tab_widget)
        
        # Alt bar
        self.create_bottom_bar()
        main_layout.addWidget(self.bottom_frame)
        
        # Durum çubuğu
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage("Hazır")
    
    def create_trend_tab(self):
        """Trend Analizi sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Ürün seçimi
        product_group = QGroupBox("Ürün Seçimi")
        product_layout = QVBoxLayout(product_group)
        
        # Aranabilir ComboBox
        self.product_combo = QComboBox()
        self.product_combo.setEditable(True)
        self.product_combo.addItems(PRODUCT_TYPES)
        self.product_combo.setCurrentText("")
        self.product_combo.setPlaceholderText("Ürün türü seçin veya arayın...")
        self.product_combo.currentTextChanged.connect(self.on_product_changed)
        product_layout.addWidget(self.product_combo)
        
        # Trend analizi butonu
        self.trend_button = QPushButton("Trend Analizi Başlat")
        self.trend_button.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 10px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        self.trend_button.clicked.connect(self.start_trend_analysis)
        product_layout.addWidget(self.trend_button)
        
        layout.addWidget(product_group)
        
        # Trend sonuçları
        results_group = QGroupBox("Trend Anahtar Kelimeleri")
        results_layout = QVBoxLayout(results_group)
        
        self.trend_list = QListWidget()
        self.trend_list.setStyleSheet("""
            QListWidget {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                padding: 5px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #ecf0f1;
            }
            QListWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        results_layout.addWidget(self.trend_list)
        
        layout.addWidget(results_group)
        
        self.tab_widget.addTab(tab, "Trend Analizi")
    
    def create_prompt_tab(self):
        """Prompt Fabrikası sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Kontroller
        controls_group = QGroupBox("Prompt Üretim Ayarları")
        controls_layout = QGridLayout(controls_group)
        
        controls_layout.addWidget(QLabel("Seçili Ürün:"), 0, 0)
        self.prompt_product_label = QLabel("Ürün seçilmedi")
        self.prompt_product_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
        controls_layout.addWidget(self.prompt_product_label, 0, 1)
        
        controls_layout.addWidget(QLabel("Prompt Sayısı:"), 1, 0)
        self.prompt_count_spin = QSpinBox()
        self.prompt_count_spin.setRange(1, 20)
        self.prompt_count_spin.setValue(5)
        controls_layout.addWidget(self.prompt_count_spin, 1, 1)
        
        self.generate_prompts_button = QPushButton("Prompt Üret")
        self.generate_prompts_button.setStyleSheet("""
            QPushButton {
                background-color: #27ae60;
                color: white;
                border: none;
                padding: 10px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #229954;
            }
        """)
        self.generate_prompts_button.clicked.connect(self.generate_prompts)
        controls_layout.addWidget(self.generate_prompts_button, 2, 0, 1, 2)
        
        layout.addWidget(controls_group)
        
        # Prompt önizleme
        preview_group = QGroupBox("Prompt Önizleme")
        preview_layout = QVBoxLayout(preview_group)
        
        self.prompt_preview = QTextEdit()
        self.prompt_preview.setReadOnly(True)
        self.prompt_preview.setPlaceholderText("Üretilen promptlar burada görünecek...")
        preview_layout.addWidget(self.prompt_preview)
        
        layout.addWidget(preview_group)
        
        self.tab_widget.addTab(tab, "Prompt Fabrikası")
    
    def create_meta_tab(self):
        """Meta Üretimi sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Platform seçimi
        platform_group = QGroupBox("Platform Seçimi")
        platform_layout = QGridLayout(platform_group)
        
        self.platform_checkboxes = {}
        platforms = ['ETSY', 'KDP', 'GUMROAD', 'SHOPIFY']
        
        for i, platform in enumerate(platforms):
            checkbox = QCheckBox(platform)
            if platform == 'ETSY':
                checkbox.setChecked(True)
            self.platform_checkboxes[platform] = checkbox
            platform_layout.addWidget(checkbox, i // 2, i % 2)
        
        layout.addWidget(platform_group)
        
        # Meta üretim ayarları
        meta_group = QGroupBox("Meta Üretim Ayarları")
        meta_layout = QGridLayout(meta_group)
        
        meta_layout.addWidget(QLabel("Seçili Ürün:"), 0, 0)
        self.meta_product_label = QLabel("Ürün seçilmedi")
        self.meta_product_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
        meta_layout.addWidget(self.meta_product_label, 0, 1)
        
        self.generate_meta_button = QPushButton("Meta Veriler Üret")
        self.generate_meta_button.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                border: none;
                padding: 10px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #c0392b;
            }
        """)
        self.generate_meta_button.clicked.connect(self.generate_meta)
        meta_layout.addWidget(self.generate_meta_button, 1, 0, 1, 2)
        
        layout.addWidget(meta_group)
        
        # Meta önizleme
        meta_preview_group = QGroupBox("Meta Veriler Önizleme")
        meta_preview_layout = QVBoxLayout(meta_preview_group)
        
        self.meta_preview = QTextEdit()
        self.meta_preview.setReadOnly(True)
        self.meta_preview.setPlaceholderText("Üretilen meta veriler burada görünecek...")
        meta_preview_layout.addWidget(self.meta_preview)
        
        layout.addWidget(meta_preview_group)
        
        self.tab_widget.addTab(tab, "Meta Üretimi")
    
    def create_pdf_tab(self):
        """PDF Export sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Görsel seçimi
        image_group = QGroupBox("Görsel Seçimi")
        image_layout = QVBoxLayout(image_group)
        
        # Görsel listesi
        self.image_list = QListWidget()
        self.image_list.setSelectionMode(QAbstractItemView.MultiSelection)
        image_layout.addWidget(self.image_list)
        
        # Görsel yükleme butonları
        button_layout = QHBoxLayout()
        
        self.load_images_button = QPushButton("Görselleri Yükle")
        self.load_images_button.clicked.connect(self.load_images)
        button_layout.addWidget(self.load_images_button)
        
        self.refresh_images_button = QPushButton("Assets Klasörünü Tara")
        self.refresh_images_button.clicked.connect(self.refresh_images)
        button_layout.addWidget(self.refresh_images_button)
        
        image_layout.addLayout(button_layout)
        layout.addWidget(image_group)
        
        # PDF ayarları
        pdf_group = QGroupBox("PDF Ayarları")
        pdf_layout = QGridLayout(pdf_group)
        
        pdf_layout.addWidget(QLabel("Seçili Ürün:"), 0, 0)
        self.pdf_product_label = QLabel("Ürün seçilmedi")
        self.pdf_product_label.setStyleSheet("font-weight: bold; color: #2c3e50;")
        pdf_layout.addWidget(self.pdf_product_label, 0, 1)
        
        pdf_layout.addWidget(QLabel("Sayfa Boyutu:"), 1, 0)
        self.page_size_combo = QComboBox()
        self.page_size_combo.addItems(['A4', 'Letter', 'A3', 'A5'])
        pdf_layout.addWidget(self.page_size_combo, 1, 1)
        
        self.export_pdf_button = QPushButton("PDF Oluştur")
        self.export_pdf_button.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                border: none;
                padding: 10px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #8e44ad;
            }
        """)
        self.export_pdf_button.clicked.connect(self.export_pdf)
        pdf_layout.addWidget(self.export_pdf_button, 2, 0, 1, 2)
        
        layout.addWidget(pdf_group)
        
        self.tab_widget.addTab(tab, "PDF Export")
    
    def create_wneq_tab(self):
        """WNEQ & n8n sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # WNEQ ayarları
        wneq_group = QGroupBox("WNEQ Üretim Ayarları")
        wneq_layout = QGridLayout(wneq_group)
        
        wneq_layout.addWidget(QLabel("Batch Boyutu:"), 0, 0)
        self.batch_size_spin = QSpinBox()
        self.batch_size_spin.setRange(1000, 1000000)
        self.batch_size_spin.setValue(50000)
        self.batch_size_spin.setSuffix(" kayıt")
        wneq_layout.addWidget(self.batch_size_spin, 0, 1)
        
        # WNEQ türleri
        wneq_layout.addWidget(QLabel("Üretilecek Türler:"), 1, 0)
        self.wneq_types = {}
        types_layout = QHBoxLayout()
        
        for wneq_type in ['Words', 'Numbers', 'Emojis', 'Quotes']:
            checkbox = QCheckBox(wneq_type)
            checkbox.setChecked(True)
            self.wneq_types[wneq_type.lower()] = checkbox
            types_layout.addWidget(checkbox)
        
        wneq_layout.addLayout(types_layout, 1, 1)
        
        self.generate_wneq_button = QPushButton("WNEQ Üret")
        self.generate_wneq_button.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                border: none;
                padding: 10px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #e67e22;
            }
        """)
        self.generate_wneq_button.clicked.connect(self.generate_wneq)
        wneq_layout.addWidget(self.generate_wneq_button, 2, 0, 1, 2)
        
        layout.addWidget(wneq_group)
        
        # n8n workflow
        n8n_group = QGroupBox("n8n Workflow")
        n8n_layout = QVBoxLayout(n8n_group)
        
        self.generate_n8n_button = QPushButton("n8n Workflow Üret")
        self.generate_n8n_button.setStyleSheet("""
            QPushButton {
                background-color: #1abc9c;
                color: white;
                border: none;
                padding: 10px;
                font-size: 14px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #16a085;
            }
        """)
        self.generate_n8n_button.clicked.connect(self.generate_n8n_workflow)
        n8n_layout.addWidget(self.generate_n8n_button)
        
        layout.addWidget(n8n_group)
        
        # WNEQ istatistikleri
        stats_group = QGroupBox("Veritabanı İstatistikleri")
        stats_layout = QVBoxLayout(stats_group)
        
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        self.stats_text.setMaximumHeight(150)
        stats_layout.addWidget(self.stats_text)
        
        self.refresh_stats_button = QPushButton("İstatistikleri Yenile")
        self.refresh_stats_button.clicked.connect(self.refresh_wneq_stats)
        stats_layout.addWidget(self.refresh_stats_button)
        
        layout.addWidget(stats_group)
        
        self.tab_widget.addTab(tab, "WNEQ & n8n")
    
    def create_bottom_bar(self):
        """Alt çubuk oluştur"""
        self.bottom_frame = QFrame()
        self.bottom_frame.setFrameStyle(QFrame.StyledPanel)
        self.bottom_frame.setStyleSheet("""
            QFrame {
                background-color: #34495e;
                border-radius: 5px;
                padding: 5px;
            }
        """)
        
        layout = QHBoxLayout(self.bottom_frame)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                text-align: center;
                background-color: #ecf0f1;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.progress_bar)
        
        # Durum mesajı
        self.status_label = QLabel("Hazır")
        self.status_label.setStyleSheet("color: white; font-weight: bold;")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        
        # Outputs klasörü butonu
        self.open_outputs_button = QPushButton("Outputs Klasörünü Aç")
        self.open_outputs_button.setStyleSheet("""
            QPushButton {
                background-color: #2c3e50;
                color: white;
                border: 1px solid #34495e;
                padding: 8px 16px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #34495e;
            }
        """)
        self.open_outputs_button.clicked.connect(self.open_outputs_folder)
        layout.addWidget(self.open_outputs_button)
    
    def on_product_changed(self, product_name):
        """Ürün değiştiğinde çağrılır"""
        self.current_product = product_name
        self.prompt_product_label.setText(product_name or "Ürün seçilmedi")
        self.meta_product_label.setText(product_name or "Ürün seçilmedi")
        self.pdf_product_label.setText(product_name or "Ürün seçilmedi")
    
    def start_trend_analysis(self):
        """Trend analizi başlat"""
        if not self.current_product:
            QMessageBox.warning(self, "Uyarı", "Lütfen önce bir ürün seçin!")
            return
        
        self.start_worker('trend_analysis', product_type=self.current_product)
    
    def generate_prompts(self):
        """Prompt üretimi başlat"""
        if not self.current_product:
            QMessageBox.warning(self, "Uyarı", "Lütfen önce bir ürün seçin!")
            return
        
        count = self.prompt_count_spin.value()
        self.start_worker('prompt_generation', product_type=self.current_product, count=count)
    
    def generate_meta(self):
        """Meta üretimi başlat"""
        if not self.current_product:
            QMessageBox.warning(self, "Uyarı", "Lütfen önce bir ürün seçin!")
            return
        
        selected_platforms = [platform for platform, checkbox in self.platform_checkboxes.items() if checkbox.isChecked()]
        
        if not selected_platforms:
            QMessageBox.warning(self, "Uyarı", "Lütfen en az bir platform seçin!")
            return
        
        self.start_worker('meta_generation', product_type=self.current_product, platforms=selected_platforms)
    
    def load_images(self):
        """Görselleri yükle"""
        files, _ = QFileDialog.getOpenFileNames(
            self, "Görselleri Seç", "", 
            "Image Files (*.png *.jpg *.jpeg *.bmp *.gif *.tiff)"
        )
        
        if files:
            # Assets klasörüne kopyala
            assets_dir = Path("assets")
            assets_dir.mkdir(exist_ok=True)
            
            for file_path in files:
                file_name = Path(file_path).name
                target_path = assets_dir / file_name
                
                # Dosyayı kopyala
                import shutil
                shutil.copy2(file_path, target_path)
            
            self.refresh_images()
            QMessageBox.information(self, "Başarılı", f"{len(files)} görsel assets klasörüne kopyalandı.")
    
    def refresh_images(self):
        """Assets klasöründeki görselleri listele"""
        self.image_list.clear()
        
        assets_dir = Path("assets")
        if assets_dir.exists():
            image_extensions = {'.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tiff'}
            
            for file_path in assets_dir.iterdir():
                if file_path.suffix.lower() in image_extensions:
                    self.image_list.addItem(file_path.name)
    
    def export_pdf(self):
        """PDF export başlat"""
        if not self.current_product:
            QMessageBox.warning(self, "Uyarı", "Lütfen önce bir ürün seçin!")
            return
        
        selected_items = self.image_list.selectedItems()
        if not selected_items:
            QMessageBox.warning(self, "Uyarı", "Lütfen en az bir görsel seçin!")
            return
        
        images = [item.text() for item in selected_items]
        self.start_worker('pdf_export', product_type=self.current_product, images=images)
    
    def generate_wneq(self):
        """WNEQ üretimi başlat"""
        batch_size = self.batch_size_spin.value()
        self.start_worker('wneq_generation', batch_size=batch_size)
    
    def generate_n8n_workflow(self):
        """n8n workflow üret"""
        generator = N8NWorkflowGenerator()
        workflow = generator.create_basic_workflow()
        
        # JSON olarak kaydet
        output_dir = Path("outputs") / "n8n"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        output_file = output_dir / f"workflow_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
        
        QMessageBox.information(self, "Başarılı", f"n8n workflow oluşturuldu: {output_file}")
        self.status_label.setText(f"n8n workflow kaydedildi: {output_file.name}")
    
    def refresh_wneq_stats(self):
        """WNEQ istatistiklerini yenile"""
        try:
            db = WNEQDatabase()
            stats = db.get_statistics()
            
            stats_text = "WNEQ Veritabanı İstatistikleri:\n\n"
            for table, count in stats.items():
                stats_text += f"{table.capitalize()}: {count:,} kayıt\n"
            
            self.stats_text.setText(stats_text)
        except Exception as e:
            self.stats_text.setText(f"İstatistik alınamadı: {str(e)}")
    
    def open_outputs_folder(self):
        """Outputs klasörünü aç"""
        import subprocess
        import platform
        
        outputs_path = Path("outputs").absolute()
        outputs_path.mkdir(exist_ok=True)
        
        if platform.system() == "Darwin":  # macOS
            subprocess.run(["open", str(outputs_path)])
        elif platform.system() == "Windows":
            subprocess.run(["explorer", str(outputs_path)])
        else:  # Linux
            subprocess.run(["xdg-open", str(outputs_path)])
    
    def start_worker(self, task_type, **kwargs):
        """Worker thread başlat"""
        if self.worker_thread and self.worker_thread.isRunning():
            QMessageBox.warning(self, "Uyarı", "Başka bir işlem devam ediyor. Lütfen bekleyin.")
            return
        
        self.worker_thread = WorkerThread(task_type, **kwargs)
        self.worker_thread.progress.connect(self.update_progress)
        self.worker_thread.status.connect(self.update_status)
        self.worker_thread.finished.connect(self.on_worker_finished)
        self.worker_thread.error.connect(self.on_worker_error)
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        
        self.worker_thread.start()
    
    def update_progress(self, value):
        """Progress bar güncelle"""
        self.progress_bar.setValue(value)
    
    def update_status(self, message):
        """Durum mesajını güncelle"""
        self.status_label.setText(message)
        self.status_bar.showMessage(message)
    
    def on_worker_finished(self, result):
        """Worker tamamlandığında çağrılır"""
        self.progress_bar.setVisible(False)
        
        task_type = self.worker_thread.task_type
        
        if task_type == 'trend_analysis':
            self.trend_list.clear()
            for keyword in result.get('keywords', []):
                self.trend_list.addItem(keyword)
        
        elif task_type == 'prompt_generation':
            prompts_text = json.dumps(result.get('prompts', {}), indent=2, ensure_ascii=False)
            self.prompt_preview.setText(prompts_text)
        
        elif task_type == 'meta_generation':
            meta_text = json.dumps(result.get('meta', {}), indent=2, ensure_ascii=False)
            self.meta_preview.setText(meta_text)
        
        elif task_type == 'wneq_generation':
            self.refresh_wneq_stats()
    
    def on_worker_error(self, error_message):
        """Worker hata verdiğinde çağrılır"""
        self.progress_bar.setVisible(False)
        QMessageBox.critical(self, "Hata", f"İşlem sırasında hata oluştu:\n{error_message}")
        self.status_label.setText("Hata oluştu")
    
    def closeEvent(self, event):
        """Uygulama kapatılırken çağrılır"""
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.stop()
        event.accept()

def main():
    """Ana fonksiyon"""
    app = QApplication(sys.argv)
    
    # Uygulama ayarları
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName("Digital Product Factory")
    
    # Ana pencere
    window = DigitalProductFactory()
    window.show()
    
    # Başlangıç mesajı
    print(f"{APP_NAME} v{VERSION} başlatıldı!")
    print(f"Toplam {len(PRODUCT_TYPES)} ürün kategorisi yüklendi.")
    print("Outputs klasörü hazır.")
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()