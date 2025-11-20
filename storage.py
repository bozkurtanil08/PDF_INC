#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v2.0 - Depolama ve Dosya Yönetimi
Atomik kayıt sistemi, state yönetimi ve dosya operasyonları
"""

import json
import os
import shutil
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union
from dataclasses import dataclass, asdict
from contextlib import contextmanager

from loguru import logger
import settings


@dataclass
class ProductionState:
    """Üretim durumu veri sınıfı"""
    id: str
    title: str
    product_type: str
    platforms: List[str]
    status: str  # "pending", "in_progress", "completed", "failed"
    current_step: str
    steps_completed: List[str]
    created_at: str
    updated_at: str
    output_dir: str
    metadata: Dict[str, Any]
    error_message: Optional[str] = None
    progress_percent: int = 0


class AtomicFileWriter:
    """Atomik dosya yazma sınıfı"""
    
    def __init__(self, target_path: Union[str, Path]):
        self.target_path = Path(target_path)
        self.temp_path = None
        self.lock = threading.Lock()
    
    @contextmanager
    def write(self, mode: str = 'w', encoding: str = 'utf-8'):
        """Atomik yazma context manager'ı"""
        with self.lock:
            # Geçici dosya oluştur
            self.target_path.parent.mkdir(parents=True, exist_ok=True)
            
            with tempfile.NamedTemporaryFile(
                mode=mode,
                encoding=encoding if 'b' not in mode else None,
                dir=self.target_path.parent,
                prefix=f".{self.target_path.name}.",
                suffix=".tmp",
                delete=False
            ) as temp_file:
                self.temp_path = Path(temp_file.name)
                
                try:
                    yield temp_file
                    temp_file.flush()
                    os.fsync(temp_file.fileno())
                    
                    # Atomik taşıma
                    if os.name == 'nt':  # Windows
                        if self.target_path.exists():
                            self.target_path.unlink()
                    
                    shutil.move(str(self.temp_path), str(self.target_path))
                    logger.success(f"✅ Dosya atomik olarak kaydedildi: {self.target_path}")
                    
                except Exception as e:
                    # Hata durumunda geçici dosyayı temizle
                    if self.temp_path and self.temp_path.exists():
                        self.temp_path.unlink()
                    logger.error(f"❌ Atomik yazma hatası: {e}")
                    raise


