#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v2.0
Kapsamlı dijital ürün üretim sistemi
"""

import sys
import os
import json
import random
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

# PyQt5 imports
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QLabel, QPushButton, QTextEdit, QComboBox, QCheckBox,
    QProgressBar, QMessageBox, QGroupBox, QGridLayout, QSplitter,
    QScrollArea, QFrame, QSpacerItem, QSizePolicy
)
from PyQt5.QtCore import (
    QThread, pyqtSignal, QTimer, Qt, QSize
)
from PyQt5.QtGui import (
    QFont, QPalette, QColor, QPixmap, QIcon
)

# Worker threads
class TrendAnalysisWorker(QThread):
    """Worker thread for trend analysis"""
    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, query: str):
        super().__init__()
        self.query = query
        self.is_cancelled = False
    
    def run(self):
        try:
            self.progress.emit("🔍 Trend analizi başlatılıyor...")
            time.sleep(1)
            
            # Simulated trend analysis
            trends = {
                'keywords': ['digital art', 'printable', 'instant download', 'wall art', 'home decor'],
                'popularity': random.randint(60, 95),
                'competition': random.choice(['Low', 'Medium', 'High']),
                'suggested_price': f"${random.randint(5, 25)}",
                'trending_colors': ['#FF6B6B', '#4ECDC4', '#45B7D1', '#96CEB4', '#FFEAA7']
            }
            
            self.progress.emit("✅ Trend analizi tamamlandı")
            self.finished.emit(trends)
            
        except Exception as e:
            self.error.emit(str(e))
    
    def cancel(self):
        self.is_cancelled = True

class PromptGenerationWorker(QThread):
    """Worker thread for prompt generation"""
    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, title: str, product_type: str):
        super().__init__()
        self.title = title
        self.product_type = product_type
        self.is_cancelled = False
    
    def run(self):
        try:
            self.progress.emit("🎨 Prompt üretimi başlatılıyor...")
            time.sleep(1)
            
            # Generate prompts based on product type
            prompts = self.generate_prompts()
            
            self.progress.emit("✅ Promptlar üretildi")
            self.finished.emit(prompts)
            
        except Exception as e:
            self.error.emit(str(e))
    
    def generate_prompts(self) -> Dict:
        """Generate prompts for different product types"""
        base_prompt = f"high quality, professional, {self.title}"
        
        prompts = {
            'main_prompt': f"{base_prompt}, detailed, vibrant colors, modern design",
            'style_variations': [
                f"{base_prompt}, minimalist style, clean lines",
                f"{base_prompt}, vintage style, retro colors",
                f"{base_prompt}, modern abstract, geometric shapes"
            ],
            'technical_specs': {
                'resolution': '4096x4096',
                'format': 'PNG',
                'color_space': 'sRGB'
            }
        }
        
        return prompts
    
    def cancel(self):
        self.is_cancelled = True

class ProductionWorker(QThread):
    """Worker thread for full production process"""
    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, title: str, product_type: str, platforms: List[str], output_dir: Path):
        super().__init__()
        self.title = title
        self.product_type = product_type
        self.platforms = platforms
        self.output_dir = output_dir
        self.is_cancelled = False
    
    def run(self):
        try:
            # Create output directory
            product_dir = self.output_dir / self.product_type / self.title
            product_dir.mkdir(parents=True, exist_ok=True)
            
            self.progress.emit("📁 Klasör yapısı oluşturuluyor...")
            time.sleep(1)
            
            self.progress.emit("🎨 Görseller üretiliyor...")
            time.sleep(2)
            
            self.progress.emit("📄 PDF oluşturuluyor...")
            time.sleep(1)
            
            self.progress.emit("📝 Meta veriler üretiliyor...")
            time.sleep(1)
            
            # Simulate file creation
            files_created = [
                f"{self.title}_main.png",
                f"{self.title}_variations.png",
                f"{self.title}_product.pdf",
                "metadata.json"
            ]
            
            result = {
                'folder': str(product_dir),
                'prompts_count': 5,
                'images_count': 8,
                'platforms': self.platforms,
                'files_created': files_created
            }
            
            self.progress.emit("✅ Üretim tamamlandı")
            self.finished.emit(result)
            
        except Exception as e:
            self.error.emit(str(e))
    
    def cancel(self):
        self.is_cancelled = True

class DigitalProductFactoryV2(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("🏭 Dijital Ürün Fabrikası v2.0")
        self.setGeometry(100, 100, 1200, 800)
        
        # Initialize variables
        self.outputs_dir = Path("outputs")
        self.outputs_dir.mkdir(exist_ok=True)
        
        # Worker threads
        self.trend_worker = None
        self.prompt_worker = None
        self.production_worker = None
        
        # Data storage
        self.current_trends = {}
        self.current_prompts = {}
        self.etsy_meta = []
        self.kdp_meta = []
        self.gumroad_meta = []
        self.shopify_meta = []
        
        # Setup UI
        self.setup_ui()
        self.apply_modern_style()
        
        # Initialize logs
        self.log_message("🚀 Dijital Ürün Fabrikası v2.0 başlatıldı")
    
    def setup_ui(self):
        """Setup the user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QVBoxLayout(central_widget)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        main_layout.addWidget(self.tab_widget)
        
        # Create tabs
        self.create_trend_analysis_tab()
        self.create_product_management_tab()
        self.create_prompt_preview_tab()
        self.create_image_generation_tab()
        self.create_pdf_export_tab()
        self.create_meta_generation_tab()
        self.create_logs_tab()
        
        # Bottom status area
        self.create_status_area(main_layout)
    
    def create_trend_analysis_tab(self):
        """Create trend analysis tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("📈 Trend Analizi")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Query input
        query_group = QGroupBox("Arama Sorgusu")
        query_layout = QVBoxLayout(query_group)
        
        self.trend_query_input = QTextEdit()
        self.trend_query_input.setPlaceholderText("Trend analizi için anahtar kelime girin...")
        self.trend_query_input.setMaximumHeight(100)
        query_layout.addWidget(self.trend_query_input)
        
        # Analyze button
        self.analyze_trends_btn = QPushButton("🔍 Trendleri Analiz Et")
        self.analyze_trends_btn.clicked.connect(self.start_trend_analysis)
        query_layout.addWidget(self.analyze_trends_btn)
        
        layout.addWidget(query_group)
        
        # Results area
        results_group = QGroupBox("Analiz Sonuçları")
        results_layout = QVBoxLayout(results_group)
        
        self.trend_results = QTextEdit()
        self.trend_results.setReadOnly(True)
        results_layout.addWidget(self.trend_results)
        
        layout.addWidget(results_group)
        
        self.tab_widget.addTab(tab, "📈 Trend Analizi")
    
    def create_product_management_tab(self):
        """Create product management tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("🛠️ Ürün Yönetimi")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Product details group
        details_group = QGroupBox("Ürün Detayları")
        details_layout = QGridLayout(details_group)
        
        # Product title
        details_layout.addWidget(QLabel("Ürün Başlığı:"), 0, 0)
        self.product_title_input = QTextEdit()
        self.product_title_input.setMaximumHeight(100)
        self.product_title_input.setPlaceholderText("Ürün başlığını girin...")
        details_layout.addWidget(self.product_title_input, 0, 1)
        
        # Product type
        details_layout.addWidget(QLabel("Ürün Tipi:"), 1, 0)
        self.product_type_combo = QComboBox()
        self.product_type_combo.addItems([
            "Minimalist Map", "Personalized Map", "Stickers", "T-Shirt Design",
            "Coloring Pages", "Coloring Book", "Puzzle Books", "Wall Art Collection",
            "AI Influencer Content", "Mockups", "Invitations", "Business Cards",
            "Templates", "Personalized Song Sheets", "Earring Cards", "Printable Street Signs",
            "Silhouette Portraits", "Typography Posters", "Canva Box Templates",
            "Embroidery Digitizing", "Spiral Text Art", "Spiral Human Photos",
            "Notion Templates", "Google Sheets Templates", "Frame Photos", "Prompt Packs",
            "Digital Product Bundles", "Birthday Posters", "Custom SVG", "Custom Posters",
            "Cake Toppers", "Cupcake Toppers", "Personalized Name Prints", "Wedding Invitations",
            "WordPress Themes", "Shopify Themes", "CMS Themes", "HTML Templates", "PSD Templates",
            "Vector Clip Art", "DXF CAD Plans", "Tiny House Plans", "Digital Planners",
            "Resumes", "Tumbler Wraps", "PowerPoint Templates", "Online Course Outlines",
            "AI Comic Factory", "Sewing Patterns", "Knitting Patterns", "Crochet Patterns",
            "Embroidery Patterns", "Printable Cards", "Labels", "Gift Tags",
            "Lightroom Presets", "Procreate Brushes", "Wallpapers", "Zoom Backgrounds",
            "Wrapping Paper Patterns", "To-Do Lists", "Budget Trackers", "Meal Planners",
            "Calendars", "Recipe Cards", "Worksheets", "Workbooks", "Kids Learning Materials",
            "Cafe Printables", "Restaurant Printables", "Game Assets", "RPG Visual Assets",
            "3D Print Files", "Digital Bookmarks"
        ])
        details_layout.addWidget(self.product_type_combo, 1, 1)
        
        layout.addWidget(details_group)
        
        # Platform selection
        platform_group = QGroupBox("Platform Seçimi")
        platform_layout = QHBoxLayout(platform_group)
        
        self.etsy_check = QCheckBox("Etsy")
        self.kdp_check = QCheckBox("KDP")
        self.gumroad_check = QCheckBox("Gumroad")
        self.shopify_check = QCheckBox("Shopify")
        
        platform_layout.addWidget(self.etsy_check)
        platform_layout.addWidget(self.kdp_check)
        platform_layout.addWidget(self.gumroad_check)
        platform_layout.addWidget(self.shopify_check)
        
        layout.addWidget(platform_group)
        
        # Production button
        self.start_production_btn = QPushButton("🚀 Tam Otomatik Üretimi Başlat")
        self.start_production_btn.clicked.connect(self.start_full_production)
        self.start_production_btn.setMinimumHeight(50)
        layout.addWidget(self.start_production_btn)
        
        # Production status
        status_group = QGroupBox("Üretim Durumu")
        status_layout = QVBoxLayout(status_group)
        
        self.production_progress = QProgressBar()
        self.production_progress.setVisible(False)
        status_layout.addWidget(self.production_progress)
        
        self.production_status = QTextEdit()
        self.production_status.setMaximumHeight(200)
        self.production_status.setReadOnly(True)
        status_layout.addWidget(self.production_status)
        
        layout.addWidget(status_group)
        
        self.tab_widget.addTab(tab, "🛠️ Ürün Yönetimi")
    
    def create_prompt_preview_tab(self):
        """Create prompt preview tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("🎨 Prompt Önizleme")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Generate prompts button
        self.generate_prompts_btn = QPushButton("🎯 Promptları Üret")
        self.generate_prompts_btn.clicked.connect(self.generate_prompts)
        layout.addWidget(self.generate_prompts_btn)
        
        # Prompts display
        self.prompts_display = QTextEdit()
        self.prompts_display.setReadOnly(True)
        layout.addWidget(self.prompts_display)
        
        self.tab_widget.addTab(tab, "🎨 Prompt Önizleme")
    
    def create_image_generation_tab(self):
        """Create image generation tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("🖼️ Görsel Üretim")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Generate images button
        self.generate_images_btn = QPushButton("🎨 ComfyUI'den Görsel Üret")
        self.generate_images_btn.clicked.connect(self.generate_images)
        layout.addWidget(self.generate_images_btn)
        
        # Preview area
        preview_group = QGroupBox("Görsel Önizleme")
        preview_layout = QVBoxLayout(preview_group)
        
        self.image_preview = QLabel("Görsel önizlemesi burada görünecek")
        self.image_preview.setAlignment(Qt.AlignCenter)
        self.image_preview.setMinimumHeight(300)
        self.image_preview.setStyleSheet("border: 2px dashed #ccc; background-color: #f9f9f9;")
        preview_layout.addWidget(self.image_preview)
        
        layout.addWidget(preview_group)
        
        self.tab_widget.addTab(tab, "🖼️ Görsel Üretim")
    
    def create_pdf_export_tab(self):
        """Create PDF export tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("📄 PDF Export")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Export button
        self.export_pdf_btn = QPushButton("📄 PDF Oluştur")
        self.export_pdf_btn.clicked.connect(self.export_pdf)
        layout.addWidget(self.export_pdf_btn)
        
        # PDF preview
        preview_group = QGroupBox("PDF Önizleme")
        preview_layout = QVBoxLayout(preview_group)
        
        self.pdf_preview = QTextEdit()
        self.pdf_preview.setReadOnly(True)
        self.pdf_preview.setPlaceholderText("PDF içeriği burada önizlenecek...")
        preview_layout.addWidget(self.pdf_preview)
        
        layout.addWidget(preview_group)
        
        self.tab_widget.addTab(tab, "📄 PDF Export")
    
    def create_meta_generation_tab(self):
        """Create meta generation tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title
        title = QLabel("📝 Meta Veri Üretimi")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        layout.addWidget(title)
        
        # Generate meta button
        self.generate_meta_btn = QPushButton("📝 Meta Verileri Üret")
        self.generate_meta_btn.clicked.connect(self.generate_metadata)
        layout.addWidget(self.generate_meta_btn)
        
        # Platform tabs
        self.meta_tabs = QTabWidget()
        
        # Etsy tab
        etsy_tab = QWidget()
        etsy_layout = QVBoxLayout(etsy_tab)
        self.etsy_meta_display = QTextEdit()
        self.etsy_meta_display.setReadOnly(True)
        etsy_layout.addWidget(self.etsy_meta_display)
        self.meta_tabs.addTab(etsy_tab, "Etsy")
        
        # KDP tab
        kdp_tab = QWidget()
        kdp_layout = QVBoxLayout(kdp_tab)
        self.kdp_meta_display = QTextEdit()
        self.kdp_meta_display.setReadOnly(True)
        kdp_layout.addWidget(self.kdp_meta_display)
        self.meta_tabs.addTab(kdp_tab, "KDP")
        
        # Gumroad tab
        gumroad_tab = QWidget()
        gumroad_layout = QVBoxLayout(gumroad_tab)
        self.gumroad_meta_display = QTextEdit()
        self.gumroad_meta_display.setReadOnly(True)
        gumroad_layout.addWidget(self.gumroad_meta_display)
        self.meta_tabs.addTab(gumroad_tab, "Gumroad")
        
        # Shopify tab
        shopify_tab = QWidget()
        shopify_layout = QVBoxLayout(shopify_tab)
        self.shopify_meta_display = QTextEdit()
        self.shopify_meta_display.setReadOnly(True)
        shopify_layout.addWidget(self.shopify_meta_display)
        self.meta_tabs.addTab(shopify_tab, "Shopify")
        
        layout.addWidget(self.meta_tabs)
        
        self.tab_widget.addTab(tab, "📝 Meta Üretim")
    
    def create_logs_tab(self):
        """Create logs tab"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        # Title and controls
        header_layout = QHBoxLayout()
        
        title = QLabel("📋 Sistem Logları")
        title.setFont(QFont("Arial", 16, QFont.Bold))
        header_layout.addWidget(title)
        
        header_layout.addStretch()
        
        self.clear_logs_btn = QPushButton("🗑️ Temizle")
        self.clear_logs_btn.clicked.connect(self.clear_logs)
        header_layout.addWidget(self.clear_logs_btn)
        
        self.export_logs_btn = QPushButton("💾 Dışa Aktar")
        self.export_logs_btn.clicked.connect(self.export_logs)
        header_layout.addWidget(self.export_logs_btn)
        
        layout.addLayout(header_layout)
        
        # Logs display
        self.logs_display = QTextEdit()
        self.logs_display.setReadOnly(True)
        layout.addWidget(self.logs_display)
        
        self.tab_widget.addTab(tab, "📋 Loglar")
    
    def create_status_area(self, main_layout):
        """Create bottom status area"""
        status_frame = QFrame()
        status_frame.setFrameStyle(QFrame.StyledPanel)
        status_layout = QHBoxLayout(status_frame)
        
        # Status label
        self.status_label = QLabel("Hazır")
        status_layout.addWidget(self.status_label)
        
        status_layout.addStretch()
        
        # Open outputs button
        self.open_outputs_btn = QPushButton("📁 Outputs Klasörünü Aç")
        self.open_outputs_btn.clicked.connect(self.open_outputs_folder)
        status_layout.addWidget(self.open_outputs_btn)
        
        main_layout.addWidget(status_frame)
    
    def apply_modern_style(self):
        """Apply modern styling to the application"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QTabWidget::pane {
                border: 1px solid #c0c0c0;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #e1e1e1;
                padding: 8px 16px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: white;
                border-bottom: 2px solid #007acc;
            }
            QPushButton {
                background-color: #007acc;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #005a9e;
            }
            QPushButton:pressed {
                background-color: #004578;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 1ex;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QTextEdit, QComboBox {
                border: 1px solid #cccccc;
                border-radius: 4px;
                padding: 4px;
            }
            QProgressBar {
                border: 1px solid #cccccc;
                border-radius: 4px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #007acc;
                border-radius: 3px;
            }
        """)
    
    def log_message(self, message: str):
        """Add message to logs"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_entry = f"[{timestamp}] {message}"
        self.logs_display.append(log_entry)
        
        # Auto-scroll to bottom
        cursor = self.logs_display.textCursor()
        cursor.movePosition(cursor.End)
        self.logs_display.setTextCursor(cursor)
        
        # Update status
        self.status_label.setText(message)
    
    def start_trend_analysis(self):
        """Start trend analysis"""
        query = self.trend_query_input.toPlainText().strip()
        if not query:
            QMessageBox.warning(self, "Uyarı", "Lütfen arama sorgusu girin!")
            return
        
        if self.trend_worker and self.trend_worker.isRunning():
            return
        
        self.log_message(f"Trend analizi başlatılıyor: {query}")
        self.analyze_trends_btn.setEnabled(False)
        self.trend_results.clear()
        
        self.trend_worker = TrendAnalysisWorker(query)
        self.trend_worker.progress.connect(self.log_message)
        self.trend_worker.finished.connect(self.trend_analysis_finished)
        self.trend_worker.error.connect(self.trend_analysis_error)
        self.trend_worker.start()
    
    def trend_analysis_finished(self, trends: Dict):
        """Handle trend analysis completion"""
        self.analyze_trends_btn.setEnabled(True)
        self.current_trends = trends
        
        # Display results
        results_text = json.dumps(trends, indent=2, ensure_ascii=False)
        self.trend_results.setPlainText(results_text)
        
        self.log_message("✅ Trend analizi tamamlandı")
    
    def trend_analysis_error(self, error: str):
        """Handle trend analysis error"""
        self.analyze_trends_btn.setEnabled(True)
        self.log_message(f"❌ Trend analizi hatası: {error}")
        QMessageBox.critical(self, "Hata", f"Trend analizi hatası:\n{error}")
    
    def generate_prompts(self):
        """Generate prompts for the product"""
        title = self.product_title_input.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen ürün başlığını girin!")
            return
        
        product_type = self.product_type_combo.currentText()
        
        if self.prompt_worker and self.prompt_worker.isRunning():
            return
        
        self.log_message(f"Prompt üretimi başlatılıyor: {title}")
        self.generate_prompts_btn.setEnabled(False)
        self.prompts_display.clear()
        
        self.prompt_worker = PromptGenerationWorker(title, product_type)
        self.prompt_worker.progress.connect(self.log_message)
        self.prompt_worker.finished.connect(self.prompt_generation_finished)
        self.prompt_worker.error.connect(self.prompt_generation_error)
        self.prompt_worker.start()
    
    def prompt_generation_finished(self, prompts: Dict):
        """Handle prompt generation completion"""
        self.generate_prompts_btn.setEnabled(True)
        self.current_prompts = prompts
        
        # Display prompts
        prompts_text = json.dumps(prompts, indent=2, ensure_ascii=False)
        self.prompts_display.setPlainText(prompts_text)
        
        self.log_message("✅ Promptlar üretildi")
    
    def prompt_generation_error(self, error: str):
        """Handle prompt generation error"""
        self.generate_prompts_btn.setEnabled(True)
        self.log_message(f"❌ Prompt üretim hatası: {error}")
        QMessageBox.critical(self, "Hata", f"Prompt üretim hatası:\n{error}")
    
    def generate_images(self):
        """Generate images using ComfyUI"""
        if not self.current_prompts:
            QMessageBox.warning(self, "Uyarı", "Önce prompt üretin!")
            return
        
        self.log_message("🎨 ComfyUI görsel üretimi simüle ediliyor...")
        self.image_preview.setText("Görsel üretiliyor... (Simülasyon)")
        
        # Simulate image generation
        QTimer.singleShot(2000, self.image_generation_finished)
    
    def image_generation_finished(self):
        """Handle image generation completion"""
        self.image_preview.setText("✅ Görseller üretildi!\n(Gerçek uygulamada burada görsel önizlemesi olacak)")
        self.log_message("✅ Görseller başarıyla üretildi")
    
    def export_pdf(self):
        """Export product as PDF"""
        title = self.product_title_input.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen ürün başlığını girin!")
            return
        
        self.log_message("📄 PDF oluşturuluyor...")
        
        # Simulate PDF creation
        pdf_content = f"""
📄 PDF İçeriği - {title}
{'='*50}

🎨 Ürün Tipi: {self.product_type_combo.currentText()}
📅 Oluşturma Tarihi: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

📋 İçerik:
- Kapak sayfası
- Ürün görselleri
- Kullanım kılavuzu
- Lisans bilgileri

✅ PDF başarıyla oluşturuldu!
        """
        
        self.pdf_preview.setPlainText(pdf_content)
        self.log_message("✅ PDF başarıyla oluşturuldu")
    
    def generate_metadata(self):
        """Generate metadata for all platforms"""
        title = self.product_title_input.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen ürün başlığını girin!")
            return
        
        self.log_message("📝 Platform meta verileri üretiliyor...")
        
        # Generate base keywords
        base_keywords = ['digital', 'printable', 'instant download', 'high quality']
        
        # Etsy metadata
        etsy_meta = {
            'title': f"{title} | Digital Download | Printable Art | Instant Download",
            'description': f"Beautiful {title} design perfect for home decor. High-quality digital file ready for instant download and printing.",
            'tags': base_keywords + ['etsy', 'wall art', 'home decor', 'printable art'],
            'price': f"${random.randint(3, 15)}",
            'category': 'Art & Collectibles'
        }
        
        self.etsy_meta_display.setPlainText(json.dumps(etsy_meta, indent=2, ensure_ascii=False))
        
        # KDP metadata
        kdp_meta = {
            'title': f"{title} - Premium Design Collection",
            'description': f"Discover the beauty of {title} with this premium design collection. Perfect for various applications.",
            'keywords': base_keywords + ['kdp', 'book', 'design', 'collection'],
            'price': f"${random.randint(8, 25)}",
            'category': 'Arts & Photography'
        }
        
        self.kdp_meta_display.setPlainText(json.dumps(kdp_meta, indent=2, ensure_ascii=False))
        
        # Gumroad metadata
        gumroad_meta = {
            'title': f"{title} | Professional Digital Asset Pack",
            'description': f"Get this amazing {title} digital asset pack. High-resolution files included with commercial license.",
            'tags': base_keywords + ['gumroad', 'digital art', 'commercial license'],
            'price': random.randint(12, 40),
            'content_rating': 'everyone'
        }
        
        self.gumroad_meta_display.setPlainText(json.dumps(gumroad_meta, indent=2, ensure_ascii=False))
        
        # Shopify metadata
        shopify_meta = {
            'title': f"{title} | Premium Digital Product | Instant Download",
            'description': f"Transform your space with {title}! High-quality digital design perfect for printing and decorating.",
            'tags': base_keywords + ['shopify', 'ecommerce', 'digital product'],
            'price': random.randint(8, 35),
            'inventory': 'unlimited'
        }
        
        self.shopify_meta_display.setPlainText(json.dumps(shopify_meta, indent=2, ensure_ascii=False))
        
        self.log_message("✅ Platform meta verileri üretildi")
    
    def start_full_production(self):
        """Start full automated production"""
        if self.production_worker and self.production_worker.isRunning():
            return
            
        title = self.product_title_input.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen ürün başlığını girin!")
            return
            
        product_type = self.product_type_combo.currentText()
        
        # Get selected platforms
        platforms = []
        if self.etsy_check.isChecked():
            platforms.append('Etsy')
        if self.kdp_check.isChecked():
            platforms.append('KDP')
        if self.gumroad_check.isChecked():
            platforms.append('Gumroad')
        if self.shopify_check.isChecked():
            platforms.append('Shopify')
            
        if not platforms:
            QMessageBox.warning(self, "Uyarı", "En az bir platform seçin!")
            return
        
        self.log_message(f"Tam otomatik üretim başlatılıyor: {title}")
        self.start_production_btn.setEnabled(False)
        self.production_progress.setVisible(True)
        self.production_progress.setRange(0, 0)  # Indeterminate
        self.production_status.clear()
        self.production_status.append("🚀 Tam otomatik üretim başlatılıyor...")
        
        self.production_worker = ProductionWorker(title, product_type, platforms, self.outputs_dir)
        self.production_worker.progress.connect(self.update_production_status)
        self.production_worker.finished.connect(self.production_finished)
        self.production_worker.error.connect(self.production_error)
        self.production_worker.start()
    
    def update_production_status(self, message: str):
        """Update production status"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.production_status.append(f"[{timestamp}] {message}")
        
        # Auto-scroll to bottom
        cursor = self.production_status.textCursor()
        cursor.movePosition(cursor.End)
        self.production_status.setTextCursor(cursor)
    
    def production_finished(self, result: Dict):
        """Handle production completion"""
        self.start_production_btn.setEnabled(True)
        self.production_progress.setVisible(False)
        
        self.production_status.append("═" * 40)
        self.production_status.append("🎉 TAM OTOMATİK ÜRETİM TAMAMLANDI!")
        self.production_status.append(f"📁 Klasör: {result['folder']}")
        self.production_status.append(f"📝 Prompt Sayısı: {result['prompts_count']}")
        self.production_status.append(f"🖼️ Görsel Sayısı: {result['images_count']}")
        self.production_status.append(f"🌐 Platformlar: {', '.join(result['platforms'])}")
        self.production_status.append("📋 Oluşturulan Dosyalar:")
        for file in result['files_created']:
            self.production_status.append(f"   • {file}")
        
        self.log_message("✅ Tam otomatik üretim tamamlandı")
        
        # Show completion message
        QMessageBox.information(
            self, 
            "Üretim Tamamlandı", 
            f"🎉 Tam otomatik üretim başarıyla tamamlandı!\n\n📁 Klasör: {result['folder']}\n📝 {result['prompts_count']} prompt üretildi\n🖼️ {result['images_count']} görsel oluşturuldu\n🌐 {len(result['platforms'])} platform için meta veri hazırlandı"
        )
    
    def production_error(self, error: str):
        """Handle production error"""
        self.start_production_btn.setEnabled(True)
        self.production_progress.setVisible(False)
        self.production_status.append(f"❌ Üretim hatası: {error}")
        self.log_message(f"❌ Üretim hatası: {error}")
        
        QMessageBox.critical(self, "Üretim Hatası", f"Hata oluştu:\n{error}")
    
    def clear_logs(self):
        """Clear logs display"""
        self.logs_display.clear()
        self.logs_display.append("🚀 Dijital Ürün Fabrikası v2.0 - Loglar temizlendi")
        self.logs_display.append("─" * 50)
    
    def export_logs(self):
        """Export logs to file"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_file = self.outputs_dir / f"logs_{timestamp}.txt"
        
        try:
            with open(log_file, 'w', encoding='utf-8') as f:
                f.write(self.logs_display.toPlainText())
            
            self.log_message(f"📄 Loglar dışa aktarıldı: {log_file}")
            QMessageBox.information(self, "Başarılı", f"Loglar başarıyla dışa aktarıldı:\n{log_file}")
        except Exception as e:
            self.log_message(f"❌ Log dışa aktarma hatası: {str(e)}")
            QMessageBox.critical(self, "Hata", f"Log dışa aktarma hatası:\n{str(e)}")
    
    def open_outputs_folder(self):
        """Open the outputs folder in file explorer"""
        import subprocess
        import platform
        
        try:
            if platform.system() == 'Darwin':  # macOS
                subprocess.run(['open', str(self.outputs_dir)])
            elif platform.system() == 'Windows':  # Windows
                subprocess.run(['explorer', str(self.outputs_dir)])
            else:  # Linux
                subprocess.run(['xdg-open', str(self.outputs_dir)])
                
            self.log_message(f"📁 Outputs klasörü açıldı: {self.outputs_dir.absolute()}")
        except Exception as e:
            self.log_message(f"❌ Klasör açma hatası: {str(e)}")
            QMessageBox.warning(self, "Hata", f"Klasör açılamadı: {str(e)}")
    
    def closeEvent(self, event):
        """Handle application close"""
        # Check if any workers are running
        workers_running = []
        if self.trend_worker and self.trend_worker.isRunning():
            workers_running.append("Trend Analizi")
        if self.prompt_worker and self.prompt_worker.isRunning():
            workers_running.append("Prompt Üretimi")
        if self.production_worker and self.production_worker.isRunning():
            workers_running.append("Üretim Süreci")
        
        if workers_running:
            reply = QMessageBox.question(
                self, 
                'Çıkış', 
                f'Şu işlemler devam ediyor: {", ".join(workers_running)}\nÇıkmak istediğinizden emin misiniz?',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                # Cancel all workers
                if self.production_worker:
                    self.production_worker.cancel()
                
                # Wait for workers to finish
                for worker in [self.trend_worker, self.prompt_worker, self.production_worker]:
                    if worker and worker.isRunning():
                        worker.wait(3000)  # Wait up to 3 seconds
                
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


def main():
    """Main application entry point"""
    app = QApplication(sys.argv)
    
    # Set application properties
    app.setApplicationName("Dijital Ürün Fabrikası v2.0")
    app.setApplicationVersion("2.0")
    app.setOrganizationName("Digital Factory")
    
    # Create and show main window
    window = DigitalProductFactoryV2()
    window.show()
    
    # Start event loop
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()