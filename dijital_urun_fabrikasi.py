#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası - Digital Product Factory
PySide6 GUI tabanlı otomatik dijital ürün üretim sistemi

Özellikler:
- 70+ dijital ürün tipi desteği
- ComfyUI entegrasyonu ile görsel üretimi
- PDF export ve mockup oluşturma
- Trend analizi ve platform bazlı meta üretimi
- Etsy, KDP, Gumroad, Shopify optimizasyonu
"""

import sys
import os
import json
import requests
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any

# PyQt5 imports
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QTextEdit, QComboBox, QCheckBox, QPushButton, QProgressBar,
    QTableWidget, QTableWidgetItem, QScrollArea, QFrame, QSplitter,
    QGroupBox, QGridLayout, QMessageBox, QFileDialog, QStatusBar,
    QPlainTextEdit, QSpinBox, QSlider, QListWidget, QTreeWidget, QTreeWidgetItem
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal as Signal, QTimer, QSize
from PyQt5.QtGui import QFont, QPixmap, QPalette, QColor, QIcon

# PDF ve görsel işleme
try:
    from reportlab.pdfgen import canvas
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.units import inch
    from reportlab.lib.colors import black, white, blue
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image as RLImage
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
except ImportError:
    print("ReportLab kurulu değil. PDF özelliği çalışmayacak.")

# Trend analizi
try:
    from pytrends.request import TrendReq
except ImportError:
    print("pytrends kurulu değil. Trend analizi çalışmayacak.")

try:
    import feedparser
except ImportError:
    print("feedparser kurulu değil. RSS feed analizi çalışmayacak.")

try:
    import newspaper
except ImportError:
    print("newspaper3k kurulu değil. Haber analizi çalışmayacak.")

# Görsel işleme
try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow kurulu değil. Görsel işleme çalışmayacak.")


class TrendAnalysisWorker(QThread):
    """Trend analizi için worker thread"""
    finished = Signal(dict)
    error = Signal(str)
    progress = Signal(str)
    
    def __init__(self, sources):
        super().__init__()
        self.sources = sources
        
    def run(self):
        """Trend analizi çalıştır"""
        try:
            trends = {}
            
            if self.sources.get('pytrends', False):
                self.progress.emit("Google Trends verisi çekiliyor...")
                google_trends = self.fetch_google_trends()
                trends.update(google_trends)
                
            if self.sources.get('rss', False):
                self.progress.emit("RSS feed verisi çekiliyor...")
                rss_trends = self.fetch_rss_trends()
                trends.update(rss_trends)
                
            if self.sources.get('news', False):
                self.progress.emit("Haber verisi çekiliyor...")
                news_trends = self.fetch_news_trends()
                trends.update(news_trends)
                
            self.finished.emit(trends)
            
        except Exception as e:
            self.error.emit(str(e))
            
    def fetch_google_trends(self):
        """Google Trends verisi çek"""
        try:
            pytrends = TrendReq(hl='tr-TR', tz=180)
            
            # Popüler anahtar kelimeler
            keywords = ['digital art', 'printable', 'wall art', 'planner', 'stickers']
            pytrends.build_payload(keywords, cat=0, timeframe='today 3-m', geo='', gprop='')
            
            interest_over_time = pytrends.interest_over_time()
            trends = {}
            
            if not interest_over_time.empty:
                for keyword in keywords:
                    if keyword in interest_over_time.columns:
                        avg_interest = interest_over_time[keyword].mean()
                        trends[keyword] = {
                            'score': int(avg_interest),
                            'category': 'Google Trends',
                            'source': 'pytrends'
                        }
                        
            return trends
            
        except Exception as e:
            print(f"Google Trends hatası: {e}")
            return {}
            
    def fetch_rss_trends(self):
        """RSS feed verisi çek"""
        try:
            feeds = [
                'https://trends.google.com/trends/trendingsearches/daily/rss?geo=US',
                'https://rss.cnn.com/rss/edition.rss'
            ]
            
            trends = {}
            
            for feed_url in feeds:
                try:
                    feed = feedparser.parse(feed_url)
                    for entry in feed.entries[:10]:  # İlk 10 entry
                        title = entry.title.lower()
                        trends[title] = {
                            'score': 50,  # Varsayılan skor
                            'category': 'RSS Feed',
                            'source': 'feedparser'
                        }
                except:
                    continue
                    
            return trends
            
        except Exception as e:
            print(f"RSS feed hatası: {e}")
            return {}
            
    def fetch_news_trends(self):
        """Haber verisi çek"""
        try:
            # Basit haber trend simülasyonu
            news_keywords = [
                'artificial intelligence', 'digital marketing', 'online business',
                'creative design', 'printable products', 'digital downloads'
            ]
            
            trends = {}
            for keyword in news_keywords:
                trends[keyword] = {
                    'score': 40,  # Varsayılan skor
                    'category': 'News',
                    'source': 'newspaper3k'
                }
                
            return trends
            
        except Exception as e:
            print(f"Haber analizi hatası: {e}")
            return {}


class ImageGenerationWorker(QThread):
    """Görsel üretimi için worker thread"""
    finished = Signal(list)
    error = Signal(str)
    progress = Signal(str)
    
    def __init__(self, prompts, output_dir):
        super().__init__()
        self.prompts = prompts
        self.output_dir = output_dir
        
    def run(self):
        """Görsel üretimi çalıştır"""
        try:
            generated_images = []
            
            for i, prompt in enumerate(self.prompts):
                self.progress.emit(f"Görsel {i+1}/{len(self.prompts)} üretiliyor...")
                
                # ComfyUI API çağrısı (placeholder)
                image_path = self.generate_with_comfyui(prompt, i)
                if image_path:
                    generated_images.append(image_path)
                    
                time.sleep(1)  # API rate limiting
                
            self.finished.emit(generated_images)
            
        except Exception as e:
            self.error.emit(str(e))
            
    def generate_with_comfyui(self, prompt, index):
        """ComfyUI ile görsel üret (placeholder)"""
        try:
            # Placeholder görsel oluştur
            img = Image.new('RGB', (512, 512), color='lightblue')
            draw = ImageDraw.Draw(img)
            
            # Basit metin ekle
            try:
                font = ImageFont.load_default()
                draw.text((50, 250), f"Generated Image {index+1}", fill='black', font=font)
                draw.text((50, 280), prompt[:50], fill='darkblue', font=font)
            except:
                draw.text((50, 250), f"Generated Image {index+1}", fill='black')
                
            # Dosyayı kaydet
            filename = f"generated_image_{index+1}_{int(time.time())}.png"
            filepath = os.path.join(self.output_dir, filename)
            img.save(filepath)
            
            return filepath
            
        except Exception as e:
            print(f"Görsel üretim hatası: {e}")
            return None


class DigitalProductFactory(QMainWindow):
    """Ana uygulama sınıfı - Dijital Ürün Fabrikası"""
    
    def __init__(self):
        super().__init__()
        self.current_project = {}
        self.trends_data = {}
        self.generated_prompts = {}
        self.generated_images = []
        self.pdf_pages = []
        self.meta_data = {}
        self.logs = []
        
        # Worker threads
        self.trend_worker = None
        self.image_worker = None
        
        # Ürün tipleri listesi
        self.product_types = [
            "Minimalist Map", "Personalized Map", "Stickers", "T-Shirt Design",
            "Coloring Pages", "Coloring Book", "Sudoku Book", "Math Dokus",
            "Crossword Puzzle", "Word Search", "Kakuro", "Puzzle Subscription",
            "Wall Art Collection", "AI Influencer Content", "Frame Mockup",
            "Desk Mockup", "Tumbler Mockup", "Poster Mockup", "Invitations",
            "Business Cards", "Planner Template", "Magazine Template",
            "Social Media Template", "Calendar Template", "Invoice Template",
            "Resume Template", "Personalized Song Sheets", "Earring Cards",
            "Printable Street Signs", "Silhouette Portraits", "Halloween Portraits",
            "Typography Posters", "Canva Box Templates", "Embroidery Digitizing",
            "Spiral Text Art", "Spiral Human Photos", "Notion Templates",
            "Google Sheets Templates", "Frame Photos", "AI Art Prompt Packs",
            "Poster Prompt Packs", "Coloring Prompt Packs", "Digital Product Bundles",
            "Birthday Posters", "Custom SVG", "Custom Posters", "Cake Toppers",
            "Cupcake Toppers", "Personalized Name Prints", "Wedding Invitations",
            "WordPress Themes", "Shopify Themes", "CMS Themes", "HTML Templates",
            "PSD Templates", "Vector Clip Art", "DXF CAD Plans", "Tiny House Plans",
            "Digital Planners", "Resume Templates", "Tumbler Wraps",
            "PowerPoint Templates", "Online Course Outlines", "AI Comic Factory",
            "Sewing Patterns", "Knitting Patterns", "Crochet Patterns",
            "Embroidery Patterns", "Printable Cards", "Gift Tags",
            "Lightroom Presets", "Procreate Brushes", "Wallpapers",
            "Zoom Backgrounds", "Wrapping Paper Patterns", "To-Do Lists",
            "Budget Trackers", "Meal Planners", "Recipe Cards", "Worksheets",
            "Workbooks", "Kids Learning Materials", "Cafe Printables",
            "Restaurant Printables", "Game Assets", "RPG Visual Assets",
            "3D Print Files", "Digital Bookmarks"
        ]
        
        # Platform listesi
        self.platforms = ["Etsy", "KDP", "Gumroad", "Shopify"]
        
        self.init_ui()
        self.init_directories()
        
    def init_ui(self):
        """Kullanıcı arayüzünü başlat"""
        self.setWindowTitle("Dijital Ürün Fabrikası v1.0")
        self.setGeometry(100, 100, 1200, 800)
        
        # Ana widget ve layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Tab widget oluştur
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # Sekmeleri oluştur
        self.create_trend_analysis_tab()
        self.create_product_management_tab()
        self.create_prompt_preview_tab()
        self.create_image_generation_tab()
        self.create_pdf_export_tab()
        self.create_meta_generation_tab()
        self.create_logs_tab()
        
        # Alt durum çubuğu
        self.create_status_bar()
        
        # Stil uygula
        self.apply_styles()
        
    def create_trend_analysis_tab(self):
        """Trend Analizi sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Başlık
        title = QLabel("Trend Analizi")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Trend çekme butonu
        trend_button = QPushButton("Trendleri Çek")
        trend_button.setFixedSize(120, 40)
        trend_button.clicked.connect(self.fetch_trends)
        layout.addWidget(trend_button)
        
        # Trend verileri tablosu
        self.trends_table = QTableWidget()
        self.trends_table.setColumnCount(3)
        self.trends_table.setHorizontalHeaderLabels(["Anahtar Kelime", "Trend Skoru", "Kategori"])
        layout.addWidget(self.trends_table)
        
        # Trend kaynaklarını göster
        sources_group = QGroupBox("Trend Kaynakları")
        sources_layout = QVBoxLayout(sources_group)
        
        self.pytrends_check = QCheckBox("Google Trends (pytrends)")
        self.pytrends_check.setChecked(True)
        sources_layout.addWidget(self.pytrends_check)
        
        self.rss_check = QCheckBox("RSS Feeds (feedparser)")
        self.rss_check.setChecked(True)
        sources_layout.addWidget(self.rss_check)
        
        self.news_check = QCheckBox("Haber Siteleri (newspaper3k)")
        self.news_check.setChecked(True)
        sources_layout.addWidget(self.news_check)
        
        layout.addWidget(sources_group)
        
        self.tab_widget.addTab(tab, "Trend Analizi")
        
    def create_product_management_tab(self):
        """Ürün Yönetimi sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Başlık
        title = QLabel("Ürün Yönetimi")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Form alanları
        form_layout = QGridLayout()
        
        # Başlık girişi
        form_layout.addWidget(QLabel("Ürün Başlığı:"), 0, 0)
        self.title_input = QTextEdit()
        self.title_input.setMaximumHeight(100)
        form_layout.addWidget(self.title_input, 0, 1)
        
        # Ürün tipi seçimi
        form_layout.addWidget(QLabel("Ürün Tipi:"), 1, 0)
        self.product_type_combo = QComboBox()
        self.product_type_combo.addItems(self.product_types)
        form_layout.addWidget(self.product_type_combo, 1, 1)
        
        # Platform seçimi
        form_layout.addWidget(QLabel("Platformlar:"), 2, 0)
        platform_widget = QWidget()
        platform_layout = QHBoxLayout(platform_widget)
        
        self.platform_checks = {}
        for platform in self.platforms:
            check = QCheckBox(platform)
            self.platform_checks[platform] = check
            platform_layout.addWidget(check)
            
        form_layout.addWidget(platform_widget, 2, 1)
        
        # Üretimi başlat butonu
        start_button = QPushButton("Üretimi Başlat")
        start_button.setFixedSize(150, 40)
        start_button.clicked.connect(self.start_production)
        form_layout.addWidget(start_button, 3, 1)
        
        layout.addLayout(form_layout)
        
        # Proje durumu
        status_group = QGroupBox("Proje Durumu")
        status_layout = QVBoxLayout(status_group)
        
        self.project_status = QLabel("Proje seçilmedi")
        status_layout.addWidget(self.project_status)
        
        layout.addWidget(status_group)
        
        self.tab_widget.addTab(tab, "Ürün Yönetimi")
        
    def create_prompt_preview_tab(self):
        """Prompt Önizleme sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Başlık
        title = QLabel("Prompt Önizleme")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Prompt üret butonu
        generate_button = QPushButton("Prompt Üret")
        generate_button.setFixedSize(120, 40)
        generate_button.clicked.connect(self.generate_prompts)
        layout.addWidget(generate_button)
        
        # Prompt görüntüleme alanı
        self.prompt_display = QTextEdit()
        self.prompt_display.setReadOnly(True)
        layout.addWidget(self.prompt_display)
        
        self.tab_widget.addTab(tab, "Prompt Önizleme")
        
    def create_image_generation_tab(self):
        """Görsel Üretim sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Başlık
        title = QLabel("Görsel Üretim")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Görsel üret butonu
        generate_button = QPushButton("ComfyUI'den Görsel Üret")
        generate_button.setFixedSize(200, 40)
        generate_button.clicked.connect(self.generate_images)
        layout.addWidget(generate_button)
        
        # Görsel önizleme alanı
        scroll_area = QScrollArea()
        self.image_preview_widget = QWidget()
        self.image_preview_layout = QGridLayout(self.image_preview_widget)
        scroll_area.setWidget(self.image_preview_widget)
        scroll_area.setWidgetResizable(True)
        layout.addWidget(scroll_area)
        
        self.tab_widget.addTab(tab, "Görsel Üretim")
        
    def create_pdf_export_tab(self):
        """PDF Export sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Başlık
        title = QLabel("PDF Export")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # PDF oluştur butonu
        create_button = QPushButton("PDF Oluştur")
        create_button.setFixedSize(120, 40)
        create_button.clicked.connect(self.create_pdf)
        layout.addWidget(create_button)
        
        # PDF önizleme alanı
        self.pdf_preview = QTextEdit()
        self.pdf_preview.setReadOnly(True)
        layout.addWidget(self.pdf_preview)
        
        # Kaydet butonu
        save_button = QPushButton("PDF Kaydet")
        save_button.setFixedSize(120, 40)
        save_button.clicked.connect(self.save_pdf)
        layout.addWidget(save_button)
        
        self.tab_widget.addTab(tab, "PDF Export")
        
    def create_meta_generation_tab(self):
        """Meta Üretim sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Başlık
        title = QLabel("Meta Üretim")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Platform sekmeleri
        self.meta_tabs = QTabWidget()
        
        for platform in self.platforms:
            platform_tab = QWidget()
            platform_layout = QVBoxLayout(platform_tab)
            
            # Meta üret butonu
            generate_button = QPushButton(f"{platform} Meta Üret")
            generate_button.clicked.connect(lambda checked, p=platform: self.generate_meta(p))
            platform_layout.addWidget(generate_button)
            
            # Meta görüntüleme alanı
            meta_display = QTextEdit()
            meta_display.setReadOnly(True)
            setattr(self, f"{platform.lower()}_meta_display", meta_display)
            platform_layout.addWidget(meta_display)
            
            self.meta_tabs.addTab(platform_tab, platform)
            
        layout.addWidget(self.meta_tabs)
        
        self.tab_widget.addTab(tab, "Meta Üretim")
        
    def create_logs_tab(self):
        """Loglar sekmesi"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Başlık
        title = QLabel("Sistem Logları")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Log görüntüleme alanı
        self.log_display = QTextEdit()
        self.log_display.setReadOnly(True)
        layout.addWidget(self.log_display)
        
        # Log temizle butonu
        clear_button = QPushButton("Logları Temizle")
        clear_button.clicked.connect(self.clear_logs)
        layout.addWidget(clear_button)
        
        self.tab_widget.addTab(tab, "Loglar")
        
    def create_status_bar(self):
        """Alt durum çubuğu oluştur"""
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
        # Outputs klasörünü aç butonu
        open_outputs_button = QPushButton("Outputs Klasörünü Aç")
        open_outputs_button.clicked.connect(self.open_outputs_folder)
        self.status_bar.addPermanentWidget(open_outputs_button)
        
        self.status_bar.showMessage("Hazır")
        
    def apply_styles(self):
        """Uygulama stillerini uygula"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f0f0f0;
            }
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #e0e0e0;
                padding: 8px 16px;
                margin-right: 2px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 2px solid #0078d4;
            }
            QPushButton {
                background-color: #0078d4;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #106ebe;
            }
            QPushButton:pressed {
                background-color: #005a9e;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #c0c0c0;
                border-radius: 5px;
                margin-top: 1ex;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        
    def init_directories(self):
        """Gerekli klasörleri oluştur"""
        self.base_dir = Path.cwd()
        self.outputs_dir = self.base_dir / "outputs"
        self.assets_dir = self.base_dir / "assets"
        
        # Klasörleri oluştur
        self.outputs_dir.mkdir(exist_ok=True)
        self.assets_dir.mkdir(exist_ok=True)
        
        self.log_message("Klasörler hazırlandı")
        
    def log_message(self, message):
        """Log mesajı ekle"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.logs.append(log_entry)
        
        if hasattr(self, 'log_display'):
            self.log_display.append(log_entry)
            
        self.status_bar.showMessage(message)
        
    def fetch_trends(self):
        """Trend verilerini çek"""
        if self.trend_worker and self.trend_worker.isRunning():
            return
            
        sources = {
            'pytrends': self.pytrends_check.isChecked(),
            'rss': self.rss_check.isChecked(),
            'news': self.news_check.isChecked()
        }
        
        self.trend_worker = TrendAnalysisWorker(sources)
        self.trend_worker.finished.connect(self.on_trends_finished)
        self.trend_worker.error.connect(self.on_trends_error)
        self.trend_worker.progress.connect(self.log_message)
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # Indeterminate progress
        
        self.trend_worker.start()
        self.log_message("Trend analizi başlatıldı")
        
    def on_trends_finished(self, trends):
        """Trend analizi tamamlandığında"""
        self.trends_data = trends
        self.progress_bar.setVisible(False)
        
        # Tabloyu güncelle
        self.trends_table.setRowCount(len(trends))
        
        for row, (keyword, data) in enumerate(trends.items()):
            self.trends_table.setItem(row, 0, QTableWidgetItem(keyword))
            self.trends_table.setItem(row, 1, QTableWidgetItem(str(data['score'])))
            self.trends_table.setItem(row, 2, QTableWidgetItem(data['category']))
            
        self.log_message(f"Trend analizi tamamlandı: {len(trends)} anahtar kelime")
        
    def on_trends_error(self, error):
        """Trend analizi hatası"""
        self.progress_bar.setVisible(False)
        self.log_message(f"Trend analizi hatası: {error}")
        QMessageBox.warning(self, "Hata", f"Trend analizi hatası: {error}")
        
    def start_production(self):
        """Üretim sürecini başlat"""
        title = self.title_input.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen ürün başlığı girin")
            return
            
        product_type = self.product_type_combo.currentText()
        selected_platforms = [p for p, check in self.platform_checks.items() if check.isChecked()]
        
        if not selected_platforms:
            QMessageBox.warning(self, "Uyarı", "Lütfen en az bir platform seçin")
            return
            
        self.current_project = {
            'title': title,
            'product_type': product_type,
            'platforms': selected_platforms,
            'created_at': datetime.now().isoformat()
        }
        
        # Proje klasörü oluştur
        project_dir = self.outputs_dir / product_type / title
        project_dir.mkdir(parents=True, exist_ok=True)
        
        self.project_status.setText(f"Aktif Proje: {title} ({product_type})")
        self.log_message(f"Yeni proje başlatıldı: {title}")
        
        # Otomatik prompt üretimi
        self.generate_prompts()
        
    def generate_prompts(self):
        """Promptları üret"""
        if not self.current_project:
            QMessageBox.warning(self, "Uyarı", "Önce bir proje başlatın")
            return
            
        title = self.current_project['title']
        product_type = self.current_project['product_type']
        
        # Trend verilerinden anahtar kelimeler al
        trending_keywords = list(self.trends_data.keys())[:5] if self.trends_data else []
        
        # Ürün tipine göre prompt şablonları
        prompt_templates = {
            'Wall Art Collection': [
                "minimalist {title} wall art, clean design, modern aesthetic, high quality, printable",
                "abstract {title} poster, geometric shapes, contemporary style, digital art",
                "vintage {title} print, retro colors, classic typography, wall decoration"
            ],
            'Stickers': [
                "cute {title} sticker design, kawaii style, bright colors, vector art",
                "minimalist {title} sticker, simple line art, monochrome, clean design",
                "watercolor {title} sticker, soft colors, artistic style, hand-painted look"
            ],
            'Coloring Pages': [
                "detailed {title} coloring page, intricate patterns, black and white line art",
                "simple {title} coloring book page, kid-friendly, bold outlines",
                "mandala style {title} coloring design, symmetrical patterns, relaxing"
            ],
            'T-Shirt Design': [
                "retro {title} t-shirt graphic, centered design, transparent background, bold shapes, limited color palette, screenprint vibe, y2k aesthetic, vintage college style",
                "y2k {title} tee design, bold typography, gradient effects, nostalgic 2000s style, vector art, print-ready, 4500x5400px",
                "vintage {title} shirt design, distressed texture, retro sunset silhouette, bold outlines, solid fills, die-cut friendly",
                "90s inspired {title} graphic tee, grunge aesthetic, bold text, retro colors, transparent-friendly design",
                "nostalgic {title} t-shirt art, retro gaming style, pixel art influence, bold geometric shapes, limited colors"
            ]
        }
        
        # Varsayılan prompt şablonu
        default_templates = [
            "professional {title} design, high quality, modern style, digital art",
            "creative {title} illustration, artistic style, detailed, printable",
            "minimalist {title} graphic, clean design, contemporary, vector art"
        ]
        
        templates = prompt_templates.get(product_type, default_templates)
        
        # Promptları oluştur
        prompts = []
        for template in templates:
            prompt = template.format(title=title)
            
            # Trend anahtar kelimelerini ekle
            if trending_keywords:
                prompt += f", {', '.join(trending_keywords[:2])}"
                
            prompts.append(prompt)
            
        self.generated_prompts = {
            'prompts': prompts,
            'product_type': product_type,
            'title': title,
            'generated_at': datetime.now().isoformat()
        }
        
        # Prompt görüntüleme alanını güncelle
        prompt_text = json.dumps(self.generated_prompts, indent=2, ensure_ascii=False)
        self.prompt_display.setPlainText(prompt_text)
        
        self.log_message(f"{len(prompts)} prompt üretildi")
        
    def generate_images(self):
        """Görselleri üret"""
        if not self.generated_prompts:
            QMessageBox.warning(self, "Uyarı", "Önce prompt üretin")
            return
            
        if self.image_worker and self.image_worker.isRunning():
            return
            
        prompts = self.generated_prompts['prompts']
        
        # Çıktı klasörü
        title = self.current_project['title']
        product_type = self.current_project['product_type']
        output_dir = self.outputs_dir / product_type / title / "images"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        self.image_worker = ImageGenerationWorker(prompts, str(output_dir))
        self.image_worker.finished.connect(self.on_images_finished)
        self.image_worker.error.connect(self.on_images_error)
        self.image_worker.progress.connect(self.log_message)
        
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        
        self.image_worker.start()
        self.log_message("Görsel üretimi başlatıldı")
        
    def on_images_finished(self, images):
        """Görsel üretimi tamamlandığında"""
        self.generated_images = images
        self.progress_bar.setVisible(False)
        
        # Görselleri önizleme alanında göster
        self.update_image_preview()
        
        self.log_message(f"Görsel üretimi tamamlandı: {len(images)} görsel")
        
    def on_images_error(self, error):
        """Görsel üretimi hatası"""
        self.progress_bar.setVisible(False)
        self.log_message(f"Görsel üretimi hatası: {error}")
        QMessageBox.warning(self, "Hata", f"Görsel üretimi hatası: {error}")
        
    def update_image_preview(self):
        """Görsel önizleme alanını güncelle"""
        # Önceki widget'ları temizle
        for i in reversed(range(self.image_preview_layout.count())):
            self.image_preview_layout.itemAt(i).widget().setParent(None)
            
        # Yeni görselleri ekle
        for i, image_path in enumerate(self.generated_images):
            try:
                pixmap = QPixmap(image_path)
                if not pixmap.isNull():
                    # Görseli boyutlandır
                    scaled_pixmap = pixmap.scaled(200, 200, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    
                    label = QLabel()
                    label.setPixmap(scaled_pixmap)
                    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    label.setStyleSheet("border: 1px solid #ccc; padding: 5px;")
                    
                    row = i // 3
                    col = i % 3
                    self.image_preview_layout.addWidget(label, row, col)
                    
            except Exception as e:
                self.log_message(f"Görsel önizleme hatası: {e}")
                
    def create_pdf(self):
        """PDF oluştur"""
        if not self.current_project:
            QMessageBox.warning(self, "Uyarı", "Önce bir proje başlatın")
            return
            
        try:
            title = self.current_project['title']
            product_type = self.current_project['product_type']
            
            # PDF dosya yolu
            output_dir = self.outputs_dir / product_type / title
            pdf_path = output_dir / f"{title}.pdf"
            
            # PDF oluştur
            doc = SimpleDocTemplate(str(pdf_path), pagesize=letter)
            story = []
            styles = getSampleStyleSheet()
            
            # Başlık
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=1  # Center
            )
            story.append(Paragraph(title, title_style))
            story.append(Spacer(1, 12))
            
            # Ürün tipi
            story.append(Paragraph(f"Ürün Tipi: {product_type}", styles['Heading2']))
            story.append(Spacer(1, 12))
            
            # Görseller varsa ekle
            if self.generated_images:
                story.append(Paragraph("Üretilen Görseller:", styles['Heading2']))
                story.append(Spacer(1, 12))
                
                for img_path in self.generated_images[:3]:  # İlk 3 görsel
                    try:
                        img = RLImage(img_path, width=4*inch, height=4*inch)
                        story.append(img)
                        story.append(Spacer(1, 12))
                    except:
                        continue
                        
            # PDF'i oluştur
            doc.build(story)
            
            self.pdf_preview.setPlainText(f"PDF oluşturuldu: {pdf_path}")
            self.log_message(f"PDF oluşturuldu: {pdf_path}")
            
        except Exception as e:
            self.log_message(f"PDF oluşturma hatası: {e}")
            QMessageBox.warning(self, "Hata", f"PDF oluşturma hatası: {e}")
            
    def save_pdf(self):
        """PDF'i farklı kaydet"""
        if not self.current_project:
            QMessageBox.warning(self, "Uyarı", "Önce PDF oluşturun")
            return
            
        file_path, _ = QFileDialog.getSaveFileName(
            self, "PDF Kaydet", f"{self.current_project['title']}.pdf", "PDF Files (*.pdf)"
        )
        
        if file_path:
            try:
                # Mevcut PDF'i kopyala
                title = self.current_project['title']
                product_type = self.current_project['product_type']
                source_path = self.outputs_dir / product_type / title / f"{title}.pdf"
                
                if source_path.exists():
                    import shutil
                    shutil.copy2(source_path, file_path)
                    self.log_message(f"PDF kaydedildi: {file_path}")
                else:
                    QMessageBox.warning(self, "Uyarı", "Önce PDF oluşturun")
                    
            except Exception as e:
                self.log_message(f"PDF kaydetme hatası: {e}")
                QMessageBox.warning(self, "Hata", f"PDF kaydetme hatası: {e}")
                
    def generate_meta(self, platform):
        """Platform için meta veri üret"""
        if not self.current_project:
            QMessageBox.warning(self, "Uyarı", "Önce bir proje başlatın")
            return
            
        try:
            meta = self.meta_generate(platform)
            
            # Meta verileri görüntüle
            display_widget = getattr(self, f"{platform.lower()}_meta_display")
            meta_text = json.dumps(meta, indent=2, ensure_ascii=False)
            display_widget.setPlainText(meta_text)
            
            self.log_message(f"{platform} meta verileri üretildi")
            
        except Exception as e:
            self.log_message(f"Meta üretim hatası: {e}")
            QMessageBox.warning(self, "Hata", f"Meta üretim hatası: {e}")
            
    def meta_generate(self, platform: str) -> Dict[str, Any]:
        """Platform için meta veri üret"""
        title = self.current_project['title']
        product_type = self.current_project['product_type']
        
        # Trend verilerinden anahtar kelimeler al
        trending_keywords = list(self.trends_data.keys())[:10] if self.trends_data else []
        
        meta_templates = {
            'Etsy': {
                'title_template': "{title} | {product_type} | Digital Download | Printable",
                'description_template': """🎨 {title}

✨ What you get:
• High-resolution {product_type}
• Instant digital download
• Print-ready files
• Commercial use license

📋 File Details:
• Format: PDF, PNG
• Size: 300 DPI
• Dimensions: Various sizes included

🖨️ Perfect for:
• Home decoration
• Gift giving
• Personal projects
• Small business use

💡 How to use:
1. Purchase and download
2. Print at home or local print shop
3. Frame and enjoy!

🏷️ Tags: {keywords}

⭐ Follow our shop for more amazing designs!""",
                'keywords': ['digital download', 'printable', 'instant download', 'wall art', 'home decor']
            },
            'KDP': {
                'title_template': "{title}: {product_type} Book",
                'description_template': """Discover the joy of {title} with this beautifully designed {product_type}.

Features:
• High-quality designs
• Perfect for all skill levels
• Hours of entertainment
• Great gift idea

Whether you're looking to relax, challenge yourself, or find the perfect gift, this {product_type} delivers exactly what you need.

Keywords: {keywords}""",
                'keywords': ['puzzle book', 'activity book', 'brain games', 'entertainment', 'gift']
            },
            'Gumroad': {
                'title_template': "{title} - Premium {product_type} Collection",
                'description_template': """🚀 {title} - Professional {product_type}

📦 What's Included:
• High-resolution files
• Multiple formats (PDF, PNG, SVG)
• Commercial license included
• Bonus templates

💼 Perfect for:
• Designers
• Content creators
• Small businesses
• Personal projects

🎯 Features:
• Easy to customize
• Print-ready quality
• Instant download
• Lifetime access

🏷️ Tags: {keywords}""",
                'keywords': ['digital product', 'template', 'design', 'commercial use', 'instant download']
            },
            'Shopify': {
                'title_template': "{title} | {product_type} | Digital Product",
                'description_template': """Transform your space with {title}!

🎨 Product Details:
• Type: {product_type}
• Format: Digital download
• Quality: High-resolution
• License: Commercial use allowed

✅ What You Get:
• Instant download after purchase
• Multiple file formats
• Print-ready files
• Easy-to-follow instructions

🎯 Perfect For:
• Home decoration
• Office spaces
• Gift giving
• Resale (commercial license)

📱 How It Works:
1. Complete your purchase
2. Download your files instantly
3. Print and enjoy!

🏷️ Keywords: {keywords}""",
                'keywords': ['digital download', 'printable art', 'home decor', 'instant download', 'wall art']
            }
        }
        
        template = meta_templates.get(platform, meta_templates['Etsy'])
        
        # Anahtar kelimeleri birleştir
        all_keywords = template['keywords'] + trending_keywords[:5]
        keywords_str = ', '.join(all_keywords[:20])  # Maksimum 20 anahtar kelime
        
        # Meta verileri oluştur
        meta = {
            'title': template['title_template'].format(
                title=title,
                product_type=product_type
            )[:100],  # Platform limitleri
            'description': template['description_template'].format(
                title=title,
                product_type=product_type,
                keywords=keywords_str
            ),
            'keywords': all_keywords[:20],
            'platform': platform,
            'generated_at': datetime.now().isoformat()
        }
        
        # Meta verileri kaydet
        self.meta_data[platform] = meta
        
        return meta
        
    def clear_logs(self):
        """Logları temizle"""
        self.logs.clear()
        self.log_display.clear()
        self.log_message("Loglar temizlendi")
        
    def open_outputs_folder(self):
        """Outputs klasörünü aç"""
        try:
            import subprocess
            subprocess.run(["open", str(self.outputs_dir)])
        except Exception as e:
            self.log_message(f"Klasör açma hatası: {e}")


def main():
    """Ana fonksiyon"""
    app = QApplication(sys.argv)
    
    # Uygulama ikonunu ayarla (varsa)
    app.setApplicationName("Dijital Ürün Fabrikası")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("Digital Product Factory")
    
    # Ana pencereyi oluştur
    window = DigitalProductFactory()
    window.show()
    
    # Uygulamayı çalıştır
    sys.exit(app.exec())


if __name__ == "__main__":
    main()