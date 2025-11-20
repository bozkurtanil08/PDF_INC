#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v2.0 - Ana Uygulama
PyQt5 GUI ile 7 sekmeli masaüstü uygulaması
"""

import sys
import asyncio
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QTabWidget, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTextEdit, QComboBox, QCheckBox, QSpinBox,
    QProgressBar, QListWidget, QListWidgetItem, QGroupBox, QFormLayout,
    QScrollArea, QSplitter, QFileDialog, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView, QFrame, QGridLayout, QSlider
)
from PyQt6.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QSize, pyqtSlot, QObject, QRunnable,
    QThreadPool, QMutex, QWaitCondition
)
from PyQt6.QtGui import QFont, QPixmap, QIcon, QPalette, QColor, QTextCursor

from loguru import logger

import settings
from storage import StateManager, OutputManager
from trend import TrendAnalyzer, TrendAnalysisRequest
from prompts import PromptGenerator, PromptGenerationRequest
from image_gen import ImageGenerator, ImageGenerationRequest
from pdf_export import PDFExporter, PDFExportRequest
from meta_gen import MetaGenerator, MetaGenerationRequest, Platform, ProductType
from pipelines import PipelineManager, PipelineRequest, PipelineState, PipelineStatus
from ollama_client import OllamaClient


class AsyncWorker(QThread):
    """Async işlemler için PyQt6 uyumlu worker"""
    
    # PyQt6 sinyalleri
    finished_signal = pyqtSignal(object)  # Başarılı sonuç için
    error_signal = pyqtSignal(Exception)  # Hata için
    
    def __init__(self, coro, parent=None):
        super().__init__(parent)
        self.coro = coro
        self.loop = None
        self.result = None
    
    def run(self):
        """Thread'de async işlemi çalıştır"""
        try:
            # Yeni event loop oluştur
            self.loop = asyncio.new_event_loop()
            asyncio.set_event_loop(self.loop)
            
            # Coroutine'i çalıştır
            self.result = self.loop.run_until_complete(self.coro)
            
            # Başarılı sonucu sinyal ile gönder
            self.finished_signal.emit(self.result)
                
        except Exception as e:
            logger.error(f"AsyncWorker hatası: {e}")
            # Hatayı sinyal ile gönder
            self.error_signal.emit(e)
        
        finally:
            if self.loop:
                try:
                    self.loop.close()
                except:
                    pass


class LogHandler(QObject):
    """Log mesajları için sinyal handler"""
    log_signal = pyqtSignal(str)
    
    def __init__(self):
        super().__init__()
        self.setup_logger()
    
    def setup_logger(self):
        """Logger'ı ayarla"""
        # Mevcut handler'ları temizle
        logger.remove()
        
        # Dosya handler
        log_file = settings.LOGS_DIR / "fabrika.log"
        log_file.parent.mkdir(parents=True, exist_ok=True)
        
        logger.add(
            log_file,
            rotation="1 MB",
            retention=5,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}",
            level="DEBUG"
        )
        
        # GUI handler
        logger.add(
            self.emit_log,
            format="{time:HH:mm:ss} | {level} | {message}",
            level="INFO"
        )
    
    def emit_log(self, message):
        """Log mesajını GUI'ye gönder"""
        self.log_signal.emit(message)