class StateManager:
    """Durum yönetimi sınıfı"""
    
    def __init__(self):
        self.state_file = settings.STATE_DIR / "state.json"
        self.backup_file = settings.STATE_DIR / "state_backup.json"
        self.lock = threading.RLock()
        self._states: Dict[str, ProductionState] = {}
        self._load_state()
    
    def _load_state(self):
        """Durum dosyasını yükle"""
        try:
            if self.state_file.exists():
                with open(self.state_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                for state_id, state_data in data.items():
                    self._states[state_id] = ProductionState(**state_data)
                    
                logger.info(f"ℹ️ {len(self._states)} durum yüklendi")
            
        except Exception as e:
            logger.warning(f"⚠️ Durum yükleme hatası: {e}")
            # Backup'tan yüklemeyi dene
            self._load_backup()
    
    def _load_backup(self):
        """Backup dosyasından yükle"""
        try:
            if self.backup_file.exists():
                with open(self.backup_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    
                for state_id, state_data in data.items():
                    self._states[state_id] = ProductionState(**state_data)
                    
                logger.info(f"ℹ️ Backup'tan {len(self._states)} durum yüklendi")
                
        except Exception as e:
            logger.error(f"❌ Backup yükleme hatası: {e}")
    
    def _save_state(self):
        """Durumu kaydet"""
        try:
            # Önce backup oluştur
            if self.state_file.exists():
                shutil.copy2(self.state_file, self.backup_file)
            
            # Atomik kayıt
            data = {state_id: asdict(state) for state_id, state in self._states.items()}
            
            writer = AtomicFileWriter(self.state_file)
            with writer.write() as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            logger.error(f"❌ Durum kaydetme hatası: {e}")
            raise
    
    def create_state(self, title: str, product_type: str, platforms: List[str]) -> str:
        """Yeni durum oluştur"""
        with self.lock:
            state_id = f"prod_{int(time.time())}_{hash(title) % 10000:04d}"
            
            now = datetime.now().isoformat()
            output_dir = str(settings.OUTPUTS_DIR / f"{product_type}_{state_id}")
            
            state = ProductionState(
                id=state_id,
                title=title,
                product_type=product_type,
                platforms=platforms,
                status="pending",
                current_step="created",
                steps_completed=[],
                created_at=now,
                updated_at=now,
                output_dir=output_dir,
                metadata={},
                progress_percent=0
            )
            
            self._states[state_id] = state
            self._save_state()
            
            logger.info(f"🆕 Yeni durum oluşturuldu: {state_id}")
            return state_id
    
    def update_state(self, state_id: str, **kwargs):
        """Durumu güncelle"""
        with self.lock:
            if state_id not in self._states:
                raise ValueError(f"Durum bulunamadı: {state_id}")
            
            state = self._states[state_id]
            
            # Güncellenebilir alanlar
            updatable_fields = [
                'status', 'current_step', 'steps_completed', 
                'metadata', 'error_message', 'progress_percent'
            ]
            
            for key, value in kwargs.items():
                if key in updatable_fields:
                    setattr(state, key, value)
            
            state.updated_at = datetime.now().isoformat()
            self._save_state()
            
            logger.debug(f"🔄 Durum güncellendi: {state_id}")
    
    def get_state(self, state_id: str) -> Optional[ProductionState]:
        """Durum getir"""
        with self.lock:
            return self._states.get(state_id)
    
    def get_all_states(self) -> Dict[str, ProductionState]:
        """Tüm durumları getir"""
        with self.lock:
            return self._states.copy()
    
    def get_incomplete_states(self) -> List[ProductionState]:
        """Tamamlanmamış durumları getir"""
        with self.lock:
            return [
                state for state in self._states.values()
                if state.status in ["pending", "in_progress"]
            ]
    
    def delete_state(self, state_id: str):
        """Durumu sil"""
        with self.lock:
            if state_id in self._states:
                del self._states[state_id]
                self._save_state()
                logger.info(f"🗑️ Durum silindi: {state_id}")
    
    def cleanup_old_states(self, days: int = 30):
        """Eski durumları temizle"""
        with self.lock:
            cutoff = datetime.now().timestamp() - (days * 24 * 3600)
            
            to_delete = []
            for state_id, state in self._states.items():
                created_time = datetime.fromisoformat(state.created_at).timestamp()
                if created_time < cutoff and state.status in ["completed", "failed"]:
                    to_delete.append(state_id)
            
            for state_id in to_delete:
                del self._states[state_id]
            
            if to_delete:
                self._save_state()
                logger.info(f"🧹 {len(to_delete)} eski durum temizlendi")


class FileManager:
    """Dosya yönetimi sınıfı"""
    
    @staticmethod
    def ensure_dir(path: Union[str, Path]) -> Path:
        """Dizinin var olduğundan emin ol"""
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @staticmethod
    def safe_filename(filename: str) -> str:
        """Güvenli dosya adı oluştur"""
        # Geçersiz karakterleri temizle
        invalid_chars = '<>:"/\\|?*'
        for char in invalid_chars:
            filename = filename.replace(char, '_')
        
        # Uzunluğu sınırla
        if len(filename) > 200:
            name, ext = os.path.splitext(filename)
            filename = name[:200-len(ext)] + ext
        
        return filename
    
    @staticmethod
    def copy_with_backup(src: Union[str, Path], dst: Union[str, Path]):
        """Backup ile kopyala"""
        src, dst = Path(src), Path(dst)
        
        if dst.exists():
            backup_path = dst.with_suffix(dst.suffix + '.backup')
            shutil.copy2(dst, backup_path)
        
        shutil.copy2(src, dst)
        logger.debug(f"📁 Dosya kopyalandı: {src} -> {dst}")
    
    @staticmethod
    def atomic_write_json(path: Union[str, Path], data: Any):
        """JSON dosyasını atomik olarak yaz"""
        writer = AtomicFileWriter(path)
        with writer.write() as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    
    @staticmethod
    def atomic_write_text(path: Union[str, Path], text: str):
        """Metin dosyasını atomik olarak yaz"""
        writer = AtomicFileWriter(path)
        with writer.write() as f:
            f.write(text)
    
    @staticmethod
    def atomic_write_binary(path: Union[str, Path], data: bytes):
        """Binary dosyayı atomik olarak yaz"""
        writer = AtomicFileWriter(path)
        with writer.write('wb') as f:
            f.write(data)
    
    @staticmethod
    def get_file_size(path: Union[str, Path]) -> int:
        """Dosya boyutunu getir"""
        return Path(path).stat().st_size
    
    @staticmethod
    def get_dir_size(path: Union[str, Path]) -> int:
        """Dizin boyutunu getir"""
        total = 0
        for file_path in Path(path).rglob('*'):
            if file_path.is_file():
                total += file_path.stat().st_size
        return total
    
    @staticmethod
    def cleanup_temp_files(temp_dir: Union[str, Path] = None):
        """Geçici dosyaları temizle"""
        if temp_dir is None:
            temp_dir = settings.TEMP_DIR
        
        temp_dir = Path(temp_dir)
        if not temp_dir.exists():
            return
        
        cleaned = 0
        for file_path in temp_dir.rglob('*'):
            if file_path.is_file():
                try:
                    # 1 saatten eski geçici dosyaları sil
                    if time.time() - file_path.stat().st_mtime > 3600:
                        file_path.unlink()
                        cleaned += 1
                except Exception as e:
                    logger.warning(f"⚠️ Geçici dosya silinemedi {file_path}: {e}")
        
        if cleaned > 0:
            logger.info(f"🧹 {cleaned} geçici dosya temizlendi")


class OutputManager:
    """Çıktı yönetimi sınıfı"""
    
    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager
        self.file_manager = FileManager()
    
    def create_output_structure(self, state_id: str) -> Path:
        """Çıktı dizin yapısını oluştur"""
        state = self.state_manager.get_state(state_id)
        if not state:
            raise ValueError(f"Durum bulunamadı: {state_id}")
        
        output_dir = Path(state.output_dir)
        
        # Alt dizinleri oluştur
        subdirs = [
            "prompts",
            "images", 
            "pdfs",
            "metadata",
            "logs"
        ]
        
        for subdir in subdirs:
            self.file_manager.ensure_dir(output_dir / subdir)
        
        logger.info(f"📁 Çıktı yapısı oluşturuldu: {output_dir}")
        return output_dir
    
    def save_prompts(self, state_id: str, prompts: List[str]):
        """Prompt'ları kaydet"""
        state = self.state_manager.get_state(state_id)
        output_dir = Path(state.output_dir)
        
        prompts_dir = output_dir / "prompts"
        self.file_manager.ensure_dir(prompts_dir)
        
        # Her prompt'u ayrı dosyaya kaydet
        for i, prompt in enumerate(prompts, 1):
            filename = f"prompt_{i:03d}.txt"
            self.file_manager.atomic_write_text(
                prompts_dir / filename, 
                prompt
            )
        
        # Tüm prompt'ları tek dosyada da kaydet
        all_prompts = "\n\n" + "="*50 + "\n\n".join(f"PROMPT {i}:\n{prompt}" for i, prompt in enumerate(prompts, 1))
        self.file_manager.atomic_write_text(
            prompts_dir / "all_prompts.txt",
            all_prompts
        )
        
        logger.info(f"🧠 {len(prompts)} prompt kaydedildi")
    
    def save_image(self, state_id: str, image_data: bytes, filename: str):
        """Görsel kaydet"""
        state = self.state_manager.get_state(state_id)
        output_dir = Path(state.output_dir)
        
        images_dir = output_dir / "images"
        self.file_manager.ensure_dir(images_dir)
        
        safe_filename = self.file_manager.safe_filename(filename)
        image_path = images_dir / safe_filename
        
        self.file_manager.atomic_write_binary(image_path, image_data)
        logger.info(f"🖼️ Görsel kaydedildi: {safe_filename}")
        
        return str(image_path)
    
    def save_pdf(self, state_id: str, pdf_data: bytes, filename: str):
        """PDF kaydet"""
        state = self.state_manager.get_state(state_id)
        output_dir = Path(state.output_dir)
        
        pdfs_dir = output_dir / "pdfs"
        self.file_manager.ensure_dir(pdfs_dir)
        
        safe_filename = self.file_manager.safe_filename(filename)
        pdf_path = pdfs_dir / safe_filename
        
        self.file_manager.atomic_write_binary(pdf_path, pdf_data)
        logger.info(f"📄 PDF kaydedildi: {safe_filename}")
        
        return str(pdf_path)
    
    def save_metadata(self, state_id: str, metadata: Dict[str, Any], platform: str):
        """Meta veri kaydet"""
        state = self.state_manager.get_state(state_id)
        output_dir = Path(state.output_dir)
        
        metadata_dir = output_dir / "metadata"
        self.file_manager.ensure_dir(metadata_dir)
        
        # JSON formatında kaydet
        json_filename = f"{platform}_metadata.json"
        self.file_manager.atomic_write_json(
            metadata_dir / json_filename,
            metadata
        )
        
        # CSV formatında da kaydet (Etsy için)
        if platform.lower() == "etsy":
            csv_filename = f"{platform}_metadata.csv"
            self._save_etsy_csv(metadata_dir / csv_filename, metadata)
        
        logger.info(f"🏷️ {platform} meta verisi kaydedildi")
    
    def _save_etsy_csv(self, path: Path, metadata: Dict[str, Any]):
        """Etsy CSV formatında kaydet"""
        import csv
        
        # Etsy CSV başlıkları
        headers = [
            "Title", "Description", "Tags", "Materials", "Price",
            "Quantity", "Category", "Occasion", "Style", "Color"
        ]
        
        with open(path, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=headers)
            writer.writeheader()
            
            # Meta veriyi CSV formatına dönüştür
            csv_row = {
                "Title": metadata.get("title", ""),
                "Description": metadata.get("description", ""),
                "Tags": ",".join(metadata.get("tags", [])),
                "Materials": ",".join(metadata.get("materials", [])),
                "Price": metadata.get("price", ""),
                "Quantity": metadata.get("quantity", "999"),
                "Category": metadata.get("category", ""),
                "Occasion": metadata.get("occasion", ""),
                "Style": metadata.get("style", ""),
                "Color": ",".join(metadata.get("colors", []))
            }
            
            writer.writerow(csv_row)


# Global instances
state_manager = StateManager()
file_manager = FileManager()
output_manager = OutputManager(state_manager)


# Cleanup task
def cleanup_task():
    """Temizlik görevi"""
    try:
        file_manager.cleanup_temp_files()
        state_manager.cleanup_old_states()
    except Exception as e:
        logger.error(f"❌ Temizlik görevi hatası: {e}")


if __name__ == "__main__":
    # Test kodu
    logger.info("🧪 Storage modülü test ediliyor...")
    
    # Test state oluştur
    state_id = state_manager.create_state(
        "Test Ürün",
        "Coloring Books",
        ["Etsy", "KDP"]
    )
    
    # Output yapısı oluştur
    output_manager.create_output_structure(state_id)
    
    # Test verileri kaydet
    output_manager.save_prompts(state_id, ["Test prompt 1", "Test prompt 2"])
    
    logger.success("✅ Storage modülü test başarılı!")