class TrendAnalysisTab(QWidget):
    """Trend Analizi sekmesi"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.trend_analyzer = TrendAnalyzer()
        self.setup_ui()
    
    def setup_ui(self):
        """UI'yi ayarla"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("📊 Trend Analizi")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Otomatik analiz bilgi paneli
        info_group = QGroupBox("🤖 Otomatik Trend Analizi")
        info_layout = QVBoxLayout()
        
        # Açıklama
        desc_label = QLabel(
            "Bu sistem tamamen otomatiktir. Sadece 'Trendleri Araştır' düğmesine basın.\n\n"
            "Sistem otomatik olarak:\n"
            "• Popüler trend anahtar kelimelerini araştıracak\n"
            "• En iyi performans gösteren kategorileri belirleyecek\n"
            "• Uygun ürün tiplerini seçecek\n"
            "• Trend verilerine dayalı içerik önerileri sunacak\n\n"
            "Hiçbir manuel giriş gerektirmez!"
        )
        desc_label.setStyleSheet(
            "color: #333; "
            "font-size: 14px; "
            "line-height: 1.6; "
            "padding: 15px; "
            "background-color: #f0f8ff; "
            "border: 1px solid #2196F3; "
            "border-radius: 8px;"
        )
        desc_label.setWordWrap(True)
        info_layout.addWidget(desc_label)
        
        info_group.setLayout(info_layout)
        layout.addWidget(info_group)
        
        # Butonlar
        button_layout = QHBoxLayout()
        
        self.analyze_btn = QPushButton("🚀 Trendleri Araştır (Otomatik)")
        self.analyze_btn.clicked.connect(self.analyze_trends)
        self.analyze_btn.setStyleSheet(
            "QPushButton { "
            "background-color: #4CAF50; "
            "color: white; "
            "font-size: 14px; "
            "font-weight: bold; "
            "padding: 12px 24px; "
            "border: none; "
            "border-radius: 6px; "
            "} "
            "QPushButton:hover { "
            "background-color: #45a049; "
            "} "
            "QPushButton:disabled { "
            "background-color: #cccccc; "
            "}"
        )
        button_layout.addWidget(self.analyze_btn)
        
        self.clear_btn = QPushButton("🗑️ Temizle")
        self.clear_btn.clicked.connect(self.clear_results)
        button_layout.addWidget(self.clear_btn)
        
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Sonuçlar
        results_group = QGroupBox("Analiz Sonuçları")
        results_layout = QVBoxLayout()
        
        self.results_list = QListWidget()
        self.results_list.setMinimumHeight(300)
        results_layout.addWidget(self.results_list)
        
        # İstatistikler
        stats_layout = QHBoxLayout()
        
        self.total_trends_label = QLabel("Toplam Trend: 0")
        stats_layout.addWidget(self.total_trends_label)
        
        self.analysis_time_label = QLabel("Analiz Süresi: 0s")
        stats_layout.addWidget(self.analysis_time_label)
        
        stats_layout.addStretch()
        results_layout.addLayout(stats_layout)
        
        results_group.setLayout(results_layout)
        layout.addWidget(results_group)
        
        self.setLayout(layout)
    
    def analyze_trends(self):
        """Otomatik trend analizini başlat - AsyncFetcher ile güçlendirilmiş"""
        # UI'yi devre dışı bırak
        self.analyze_btn.setEnabled(False)
        self.analyze_btn.setText("🔄 AsyncFetcher ile araştırılıyor...")
        
        # Sonuçları temizle
        self.results_list.clear()
        self.total_trends_label.setText("Toplam Trend: AsyncFetcher ile analiz ediliyor...")
        self.analysis_time_label.setText("Analiz Süresi: Hesaplanıyor...")
        
        # AsyncFetcher ile güçlendirilmiş trend analizi
        # Wikipedia API, RSS feeds, Reddit ve Pinterest'ten eşzamanlı veri çekme
        
        # Async worker ile çalıştır - PyQt6 signal/slot sistemi
        self.worker = AsyncWorker(
            self.trend_analyzer.analyze_all_trends(),  # AsyncFetcher entegrasyonu ile
            parent=self
        )
        
        # Sinyalleri bağla
        self.worker.finished_signal.connect(self.on_analysis_complete)
        self.worker.error_signal.connect(self.on_analysis_error)
        
        # Thread'i başlat
        self.worker.start()
    
    def on_analysis_complete(self, result):
        """AsyncFetcher ile analiz tamamlandığında"""
        # UI'yi etkinleştir
        self.analyze_btn.setEnabled(True)
        self.analyze_btn.setText("🚀 AsyncFetcher ile Trendleri Araştır")
        
        # TrendAnalysisResult'ta success attribute'u yok, direkt sonuçları kontrol et
        if result and hasattr(result, 'trends') and result.trends:
            # Sonuçları göster
            self.results_list.clear()
            
            # Trend listesi
            for trend in result.trends:
                # TrendItem objesi olduğu için attribute'lara direkt erişim
                keyword = getattr(trend, 'keyword', 'N/A')
                score = getattr(trend, 'score', 0)
                source = getattr(trend, 'source', '')
                category = getattr(trend, 'category', '')
                
                item_text = f"🔥 {keyword} (Skor: {score:.2f})"
                if source:
                    item_text += f" - {source}"
                if category:
                    item_text += f" [{category}]"
                
                item = QListWidgetItem(item_text)
                self.results_list.addItem(item)
            
            # Otomatik belirlenen kategoriler
            if hasattr(result, 'best_categories') and result.best_categories:
                categories_item = QListWidgetItem(f"🎯 En İyi Kategoriler: {', '.join(result.best_categories[:3])}")
                categories_item.setBackground(QColor(240, 248, 255))  # Açık mavi arkaplan
                self.results_list.addItem(categories_item)
            
            # Önerilen ürün tipi
            if hasattr(result, 'recommended_product_type') and result.recommended_product_type:
                product_item = QListWidgetItem(f"💡 Önerilen Ürün Tipi: {result.recommended_product_type}")
                product_item.setBackground(QColor(240, 255, 240))  # Açık yeşil arkaplan
                self.results_list.addItem(product_item)
            
            # Otomatik prompt'lar
            if hasattr(result, 'auto_generated_prompts') and result.auto_generated_prompts:
                prompt_header = QListWidgetItem("✨ Otomatik Oluşturulan Prompt'lar:")
                prompt_header.setBackground(QColor(255, 248, 220))  # Açık sarı arkaplan
                self.results_list.addItem(prompt_header)
                
                for i, prompt in enumerate(result.auto_generated_prompts[:3], 1):
                    prompt_item = QListWidgetItem(f"   {i}. {prompt[:100]}...")
                    prompt_item.setBackground(QColor(255, 252, 240))  # Çok açık sarı
                    self.results_list.addItem(prompt_item)
            
            # İstatistikleri güncelle
            self.total_trends_label.setText(f"Toplam Trend: {len(result.trends)}")
            self.analysis_time_label.setText(f"Analiz Süresi: {result.analysis_time:.1f}s")
            
            # AsyncFetcher ile gelişmiş log mesajı
            product_type_info = result.recommended_product_type if hasattr(result, 'recommended_product_type') else 'N/A'
            logger.success(f"✅ AsyncFetcher ile trend analizi tamamlandı: {len(result.trends)} trend, {product_type_info} ürün tipi")
        else:
            # Sonuç boş veya hatalı ise
            self.results_list.clear()
            error_item = QListWidgetItem("❌ Trend analizi sonucu alınamadı")
            self.results_list.addItem(error_item)
            logger.warning("⚠️ Trend analizi sonucu boş veya hatalı")
    
    def on_analysis_error(self, error):
        """AsyncFetcher analiz hatası"""
        self.analyze_btn.setEnabled(True)
        self.analyze_btn.setText("🚀 AsyncFetcher ile Trendleri Araştır")
        
        QMessageBox.critical(self, "Hata", f"AsyncFetcher trend analizi hatası: {str(error)}")
        logger.error(f"❌ AsyncFetcher trend analizi hatası: {error}")
    
    def clear_results(self):
        """Sonuçları temizle"""
        self.results_list.clear()
        self.total_trends_label.setText("Toplam Trend: 0")
        self.analysis_time_label.setText("Analiz Süresi: 0s")


class ProductManagementTab(QWidget):
    """Ürün Yönetimi sekmesi"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.pipeline_manager = PipelineManager()
        self.current_pipeline = None
        self.setup_ui()
        self.setup_pipeline_callbacks()
    
    def setup_ui(self):
        """UI'yi ayarla"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("🎯 Ürün Yönetimi")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Ürün bilgileri
        product_group = QGroupBox("Ürün Bilgileri")
        product_layout = QFormLayout()
        
        self.title_input = QTextEdit()
        self.title_input.setMaximumHeight(80)
        self.title_input.setPlaceholderText("Ürün başlığını girin (çok satır desteklenir)")
        product_layout.addRow("Ürün Başlığı:", self.title_input)
        
        self.type_combo = QComboBox()
        self.type_combo.addItems([pt.value for pt in ProductType])
        product_layout.addRow("Ürün Tipi:", self.type_combo)
        
        self.description_input = QTextEdit()
        self.description_input.setMaximumHeight(100)
        self.description_input.setPlaceholderText("Ürün açıklaması (opsiyonel)")
        product_layout.addRow("Açıklama:", self.description_input)
        
        self.keywords_input = QLineEdit()
        self.keywords_input.setPlaceholderText("Anahtar kelimeler (virgülle ayırın)")
        product_layout.addRow("Anahtar Kelimeler:", self.keywords_input)
        
        self.audience_input = QLineEdit()
        self.audience_input.setPlaceholderText("Hedef kitle")
        product_layout.addRow("Hedef Kitle:", self.audience_input)
        
        product_group.setLayout(product_layout)
        layout.addWidget(product_group)
        
        # Platform seçimi
        platform_group = QGroupBox("Platform Seçimi")
        platform_layout = QGridLayout()
        
        self.platform_checkboxes = {}
        for i, platform in enumerate(Platform):
            checkbox = QCheckBox(platform.value)
            self.platform_checkboxes[platform] = checkbox
            platform_layout.addWidget(checkbox, i // 2, i % 2)
        
        platform_group.setLayout(platform_layout)
        layout.addWidget(platform_group)
        
        # Üretim ayarları
        settings_group = QGroupBox("Üretim Ayarları")
        settings_layout = QFormLayout()
        
        self.use_trends_checkbox = QCheckBox("Trend analizini kullan")
        self.use_trends_checkbox.setChecked(True)
        settings_layout.addRow(self.use_trends_checkbox)
        
        self.image_count_spin = QSpinBox()
        self.image_count_spin.setRange(1, 20)
        self.image_count_spin.setValue(5)
        settings_layout.addRow("Görsel Sayısı:", self.image_count_spin)
        
        self.pdf_format_combo = QComboBox()
        self.pdf_format_combo.addItems(["A4", "A3", "A2", "Letter", "18x24"])
        settings_layout.addRow("PDF Formatı:", self.pdf_format_combo)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        # Ana buton
        self.start_btn = QPushButton("🚀 Tam Otomatik Üretimi Başlat")
        self.start_btn.setMinimumHeight(50)
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
            QPushButton:disabled {
                background-color: #cccccc;
            }
        """)
        self.start_btn.clicked.connect(self.start_full_pipeline)
        layout.addWidget(self.start_btn)
        
        # Durum alanı
        status_group = QGroupBox("Durum")
        status_layout = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        status_layout.addWidget(self.progress_bar)
        
        self.status_text = QTextEdit()
        self.status_text.setMaximumHeight(150)
        self.status_text.setReadOnly(True)
        status_layout.addWidget(self.status_text)
        
        # Kontrol butonları
        control_layout = QHBoxLayout()
        
        self.pause_btn = QPushButton("⏸️ Duraklat")
        self.pause_btn.setEnabled(False)
        self.pause_btn.clicked.connect(self.pause_pipeline)
        control_layout.addWidget(self.pause_btn)
        
        self.resume_btn = QPushButton("▶️ Devam Et")
        self.resume_btn.setEnabled(False)
        self.resume_btn.clicked.connect(self.resume_pipeline)
        control_layout.addWidget(self.resume_btn)
        
        self.cancel_btn = QPushButton("🛑 İptal Et")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self.cancel_pipeline)
        control_layout.addWidget(self.cancel_btn)
        
        control_layout.addStretch()
        status_layout.addLayout(control_layout)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        self.setLayout(layout)
    
    def setup_pipeline_callbacks(self):
        """Pipeline callback'lerini ayarla"""
        self.pipeline_manager.event_handler.register_callback(
            'pipeline_started', self.on_pipeline_started
        )
        self.pipeline_manager.event_handler.register_callback(
            'pipeline_completed', self.on_pipeline_completed
        )
        self.pipeline_manager.event_handler.register_callback(
            'pipeline_failed', self.on_pipeline_failed
        )
        self.pipeline_manager.event_handler.register_callback(
            'progress_updated', self.on_progress_updated
        )
        self.pipeline_manager.event_handler.register_callback(
            'stage_started', self.on_stage_started
        )
        self.pipeline_manager.event_handler.register_callback(
            'stage_completed', self.on_stage_completed
        )
    
    def start_full_pipeline(self):
        """Tam otomatik pipeline'ı başlat"""
        # Validasyon
        title = self.title_input.toPlainText().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen ürün başlığını girin.")
            return
        
        selected_platforms = [p for p, cb in self.platform_checkboxes.items() if cb.isChecked()]
        if not selected_platforms:
            QMessageBox.warning(self, "Uyarı", "Lütfen en az bir platform seçin.")
            return
        
        # Pipeline isteği oluştur
        keywords = [k.strip() for k in self.keywords_input.text().split(',') if k.strip()]
        
        request = PipelineRequest(
            product_title=title,
            product_type=ProductType(self.type_combo.currentText()),
            platforms=selected_platforms,
            description=self.description_input.toPlainText().strip(),
            keywords=keywords,
            target_audience=self.audience_input.text().strip(),
            use_trends=self.use_trends_checkbox.isChecked(),
            image_count=self.image_count_spin.value(),
            pdf_format=self.pdf_format_combo.currentText()
        )
        
        # UI'yi güncelle
        self.start_btn.setEnabled(False)
        self.start_btn.setText("🔄 Pipeline başlatılıyor...")
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.pause_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        
        # Pipeline'ı başlat
        worker = AsyncWorker(
            self.pipeline_manager.start_pipeline(request),
            callback=self.on_pipeline_result,
            error_callback=self.on_pipeline_error
        )
        
        QThreadPool.globalInstance().start(worker)
    
    def pause_pipeline(self):
        """Pipeline'ı duraklat"""
        if self.current_pipeline:
            worker = AsyncWorker(
                self.pipeline_manager.pause_pipeline(self.current_pipeline.pipeline_id)
            )
            QThreadPool.globalInstance().start(worker)
    
    def resume_pipeline(self):
        """Pipeline'ı devam ettir"""
        if self.current_pipeline:
            worker = AsyncWorker(
                self.pipeline_manager.resume_pipeline(self.current_pipeline.pipeline_id),
                callback=self.on_pipeline_result,
                error_callback=self.on_pipeline_error
            )
            QThreadPool.globalInstance().start(worker)
    
    def cancel_pipeline(self):
        """Pipeline'ı iptal et"""
        if self.current_pipeline:
            worker = AsyncWorker(
                self.pipeline_manager.cancel_pipeline(self.current_pipeline.pipeline_id)
            )
            QThreadPool.globalInstance().start(worker)
    
    def on_pipeline_started(self, pipeline_state):
        """Pipeline başladığında"""
        self.current_pipeline = pipeline_state
        self.add_status_message(f"🚀 Pipeline başlatıldı: {pipeline_state.request.product_title}")
    
    def on_pipeline_completed(self, pipeline_state):
        """Pipeline tamamlandığında"""
        self.progress_bar.setValue(100)
        self.add_status_message(f"🏁 Pipeline tamamlandı! Çıktı dizini: {pipeline_state.output_directory}")
        self.reset_ui()
        
        # Başarı mesajı
        QMessageBox.information(
            self, "Başarılı", 
            f"Ürün başarıyla oluşturuldu!\n\nÇıktı dizini: {pipeline_state.output_directory}\n"
            f"Toplam dosya: {len(pipeline_state.all_output_files)}\n"
            f"Süre: {pipeline_state.total_duration:.1f} saniye"
        )
    
    def on_pipeline_failed(self, pipeline_state, error_message):
        """Pipeline başarısız olduğunda"""
        self.add_status_message(f"❌ Pipeline başarısız: {error_message}")
        
        if pipeline_state.is_resumable():
            self.resume_btn.setEnabled(True)
            self.add_status_message("🔄 Pipeline devam ettirilebilir.")
        else:
            self.reset_ui()
    
    def on_progress_updated(self, pipeline_state):
        """İlerleme güncellendiğinde"""
        self.progress_bar.setValue(int(pipeline_state.progress_percentage))
    
    def on_stage_started(self, pipeline_state, stage):
        """Aşama başladığında"""
        self.add_status_message(f"🔄 Aşama başlatıldı: {stage.value}")
    
    def on_stage_completed(self, pipeline_state, stage, stage_result):
        """Aşama tamamlandığında"""
        self.add_status_message(f"✅ Aşama tamamlandı: {stage.value} ({stage_result.duration:.1f}s)")
    
    def on_pipeline_result(self, result):
        """Pipeline sonucu"""
        self.current_pipeline = result
    
    def on_pipeline_error(self, error):
        """Pipeline hatası"""
        self.add_status_message(f"❌ Pipeline hatası: {str(error)}")
        self.reset_ui()
        
        QMessageBox.critical(self, "Hata", f"Pipeline hatası: {str(error)}")
    
    def add_status_message(self, message):
        """Durum mesajı ekle"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_message = f"[{timestamp}] {message}"
        
        self.status_text.append(formatted_message)
        
        # En alta kaydır
        cursor = self.status_text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.status_text.setTextCursor(cursor)
    
    def reset_ui(self):
        """UI'yi sıfırla"""
        self.start_btn.setEnabled(True)
        self.start_btn.setText("🚀 Tam Otomatik Üretimi Başlat")
        self.progress_bar.setVisible(False)
        self.pause_btn.setEnabled(False)
        self.resume_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.current_pipeline = None


class PromptPreviewTab(QWidget):
    """Prompt Önizleme sekmesi"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.prompt_generator = PromptGenerator()
        self.setup_ui()
    
    def setup_ui(self):
        """UI'yi ayarla"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("📝 Prompt Önizleme")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Sol panel - Ayarlar
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Prompt ayarları
        settings_group = QGroupBox("Prompt Ayarları")
        settings_layout = QFormLayout()
        
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Ürün başlığı")
        settings_layout.addRow("Başlık:", self.title_input)
        
        self.type_combo = QComboBox()
        self.type_combo.addItems([pt.value for pt in ProductType])
        settings_layout.addRow("Ürün Tipi:", self.type_combo)
        
        self.platform_combo = QComboBox()
        self.platform_combo.addItems([p.value for p in Platform])
        settings_layout.addRow("Platform:", self.platform_combo)
        
        self.keywords_input = QLineEdit()
        self.keywords_input.setPlaceholderText("Anahtar kelimeler")
        settings_layout.addRow("Kelimeler:", self.keywords_input)
        
        settings_group.setLayout(settings_layout)
        left_layout.addWidget(settings_group)
        
        # Butonlar
        self.generate_btn = QPushButton("🎯 Prompt Üret")
        self.generate_btn.clicked.connect(self.generate_prompts)
        left_layout.addWidget(self.generate_btn)
        
        self.clear_btn = QPushButton("🗑️ Temizle")
        self.clear_btn.clicked.connect(self.clear_prompts)
        left_layout.addWidget(self.clear_btn)
        
        left_layout.addStretch()
        left_panel.setLayout(left_layout)
        splitter.addWidget(left_panel)
        
        # Sağ panel - Prompt'lar
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        # Metin prompt'ları
        text_group = QGroupBox("Metin Prompt'ları")
        text_layout = QVBoxLayout()
        
        self.text_prompts_list = QListWidget()
        self.text_prompts_list.itemClicked.connect(self.show_text_prompt)
        text_layout.addWidget(self.text_prompts_list)
        
        text_group.setLayout(text_layout)
        right_layout.addWidget(text_group)
        
        # Görsel prompt'ları
        image_group = QGroupBox("Görsel Prompt'ları")
        image_layout = QVBoxLayout()
        
        self.image_prompts_list = QListWidget()
        self.image_prompts_list.itemClicked.connect(self.show_image_prompt)
        image_layout.addWidget(self.image_prompts_list)
        
        image_group.setLayout(image_layout)
        right_layout.addWidget(image_group)
        
        right_panel.setLayout(right_layout)
        splitter.addWidget(right_panel)
        
        splitter.setSizes([300, 500])
        layout.addWidget(splitter)
        
        # Prompt detayı
        detail_group = QGroupBox("Prompt Detayı")
        detail_layout = QVBoxLayout()
        
        self.prompt_detail = QTextEdit()
        self.prompt_detail.setReadOnly(True)
        self.prompt_detail.setMaximumHeight(150)
        detail_layout.addWidget(self.prompt_detail)
        
        detail_group.setLayout(detail_layout)
        layout.addWidget(detail_group)
        
        self.setLayout(layout)
    
    def generate_prompts(self):
        """Prompt'ları üret"""
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen ürün başlığını girin.")
            return
        
        # UI'yi devre dışı bırak
        self.generate_btn.setEnabled(False)
        self.generate_btn.setText("🔄 Üretiliyor...")
        
        # Prompt üretim isteği
        keywords = [k.strip() for k in self.keywords_input.text().split(',') if k.strip()]
        
        request = PromptGenerationRequest(
            product_title=title,
            product_type=ProductType(self.type_combo.currentText()),
            platforms=[Platform(self.platform_combo.currentText())],
            keywords=keywords,
            image_count=5
        )
        
        # Async worker ile çalıştır
        worker = AsyncWorker(
            self.prompt_generator.generate_prompts(request),
            callback=self.on_prompts_generated,
            error_callback=self.on_generation_error
        )
        
        QThreadPool.globalInstance().start(worker)
    
    def on_prompts_generated(self, result):
        """Prompt'lar üretildiğinde"""
        # UI'yi etkinleştir
        self.generate_btn.setEnabled(True)
        self.generate_btn.setText("🎯 Prompt Üret")
        
        if result.success:
            # Metin prompt'larını göster
            self.text_prompts_list.clear()
            for prompt in result.text_prompts:
                item = QListWidgetItem(f"📝 {prompt.type}")
                item.setData(Qt.UserRole, prompt)
                self.text_prompts_list.addItem(item)
            
            # Görsel prompt'larını göster
            self.image_prompts_list.clear()
            for prompt in result.image_prompts:
                item = QListWidgetItem(f"🖼️ {prompt.style}")
                item.setData(Qt.UserRole, prompt)
                self.image_prompts_list.addItem(item)
            
            logger.success(f"✅ Prompt üretimi tamamlandı: {len(result.text_prompts)} metin, {len(result.image_prompts)} görsel")
        else:
            QMessageBox.critical(self, "Hata", f"Prompt üretimi başarısız: {result.error_message}")
    
    def on_generation_error(self, error):
        """Üretim hatası"""
        self.generate_btn.setEnabled(True)
        self.generate_btn.setText("🎯 Prompt Üret")
        
        QMessageBox.critical(self, "Hata", f"Prompt üretim hatası: {str(error)}")
        logger.error(f"❌ Prompt üretim hatası: {error}")
    
    def show_text_prompt(self, item):
        """Metin prompt'unu göster"""
        prompt = item.data(Qt.UserRole)
        if prompt:
            self.prompt_detail.setPlainText(prompt.prompt)
    
    def show_image_prompt(self, item):
        """Görsel prompt'unu göster"""
        prompt = item.data(Qt.UserRole)
        if prompt:
            detail_text = f"Prompt: {prompt.prompt}\n\n"
            if prompt.negative_prompt:
                detail_text += f"Negative Prompt: {prompt.negative_prompt}\n\n"
            detail_text += f"Stil: {prompt.style}\n"
            detail_text += f"Boyutlar: {prompt.width}x{prompt.height}"
            
            self.prompt_detail.setPlainText(detail_text)
    
    def clear_prompts(self):
        """Prompt'ları temizle"""
        self.text_prompts_list.clear()
        self.image_prompts_list.clear()
        self.prompt_detail.clear()


class ImageGenerationTab(QWidget):
    """Görsel Üretim sekmesi"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.image_generator = ImageGenerator()
        self.setup_ui()
    
    def setup_ui(self):
        """UI'yi ayarla"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("🎨 Görsel Üretim")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Sol panel - Ayarlar
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Görsel ayarları
        settings_group = QGroupBox("Görsel Ayarları")
        settings_layout = QFormLayout()
        
        self.prompt_input = QTextEdit()
        self.prompt_input.setMaximumHeight(100)
        self.prompt_input.setPlaceholderText("Görsel prompt'unu girin")
        settings_layout.addRow("Prompt:", self.prompt_input)
        
        self.negative_prompt_input = QTextEdit()
        self.negative_prompt_input.setMaximumHeight(80)
        self.negative_prompt_input.setPlaceholderText("Negative prompt (opsiyonel)")
        settings_layout.addRow("Negative Prompt:", self.negative_prompt_input)
        
        self.width_spin = QSpinBox()
        self.width_spin.setRange(256, 2048)
        self.width_spin.setValue(1024)
        self.width_spin.setSingleStep(64)
        settings_layout.addRow("Genişlik:", self.width_spin)
        
        self.height_spin = QSpinBox()
        self.height_spin.setRange(256, 2048)
        self.height_spin.setValue(1024)
        self.height_spin.setSingleStep(64)
        settings_layout.addRow("Yükseklik:", self.height_spin)
        
        self.steps_spin = QSpinBox()
        self.steps_spin.setRange(10, 100)
        self.steps_spin.setValue(30)
        settings_layout.addRow("Steps:", self.steps_spin)
        
        self.cfg_slider = QSlider(Qt.Orientation.Horizontal)
        self.cfg_slider.setRange(10, 200)
        self.cfg_slider.setValue(65)
        self.cfg_label = QLabel("6.5")
        self.cfg_slider.valueChanged.connect(lambda v: self.cfg_label.setText(f"{v/10:.1f}"))
        cfg_layout = QHBoxLayout()
        cfg_layout.addWidget(self.cfg_slider)
        cfg_layout.addWidget(self.cfg_label)
        cfg_widget = QWidget()
        cfg_widget.setLayout(cfg_layout)
        settings_layout.addRow("CFG Scale:", cfg_widget)
        
        self.count_spin = QSpinBox()
        self.count_spin.setRange(1, 10)
        self.count_spin.setValue(1)
        settings_layout.addRow("Görsel Sayısı:", self.count_spin)
        
        settings_group.setLayout(settings_layout)
        left_layout.addWidget(settings_group)
        
        # Backend ayarları
        backend_group = QGroupBox("Backend Ayarları")
        backend_layout = QFormLayout()
        
        self.backend_combo = QComboBox()
        self.backend_combo.addItems(["ComfyUI", "Auto1111"])
        backend_layout.addRow("Backend:", self.backend_combo)
        
        self.health_btn = QPushButton("🔍 Sağlık Kontrolü")
        self.health_btn.clicked.connect(self.check_health)
        backend_layout.addRow(self.health_btn)
        
        backend_group.setLayout(backend_layout)
        left_layout.addWidget(backend_group)
        
        # Butonlar
        self.generate_btn = QPushButton("🎨 Görsel Üret")
        self.generate_btn.clicked.connect(self.generate_images)
        left_layout.addWidget(self.generate_btn)
        
        self.clear_btn = QPushButton("🗑️ Temizle")
        self.clear_btn.clicked.connect(self.clear_images)
        left_layout.addWidget(self.clear_btn)
        
        left_layout.addStretch()
        left_panel.setLayout(left_layout)
        splitter.addWidget(left_panel)
        
        # Sağ panel - Görseller
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        # Görsel listesi
        self.images_list = QListWidget()
        self.images_list.setViewMode(QListWidget.ViewMode.IconMode)
        self.images_list.setIconSize(QSize(150, 150))
        self.images_list.setResizeMode(QListWidget.ResizeMode.Adjust)
        right_layout.addWidget(self.images_list)
        
        # İstatistikler
        stats_layout = QHBoxLayout()
        
        self.total_images_label = QLabel("Toplam Görsel: 0")
        stats_layout.addWidget(self.total_images_label)
        
        self.generation_time_label = QLabel("Üretim Süresi: 0s")
        stats_layout.addWidget(self.generation_time_label)
        
        stats_layout.addStretch()
        right_layout.addLayout(stats_layout)
        
        right_panel.setLayout(right_layout)
        splitter.addWidget(right_panel)
        
        splitter.setSizes([300, 500])
        layout.addWidget(splitter)
        
        self.setLayout(layout)
    
    def check_health(self):
        """Backend sağlık kontrolü"""
        self.health_btn.setEnabled(False)
        self.health_btn.setText("🔄 Kontrol ediliyor...")
        
        worker = AsyncWorker(
            self.image_generator.health_check(),
            callback=self.on_health_checked,
            error_callback=self.on_health_error
        )
        
        QThreadPool.globalInstance().start(worker)
    
    def on_health_checked(self, is_healthy):
        """Sağlık kontrolü sonucu"""
        self.health_btn.setEnabled(True)
        self.health_btn.setText("🔍 Sağlık Kontrolü")
        
        if is_healthy:
            QMessageBox.information(self, "Başarılı", "✅ Backend hazır!")
            logger.success("✅ Görsel üretim backend'i hazır")
        else:
            QMessageBox.warning(self, "Uyarı", "⚠️ Backend hazır değil!")
            logger.warning("⚠️ Görsel üretim backend'i hazır değil")
    
    def on_health_error(self, error):
        """Sağlık kontrolü hatası"""
        self.health_btn.setEnabled(True)
        self.health_btn.setText("🔍 Sağlık Kontrolü")
        
        QMessageBox.critical(self, "Hata", f"Sağlık kontrolü hatası: {str(error)}")
    
    def generate_images(self):
        """Görselleri üret"""
        prompt = self.prompt_input.toPlainText().strip()
        if not prompt:
            QMessageBox.warning(self, "Uyarı", "Lütfen prompt girin.")
            return
        
        # UI'yi devre dışı bırak
        self.generate_btn.setEnabled(False)
        self.generate_btn.setText("🔄 Üretiliyor...")
        
        # Görsel üretim istekleri
        requests = []
        for i in range(self.count_spin.value()):
            request = ImageGenerationRequest(
                prompt=prompt,
                negative_prompt=self.negative_prompt_input.toPlainText().strip(),
                width=self.width_spin.value(),
                height=self.height_spin.value(),
                steps=self.steps_spin.value(),
                cfg_scale=self.cfg_slider.value() / 10.0
            )
            requests.append(request)
        
        # Async worker ile çalıştır
        worker = AsyncWorker(
            self.image_generator.generate_batch(requests),
            callback=self.on_images_generated,
            error_callback=self.on_generation_error
        )
        
        QThreadPool.globalInstance().start(worker)
    
    def on_images_generated(self, results):
        """Görseller üretildiğinde"""
        # UI'yi etkinleştir
        self.generate_btn.setEnabled(True)
        self.generate_btn.setText("🎨 Görsel Üret")
        
        successful_results = [r for r in results if r.success]
        
        if successful_results:
            # Görselleri göster
            for result in successful_results:
                if result.image_path and result.image_path.exists():
                    # Thumbnail oluştur
                    pixmap = QPixmap(str(result.image_path))
                    if not pixmap.isNull():
                        scaled_pixmap = pixmap.scaled(150, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                        
                        item = QListWidgetItem()
                        item.setIcon(QIcon(scaled_pixmap))
                        item.setText(f"Görsel ({result.generation_time:.1f}s)")
                        item.setData(Qt.UserRole, str(result.image_path))
                        self.images_list.addItem(item)
            
            # İstatistikleri güncelle
            total_time = sum(r.generation_time for r in results)
            self.total_images_label.setText(f"Toplam Görsel: {len(successful_results)}")
            self.generation_time_label.setText(f"Üretim Süresi: {total_time:.1f}s")
            
            logger.success(f"🖼️ {len(successful_results)} görsel üretildi")
        else:
            QMessageBox.warning(self, "Uyarı", "Hiç görsel üretilemedi.")
    
    def on_generation_error(self, error):
        """Üretim hatası"""
        self.generate_btn.setEnabled(True)
        self.generate_btn.setText("🎨 Görsel Üret")
        
        QMessageBox.critical(self, "Hata", f"Görsel üretim hatası: {str(error)}")
        logger.error(f"❌ Görsel üretim hatası: {error}")
    
    def clear_images(self):
        """Görselleri temizle"""
        self.images_list.clear()
        self.total_images_label.setText("Toplam Görsel: 0")
        self.generation_time_label.setText("Üretim Süresi: 0s")


class PDFExportTab(QWidget):
    """PDF Export sekmesi"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.pdf_exporter = PDFExporter()
        self.setup_ui()
    
    def setup_ui(self):
        """UI'yi ayarla"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("📄 PDF Export")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # PDF ayarları
        settings_group = QGroupBox("PDF Ayarları")
        settings_layout = QFormLayout()
        
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("PDF başlığı")
        settings_layout.addRow("Başlık:", self.title_input)
        
        self.description_input = QTextEdit()
        self.description_input.setMaximumHeight(80)
        self.description_input.setPlaceholderText("PDF açıklaması")
        settings_layout.addRow("Açıklama:", self.description_input)
        
        self.format_combo = QComboBox()
        self.format_combo.addItems(["A4", "A3", "A2", "Letter", "18x24"])
        settings_layout.addRow("Format:", self.format_combo)
        
        self.orientation_combo = QComboBox()
        self.orientation_combo.addItems(["Portrait", "Landscape"])
        settings_layout.addRow("Yönlendirme:", self.orientation_combo)
        
        settings_group.setLayout(settings_layout)
        layout.addWidget(settings_group)
        
        # Görsel seçimi
        images_group = QGroupBox("Görsel Seçimi")
        images_layout = QVBoxLayout()
        
        # Butonlar
        button_layout = QHBoxLayout()
        
        self.select_images_btn = QPushButton("📁 Görselleri Seç")
        self.select_images_btn.clicked.connect(self.select_images)
        button_layout.addWidget(self.select_images_btn)
        
        self.clear_images_btn = QPushButton("🗑️ Temizle")
        self.clear_images_btn.clicked.connect(self.clear_images)
        button_layout.addWidget(self.clear_images_btn)
        
        button_layout.addStretch()
        images_layout.addLayout(button_layout)
        
        # Görsel listesi
        self.images_list = QListWidget()
        self.images_list.setMaximumHeight(150)
        images_layout.addWidget(self.images_list)
        
        images_group.setLayout(images_layout)
        layout.addWidget(images_group)
        
        # Export butonu
        self.export_btn = QPushButton("📄 PDF Oluştur")
        self.export_btn.setMinimumHeight(40)
        self.export_btn.clicked.connect(self.export_pdf)
        layout.addWidget(self.export_btn)
        
        # Durum
        self.status_label = QLabel("Hazır")
        layout.addWidget(self.status_label)
        
        layout.addStretch()
        self.setLayout(layout)
    
    def select_images(self):
        """Görselleri seç"""
        files, _ = QFileDialog.getOpenFileNames(
            self, "Görselleri Seç", "",
            "Görsel Dosyaları (*.png *.jpg *.jpeg *.bmp *.tiff)"
        )
        
        if files:
            self.images_list.clear()
            for file in files:
                item = QListWidgetItem(Path(file).name)
                item.setData(Qt.UserRole, file)
                self.images_list.addItem(item)
            
            self.status_label.setText(f"{len(files)} görsel seçildi")
    
    def clear_images(self):
        """Görselleri temizle"""
        self.images_list.clear()
        self.status_label.setText("Hazır")
    
    def export_pdf(self):
        """PDF'i dışa aktar"""
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen PDF başlığını girin.")
            return
        
        # Görselleri al
        image_files = []
        for i in range(self.images_list.count()):
            item = self.images_list.item(i)
            image_files.append(Path(item.data(Qt.UserRole)))
        
        if not image_files:
            QMessageBox.warning(self, "Uyarı", "Lütfen en az bir görsel seçin.")
            return
        
        # Çıktı dosyasını seç
        output_file, _ = QFileDialog.getSaveFileName(
            self, "PDF Kaydet", f"{title}.pdf",
            "PDF Dosyaları (*.pdf)"
        )
        
        if not output_file:
            return
        
        # UI'yi devre dışı bırak
        self.export_btn.setEnabled(False)
        self.export_btn.setText("🔄 Oluşturuluyor...")
        self.status_label.setText("PDF oluşturuluyor...")
        
        # PDF export isteği
        request = PDFExportRequest(
            title=title,
            description=self.description_input.toPlainText().strip(),
            images=image_files,
            format=self.format_combo.currentText(),
            orientation=self.orientation_combo.currentText(),
            output_path=Path(output_file)
        )
        
        # Async worker ile çalıştır
        worker = AsyncWorker(
            self.pdf_exporter.export_pdf(request),
            callback=self.on_pdf_exported,
            error_callback=self.on_export_error
        )
        
        QThreadPool.globalInstance().start(worker)
    
    def on_pdf_exported(self, result):
        """PDF dışa aktarıldığında"""
        # UI'yi etkinleştir
        self.export_btn.setEnabled(True)
        self.export_btn.setText("📄 PDF Oluştur")
        
        if result.success:
            self.status_label.setText(f"✅ PDF oluşturuldu: {result.page_count} sayfa")
            
            # Başarı mesajı
            QMessageBox.information(
                self, "Başarılı",
                f"PDF başarıyla oluşturuldu!\n\n"
                f"Dosya: {result.output_path}\n"
                f"Sayfa sayısı: {result.page_count}\n"
                f"Dosya boyutu: {result.file_size / 1024 / 1024:.1f} MB"
            )
            
            logger.success(f"📄 PDF oluşturuldu: {result.output_path}")
        else:
            self.status_label.setText("❌ PDF oluşturulamadı")
            QMessageBox.critical(self, "Hata", f"PDF oluşturma başarısız: {result.error_message}")
    
    def on_export_error(self, error):
        """Export hatası"""
        self.export_btn.setEnabled(True)
        self.export_btn.setText("📄 PDF Oluştur")
        self.status_label.setText("❌ Hata oluştu")
        
        QMessageBox.critical(self, "Hata", f"PDF export hatası: {str(error)}")
        logger.error(f"❌ PDF export hatası: {error}")


class MetaGenerationTab(QWidget):
    """Meta Üretim sekmesi"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.meta_generator = MetaGenerator()
        self.setup_ui()
    
    def setup_ui(self):
        """UI'yi ayarla"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("🏷️ Meta Üretim")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Sol panel - Ayarlar
        left_panel = QWidget()
        left_layout = QVBoxLayout()
        
        # Ürün bilgileri
        product_group = QGroupBox("Ürün Bilgileri")
        product_layout = QFormLayout()
        
        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("Ürün başlığı")
        product_layout.addRow("Başlık:", self.title_input)
        
        self.type_combo = QComboBox()
        self.type_combo.addItems([pt.value for pt in ProductType])
        product_layout.addRow("Ürün Tipi:", self.type_combo)
        
        self.description_input = QTextEdit()
        self.description_input.setMaximumHeight(80)
        self.description_input.setPlaceholderText("Ürün açıklaması")
        product_layout.addRow("Açıklama:", self.description_input)
        
        self.keywords_input = QLineEdit()
        self.keywords_input.setPlaceholderText("Anahtar kelimeler")
        product_layout.addRow("Kelimeler:", self.keywords_input)
        
        self.audience_input = QLineEdit()
        self.audience_input.setPlaceholderText("Hedef kitle")
        product_layout.addRow("Hedef Kitle:", self.audience_input)
        
        product_group.setLayout(product_layout)
        left_layout.addWidget(product_group)
        
        # Platform seçimi
        platform_group = QGroupBox("Platform Seçimi")
        platform_layout = QGridLayout()
        
        self.platform_checkboxes = {}
        for i, platform in enumerate(Platform):
            checkbox = QCheckBox(platform.value)
            self.platform_checkboxes[platform] = checkbox
            platform_layout.addWidget(checkbox, i // 2, i % 2)
        
        platform_group.setLayout(platform_layout)
        left_layout.addWidget(platform_group)
        
        # Butonlar
        self.generate_btn = QPushButton("🏷️ Meta Üret")
        self.generate_btn.clicked.connect(self.generate_meta)
        left_layout.addWidget(self.generate_btn)
        
        self.clear_btn = QPushButton("🗑️ Temizle")
        self.clear_btn.clicked.connect(self.clear_meta)
        left_layout.addWidget(self.clear_btn)
        
        left_layout.addStretch()
        left_panel.setLayout(left_layout)
        splitter.addWidget(left_panel)
        
        # Sağ panel - Meta veriler
        right_panel = QWidget()
        right_layout = QVBoxLayout()
        
        # Meta tablo
        self.meta_table = QTableWidget()
        self.meta_table.setColumnCount(3)
        self.meta_table.setHorizontalHeaderLabels(["Platform", "Alan", "Değer"])
        self.meta_table.horizontalHeader().setStretchLastSection(True)
        right_layout.addWidget(self.meta_table)
        
        # Export butonları
        export_layout = QHBoxLayout()
        
        self.export_json_btn = QPushButton("💾 JSON Export")
        self.export_json_btn.clicked.connect(self.export_json)
        export_layout.addWidget(self.export_json_btn)
        
        self.export_csv_btn = QPushButton("📊 CSV Export")
        self.export_csv_btn.clicked.connect(self.export_csv)
        export_layout.addWidget(self.export_csv_btn)
        
        export_layout.addStretch()
        right_layout.addLayout(export_layout)
        
        right_panel.setLayout(right_layout)
        splitter.addWidget(right_panel)
        
        splitter.setSizes([300, 500])
        layout.addWidget(splitter)
        
        self.setLayout(layout)
        self.generated_meta = {}
    
    def generate_meta(self):
        """Meta verileri üret"""
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Uyarı", "Lütfen ürün başlığını girin.")
            return
        
        selected_platforms = [p for p, cb in self.platform_checkboxes.items() if cb.isChecked()]
        if not selected_platforms:
            QMessageBox.warning(self, "Uyarı", "Lütfen en az bir platform seçin.")
            return
        
        # UI'yi devre dışı bırak
        self.generate_btn.setEnabled(False)
        self.generate_btn.setText("🔄 Üretiliyor...")
        
        # Meta üretim isteği
        keywords = [k.strip() for k in self.keywords_input.text().split(',') if k.strip()]
        
        request = MetaGenerationRequest(
            product_title=title,
            product_type=ProductType(self.type_combo.currentText()),
            platforms=selected_platforms,
            description=self.description_input.toPlainText().strip(),
            keywords=keywords,
            target_audience=self.audience_input.text().strip()
        )
        
        # Async worker ile çalıştır
        worker = AsyncWorker(
            self.meta_generator.generate_meta(request),
            callback=self.on_meta_generated,
            error_callback=self.on_generation_error
        )
        
        QThreadPool.globalInstance().start(worker)
    
    def on_meta_generated(self, result):
        """Meta veriler üretildiğinde"""
        # UI'yi etkinleştir
        self.generate_btn.setEnabled(True)
        self.generate_btn.setText("🏷️ Meta Üret")
        
        if result.success:
            self.generated_meta = result.platform_metadata
            
            # Tabloyu güncelle
            self.update_meta_table()
            
            logger.success(f"🏷️ Meta veriler üretildi: {len(result.platform_metadata)} platform")
        else:
            QMessageBox.critical(self, "Hata", f"Meta üretimi başarısız: {result.error_message}")
    
    def on_generation_error(self, error):
        """Üretim hatası"""
        self.generate_btn.setEnabled(True)
        self.generate_btn.setText("🏷️ Meta Üret")
        
        QMessageBox.critical(self, "Hata", f"Meta üretim hatası: {str(error)}")
        logger.error(f"❌ Meta üretim hatası: {error}")
    
    def update_meta_table(self):
        """Meta tablosunu güncelle"""
        self.meta_table.setRowCount(0)
        
        for platform, metadata in self.generated_meta.items():
            platform_name = platform.value if hasattr(platform, 'value') else str(platform)
            
            # Meta verileri dict'e çevir
            if hasattr(metadata, '__dict__'):
                meta_dict = metadata.__dict__
            else:
                meta_dict = metadata
            
            for field, value in meta_dict.items():
                if value and field != 'platform':
                    row = self.meta_table.rowCount()
                    self.meta_table.insertRow(row)
                    
                    self.meta_table.setItem(row, 0, QTableWidgetItem(platform_name))
                    self.meta_table.setItem(row, 1, QTableWidgetItem(field))
                    
                    # Değeri string'e çevir
                    if isinstance(value, list):
                        value_str = ', '.join(str(v) for v in value)
                    else:
                        value_str = str(value)
                    
                    self.meta_table.setItem(row, 2, QTableWidgetItem(value_str))
    
    def export_json(self):
        """JSON olarak export et"""
        if not self.generated_meta:
            QMessageBox.warning(self, "Uyarı", "Önce meta verilerini üretin.")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "JSON Kaydet", "meta.json",
            "JSON Dosyaları (*.json)"
        )
        
        if file_path:
            try:
                # Meta verileri JSON serializable hale getir
                json_data = {}
                for platform, metadata in self.generated_meta.items():
                    platform_key = platform.value if hasattr(platform, 'value') else str(platform)
                    
                    if hasattr(metadata, '__dict__'):
                        json_data[platform_key] = metadata.__dict__
                    else:
                        json_data[platform_key] = metadata
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(json_data, f, indent=2, ensure_ascii=False)
                
                QMessageBox.information(self, "Başarılı", f"JSON dosyası kaydedildi: {file_path}")
                logger.success(f"💾 Meta veriler JSON olarak kaydedildi: {file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "Hata", f"JSON kaydetme hatası: {str(e)}")
    
    def export_csv(self):
        """CSV olarak export et"""
        if not self.generated_meta:
            QMessageBox.warning(self, "Uyarı", "Önce meta verilerini üretin.")
            return
        
        file_path, _ = QFileDialog.getSaveFileName(
            self, "CSV Kaydet", "meta.csv",
            "CSV Dosyaları (*.csv)"
        )
        
        if file_path:
            try:
                import csv
                
                with open(file_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(["Platform", "Alan", "Değer"])
                    
                    for platform, metadata in self.generated_meta.items():
                        platform_name = platform.value if hasattr(platform, 'value') else str(platform)
                        
                        if hasattr(metadata, '__dict__'):
                            meta_dict = metadata.__dict__
                        else:
                            meta_dict = metadata
                        
                        for field, value in meta_dict.items():
                            if value and field != 'platform':
                                if isinstance(value, list):
                                    value_str = ', '.join(str(v) for v in value)
                                else:
                                    value_str = str(value)
                                
                                writer.writerow([platform_name, field, value_str])
                
                QMessageBox.information(self, "Başarılı", f"CSV dosyası kaydedildi: {file_path}")
                logger.success(f"📊 Meta veriler CSV olarak kaydedildi: {file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "Hata", f"CSV kaydetme hatası: {str(e)}")
    
    def clear_meta(self):
        """Meta verileri temizle"""
        self.meta_table.setRowCount(0)
        self.generated_meta = {}


class LogsTab(QWidget):
    """Loglar sekmesi"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent = parent
        self.setup_ui()
    
    def setup_ui(self):
        """UI'yi ayarla"""
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("📋 Sistem Logları")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        layout.addWidget(title)
        
        # Kontrol butonları
        control_layout = QHBoxLayout()
        
        self.clear_btn = QPushButton("🗑️ Temizle")
        self.clear_btn.clicked.connect(self.clear_logs)
        control_layout.addWidget(self.clear_btn)
        
        self.save_btn = QPushButton("💾 Kaydet")
        self.save_btn.clicked.connect(self.save_logs)
        control_layout.addWidget(self.save_btn)
        
        self.auto_scroll_checkbox = QCheckBox("Otomatik Kaydırma")
        self.auto_scroll_checkbox.setChecked(True)
        control_layout.addWidget(self.auto_scroll_checkbox)
        
        control_layout.addStretch()
        layout.addLayout(control_layout)
        
        # Log alanı
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setFont(QFont("Consolas", 9))
        layout.addWidget(self.log_text)
        
        self.setLayout(layout)
    
    def add_log_message(self, message):
        """Log mesajı ekle"""
        self.log_text.append(message)
        
        # Otomatik kaydırma
        if self.auto_scroll_checkbox.isChecked():
            cursor = self.log_text.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.End)
            self.log_text.setTextCursor(cursor)
    
    def clear_logs(self):
        """Logları temizle"""
        self.log_text.clear()
    
    def save_logs(self):
        """Logları kaydet"""
        file_path, _ = QFileDialog.getSaveFileName(
            self, "Logları Kaydet", "logs.txt",
            "Metin Dosyaları (*.txt)"
        )
        
        if file_path:
            try:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(self.log_text.toPlainText())
                
                QMessageBox.information(self, "Başarılı", f"Loglar kaydedildi: {file_path}")
                
            except Exception as e:
                QMessageBox.critical(self, "Hata", f"Log kaydetme hatası: {str(e)}")


class MainWindow(QMainWindow):
    """Ana pencere"""
    
    def __init__(self):
        super().__init__()
        self.log_handler = LogHandler()
        self.setup_ui()
        self.setup_connections()
        self.check_dependencies()
    
    def setup_ui(self):
        """UI'yi ayarla"""
        self.setWindowTitle("Dijital Ürün Fabrikası v2.0")
        self.setGeometry(100, 100, 1200, 800)
        
        # Ana widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Layout
        layout = QVBoxLayout()
        
        # Başlık
        title = QLabel("🏭 Dijital Ürün Fabrikası v2.0")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #2E86AB; margin: 10px;")
        layout.addWidget(title)
        
        # Tab widget
        self.tab_widget = QTabWidget()
        
        # Sekmeler
        self.trend_tab = TrendAnalysisTab(self)
        self.tab_widget.addTab(self.trend_tab, "📊 Trend Analizi")
        
        self.product_tab = ProductManagementTab(self)
        self.tab_widget.addTab(self.product_tab, "⚙️ Ürün Yönetimi")
        
        self.prompt_tab = PromptPreviewTab(self)
        self.tab_widget.addTab(self.prompt_tab, "🧠 Prompt Önizleme")
        
        self.image_tab = ImageGenerationTab(self)
        self.tab_widget.addTab(self.image_tab, "🖼️ Görsel Üretim")
        
        self.pdf_tab = PDFExportTab(self)
        self.tab_widget.addTab(self.pdf_tab, "📄 PDF Export")
        
        self.meta_tab = MetaGenerationTab(self)
        self.tab_widget.addTab(self.meta_tab, "🏷️ Meta Üretim")
        
        self.logs_tab = LogsTab(self)
        self.tab_widget.addTab(self.logs_tab, "📋 Loglar")
        
        layout.addWidget(self.tab_widget)
        
        # Durum çubuğu
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("Hazır")
        
        central_widget.setLayout(layout)
    
    def setup_connections(self):
        """Bağlantıları ayarla"""
        # Log handler bağlantısı
        self.log_handler.log_signal.connect(self.logs_tab.add_log_message)
    
    def check_dependencies(self):
        """Bağımlılıkları kontrol et"""
        # Ollama kontrolü
        QTimer.singleShot(1000, self.check_ollama)
    
    def check_ollama(self):
        """Ollama durumunu kontrol et"""
        try:
            ollama_client = OllamaClient()
            
            # Async worker ile kontrol et - PyQt6 signal/slot sistemi
            self.ollama_worker = AsyncWorker(
                ollama_client.health_check(),
                parent=self
            )
            
            # Sinyalleri bağla
            self.ollama_worker.finished_signal.connect(self.on_ollama_checked)
            self.ollama_worker.error_signal.connect(self.on_ollama_error)
            
            # Thread'i başlat
            self.ollama_worker.start()
            
        except Exception as e:
            logger.warning(f"⚠️ Ollama kontrolü başarısız: {e}")
    
    def on_ollama_checked(self, is_healthy):
        """Ollama kontrol sonucu"""
        if is_healthy:
            self.status_bar.showMessage("✅ Ollama hazır")
            logger.success("✅ Ollama bağlantısı başarılı")
        else:
            self.status_bar.showMessage("⚠️ Ollama hazır değil")
            logger.warning("⚠️ Ollama bağlantısı başarısız")
    
    def on_ollama_error(self, error):
        """Ollama kontrol hatası"""
        self.status_bar.showMessage("❌ Ollama hatası")
        logger.error(f"❌ Ollama kontrol hatası: {error}")
    
    def closeEvent(self, event):
        """Uygulama kapatılırken"""
        # Pipeline'ları temizle
        try:
            if hasattr(self.product_tab, 'pipeline_manager'):
                # Aktif pipeline'ları iptal et
                pass
        except Exception as e:
            logger.error(f"Kapatma hatası: {e}")
        
        event.accept()


def main():
    """Ana fonksiyon"""
    # Uygulama oluştur
    app = QApplication(sys.argv)
    
    # Stil ayarla
    app.setStyle('Fusion')
    
    # Koyu tema
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Base, QColor(25, 25, 25))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(0, 0, 0))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Text, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.Button, QColor(53, 53, 53))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(255, 255, 255))
    palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 0, 0))
    palette.setColor(QPalette.ColorRole.Link, QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(42, 130, 218))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor(0, 0, 0))
    app.setPalette(palette)
    
    # Ana pencereyi oluştur ve göster
    window = MainWindow()
    window.show()
    
    # Uygulamayı çalıştır
    sys.exit(app.exec())


if __name__ == "__main__":
    main()