#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v2.0 - Görsel Üretim Modülü
SDXL/ComfyUI görsel üretim, kuyruk sistemi, timeout/retry
"""

import json
import asyncio
import base64
import uuid
import time
from datetime import datetime
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
from enum import Enum
from io import BytesIO

import httpx
from PIL import Image
from loguru import logger

import settings
from storage import file_manager
from meta_gen import ProductType


class ImageBackend(Enum):
    """Görsel üretim backend'leri"""
    COMFYUI = "comfyui"
    AUTO1111 = "auto1111"
    SDXL_API = "sdxl_api"


class ImageStatus(Enum):
    """Görsel üretim durumları"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ImageGenerationRequest:
    """Görsel üretim isteği"""
    id: str
    prompt: str
    negative_prompt: str = ""
    width: int = 1024
    height: int = 1024
    steps: int = 30
    cfg_scale: float = 6.5
    seed: int = -1
    batch_size: int = 1
    backend: ImageBackend = ImageBackend.COMFYUI
    model: str = "sdxl_base"
    sampler: str = "euler_a"
    scheduler: str = "normal"
    product_type: 'ProductType' = None
    metadata: Dict[str, Any] = None
    created_at: str = None
    
    def __post_init__(self):
        if self.id is None:
            self.id = str(uuid.uuid4())
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        if self.metadata is None:
            self.metadata = {}
        if self.seed == -1:
            self.seed = int(time.time() * 1000) % 2147483647


@dataclass
class ImageGenerationResult:
    """Görsel üretim sonucu"""
    request_id: str
    status: ImageStatus
    images: List[str] = None  # Base64 encoded images
    image_paths: List[Path] = None
    error_message: str = None
    generation_time: float = None
    backend_response: Dict[str, Any] = None
    completed_at: str = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.images is None:
            self.images = []
        if self.image_paths is None:
            self.image_paths = []
        if self.metadata is None:
            self.metadata = {}
        if self.completed_at is None and self.status == ImageStatus.COMPLETED:
            self.completed_at = datetime.now().isoformat()


class ComfyUIClient:
    """ComfyUI API istemcisi"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:8188"):
        self.base_url = base_url.rstrip('/')
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=5.0, read=120.0, write=5.0, pool=120.0),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
        )
    
    async def check_health(self) -> bool:
        """Sağlık kontrolü"""
        try:
            response = await self.client.get(f"{self.base_url}/system_stats")
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"⚠️ ComfyUI sağlık kontrolü başarısız: {e}")
            return False
    
    async def get_queue_status(self) -> Dict[str, Any]:
        """Kuyruk durumunu getir"""
        try:
            response = await self.client.get(f"{self.base_url}/queue")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"❌ Kuyruk durumu alınamadı: {e}")
            return {"queue_running": [], "queue_pending": []}
    
    async def generate_image(self, request: ImageGenerationRequest) -> ImageGenerationResult:
        """Görsel üret"""
        start_time = time.time()
        
        try:
            # ComfyUI workflow oluştur
            workflow = self._create_workflow(request)
            
            # İsteği gönder
            response = await self.client.post(
                f"{self.base_url}/prompt",
                json={"prompt": workflow}
            )
            response.raise_for_status()
            
            result_data = response.json()
            prompt_id = result_data.get("prompt_id")
            
            if not prompt_id:
                raise ValueError("ComfyUI'dan prompt_id alınamadı")
            
            logger.info(f"🖼️ ComfyUI görsel üretimi başlatıldı: {prompt_id}")
            
            # Sonucu bekle
            images = await self._wait_for_completion(prompt_id, request.id)
            
            generation_time = time.time() - start_time
            
            return ImageGenerationResult(
                request_id=request.id,
                status=ImageStatus.COMPLETED,
                images=images,
                generation_time=generation_time,
                backend_response=result_data,
                metadata={"prompt_id": prompt_id, "backend": "comfyui"}
            )
            
        except Exception as e:
            logger.error(f"❌ ComfyUI görsel üretim hatası: {e}")
            return ImageGenerationResult(
                request_id=request.id,
                status=ImageStatus.FAILED,
                error_message=str(e),
                generation_time=time.time() - start_time
            )
    
    def _create_workflow(self, request: ImageGenerationRequest) -> Dict[str, Any]:
        """ComfyUI workflow oluştur"""
        return {
            "1": {
                "inputs": {
                    "text": request.prompt,
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode"
            },
            "2": {
                "inputs": {
                    "text": request.negative_prompt,
                    "clip": ["4", 1]
                },
                "class_type": "CLIPTextEncode"
            },
            "3": {
                "inputs": {
                    "seed": request.seed,
                    "steps": request.steps,
                    "cfg": request.cfg_scale,
                    "sampler_name": request.sampler,
                    "scheduler": request.scheduler,
                    "denoise": 1.0,
                    "model": ["4", 0],
                    "positive": ["1", 0],
                    "negative": ["2", 0],
                    "latent_image": ["5", 0]
                },
                "class_type": "KSampler"
            },
            "4": {
                "inputs": {
                    "ckpt_name": f"{request.model}.safetensors"
                },
                "class_type": "CheckpointLoaderSimple"
            },
            "5": {
                "inputs": {
                    "width": request.width,
                    "height": request.height,
                    "batch_size": request.batch_size
                },
                "class_type": "EmptyLatentImage"
            },
            "6": {
                "inputs": {
                    "samples": ["3", 0],
                    "vae": ["4", 2]
                },
                "class_type": "VAEDecode"
            },
            "7": {
                "inputs": {
                    "filename_prefix": f"fabrika_{request.id}",
                    "images": ["6", 0]
                },
                "class_type": "SaveImage"
            }
        }
    
    async def _wait_for_completion(self, prompt_id: str, request_id: str, timeout: int = 120) -> List[str]:
        """Tamamlanmayı bekle"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # History'den sonucu kontrol et
                response = await self.client.get(f"{self.base_url}/history/{prompt_id}")
                
                if response.status_code == 200:
                    history = response.json()
                    
                    if prompt_id in history:
                        outputs = history[prompt_id].get("outputs", {})
                        
                        # SaveImage node'undan çıktıları al
                        for node_id, node_output in outputs.items():
                            if "images" in node_output:
                                images = []
                                for img_info in node_output["images"]:
                                    # Görsel dosyasını indir
                                    img_response = await self.client.get(
                                        f"{self.base_url}/view",
                                        params={
                                            "filename": img_info["filename"],
                                            "subfolder": img_info.get("subfolder", ""),
                                            "type": img_info.get("type", "output")
                                        }
                                    )
                                    
                                    if img_response.status_code == 200:
                                        # Base64'e çevir
                                        img_base64 = base64.b64encode(img_response.content).decode('utf-8')
                                        images.append(img_base64)
                                
                                return images
                
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.warning(f"⚠️ ComfyUI sonuç kontrolü hatası: {e}")
                await asyncio.sleep(2)
        
        raise TimeoutError(f"ComfyUI görsel üretimi zaman aşımı: {timeout}s")
    
    async def close(self):
        """İstemciyi kapat"""
        await self.client.aclose()


class Auto1111Client:
    """Automatic1111 API istemcisi"""
    
    def __init__(self, base_url: str = "http://127.0.0.1:7860"):
        self.base_url = base_url.rstrip('/')
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=5.0, read=120.0, write=5.0, pool=120.0),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
        )
    
    async def check_health(self) -> bool:
        """Sağlık kontrolü"""
        try:
            response = await self.client.get(f"{self.base_url}/sdapi/v1/options")
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"⚠️ Auto1111 sağlık kontrolü başarısız: {e}")
            return False
    
    async def generate_image(self, request: ImageGenerationRequest) -> ImageGenerationResult:
        """Görsel üret"""
        start_time = time.time()
        
        try:
            payload = {
                "prompt": request.prompt,
                "negative_prompt": request.negative_prompt,
                "width": request.width,
                "height": request.height,
                "steps": request.steps,
                "cfg_scale": request.cfg_scale,
                "seed": request.seed,
                "batch_size": request.batch_size,
                "sampler_name": request.sampler,
                "scheduler": request.scheduler
            }
            
            logger.info(f"🖼️ Auto1111 görsel üretimi başlatıldı: {request.id}")
            
            response = await self.client.post(
                f"{self.base_url}/sdapi/v1/txt2img",
                json=payload
            )
            response.raise_for_status()
            
            result_data = response.json()
            images = result_data.get("images", [])
            
            generation_time = time.time() - start_time
            
            return ImageGenerationResult(
                request_id=request.id,
                status=ImageStatus.COMPLETED,
                images=images,
                generation_time=generation_time,
                backend_response=result_data,
                metadata={"backend": "auto1111"}
            )
            
        except Exception as e:
            logger.error(f"❌ Auto1111 görsel üretim hatası: {e}")
            return ImageGenerationResult(
                request_id=request.id,
                status=ImageStatus.FAILED,
                error_message=str(e),
                generation_time=time.time() - start_time
            )
    
    async def close(self):
        """İstemciyi kapat"""
        await self.client.aclose()


class ImageGenerationQueue:
    """Görsel üretim kuyruğu"""
    
    def __init__(self, max_concurrent: int = 1):
        self.max_concurrent = max_concurrent
        self.queue = asyncio.Queue()
        self.active_tasks = {}
        self.results = {}
        self.is_running = False
        self._worker_task = None
    
    async def add_request(self, request: ImageGenerationRequest) -> str:
        """İstek ekle"""
        await self.queue.put(request)
        logger.info(f"➕ Kuyruk: {request.id} eklendi (kuyruk boyutu: {self.queue.qsize()})")
        return request.id
    
    async def get_result(self, request_id: str, timeout: int = 300) -> Optional[ImageGenerationResult]:
        """Sonuç getir"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            if request_id in self.results:
                return self.results.pop(request_id)
            
            await asyncio.sleep(1)
        
        return None
    
    async def start_worker(self, backend_client):
        """Worker'ı başlat"""
        if self.is_running:
            return
        
        self.is_running = True
        self._worker_task = asyncio.create_task(self._worker_loop(backend_client))
        logger.info(f"🚀 Görsel üretim worker başlatıldı (max_concurrent: {self.max_concurrent})")
    
    async def stop_worker(self):
        """Worker'ı durdur"""
        self.is_running = False
        
        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        
        logger.info("🛑 Görsel üretim worker durduruldu")
    
    async def _worker_loop(self, backend_client):
        """Worker döngüsü"""
        while self.is_running:
            try:
                # Aktif görev sayısını kontrol et
                if len(self.active_tasks) >= self.max_concurrent:
                    await asyncio.sleep(1)
                    continue
                
                # Kuyruktan istek al
                try:
                    request = await asyncio.wait_for(self.queue.get(), timeout=1.0)
                except asyncio.TimeoutError:
                    continue
                
                # Görevi başlat
                task = asyncio.create_task(self._process_request(request, backend_client))
                self.active_tasks[request.id] = task
                
                # Tamamlanan görevleri temizle
                completed_tasks = []
                for req_id, task in self.active_tasks.items():
                    if task.done():
                        completed_tasks.append(req_id)
                
                for req_id in completed_tasks:
                    del self.active_tasks[req_id]
                
            except Exception as e:
                logger.error(f"❌ Worker döngüsü hatası: {e}")
                await asyncio.sleep(1)
    
    async def _process_request(self, request: ImageGenerationRequest, backend_client):
        """İsteği işle"""
        try:
            logger.info(f"🔄 İşleniyor: {request.id}")
            
            result = await backend_client.generate_image(request)
            self.results[request.id] = result
            
            if result.status == ImageStatus.COMPLETED:
                logger.success(f"✅ Tamamlandı: {request.id} ({result.generation_time:.1f}s)")
            else:
                logger.error(f"❌ Başarısız: {request.id} - {result.error_message}")
            
        except Exception as e:
            logger.error(f"❌ İstek işleme hatası {request.id}: {e}")
            self.results[request.id] = ImageGenerationResult(
                request_id=request.id,
                status=ImageStatus.FAILED,
                error_message=str(e)
            )


class ImageGenerator:
    """Ana görsel üretici sınıfı"""
    
    def __init__(self, backend: ImageBackend = None):
        self.backend = backend or ImageBackend(settings.SDXL_BACKEND)
        self.client = None
        self.queue = ImageGenerationQueue(max_concurrent=settings.IMAGE_CONCURRENCY)
        self._initialize_client()
        self._product_type_configs = self._get_product_type_configs()
    
    def _initialize_client(self):
        """İstemciyi başlat"""
        if self.backend == ImageBackend.COMFYUI:
            self.client = ComfyUIClient(settings.SDXL_URL)
        elif self.backend == ImageBackend.AUTO1111:
            self.client = Auto1111Client(settings.SDXL_URL)
        else:
            raise ValueError(f"Desteklenmeyen backend: {self.backend}")
    
    def _get_product_type_configs(self) -> Dict[ProductType, Dict[str, Any]]:
        """Ürün tipine özel konfigürasyonları getir"""
        return {
            # Sanat ve Tasarım
            ProductType.WALL_ART: {
                "width": 1024, "height": 1024,
                "style_suffix": ", high quality art, professional artwork, gallery worthy",
                "negative_suffix": ", low quality, blurry, pixelated, amateur"
            },
            ProductType.MINIMALIST_MAP: {
                "width": 1024, "height": 1024,
                "style_suffix": ", minimalist design, clean lines, simple, elegant",
                "negative_suffix": ", cluttered, busy, complex, ornate"
            },
            ProductType.STICKERS: {
                "width": 512, "height": 512,
                "style_suffix": ", sticker design, cute, colorful, vector style",
                "negative_suffix": ", realistic, photographic, 3d render"
            },
            ProductType.T_SHIRT_DESIGN: {
                "width": 1024, "height": 1024,
                "style_suffix": ", t-shirt design, graphic design, bold, eye-catching",
                "negative_suffix": ", photographic, realistic, 3d render"
            },
            
            # Eğitim ve Aktivite
            ProductType.COLORING_BOOK: {
                "width": 768, "height": 1024,
                "style_suffix": ", coloring book style, line art, black and white, simple outlines",
                "negative_suffix": ", colored, filled, shaded, complex details"
            },
            ProductType.PUZZLE_BOOKS: {
                "width": 768, "height": 1024,
                "style_suffix": ", puzzle design, educational, clear, organized",
                "negative_suffix": ", messy, unclear, confusing"
            },
            ProductType.WORKSHEET: {
                "width": 768, "height": 1024,
                "style_suffix": ", worksheet design, educational, clean layout",
                "negative_suffix": ", cluttered, unprofessional, messy"
            },
            ProductType.KIDS_LEARNING_MATERIALS: {
                "width": 768, "height": 1024,
                "style_suffix": ", kid-friendly, colorful, educational, fun",
                "negative_suffix": ", scary, dark, adult content, complex"
            },
            
            # Dijital Ürünler
            ProductType.DIGITAL_PLANNER: {
                "width": 768, "height": 1024,
                "style_suffix": ", planner design, organized, clean, professional",
                "negative_suffix": ", messy, disorganized, cluttered"
            },
            ProductType.NOTION_TEMPLATES: {
                "width": 1024, "height": 768,
                "style_suffix": ", modern interface, clean design, organized layout",
                "negative_suffix": ", outdated, messy, unprofessional"
            },
            ProductType.GOOGLE_SHEETS_TEMPLATES: {
                "width": 1024, "height": 768,
                "style_suffix": ", spreadsheet design, organized, professional",
                "negative_suffix": ", messy, disorganized, unprofessional"
            },
            
            # Mockup ve Sunum
            ProductType.MOCKUPS: {
                "width": 1024, "height": 1024,
                "style_suffix": ", mockup style, professional presentation, clean background",
                "negative_suffix": ", cluttered background, unprofessional, messy"
            },
            ProductType.AI_INFLUENCER: {
                "width": 768, "height": 1024,
                "style_suffix": ", portrait style, professional, attractive, social media ready",
                "negative_suffix": ", unprofessional, low quality, distorted"
            },
            
            # Davetiye ve Kartlar
            ProductType.INVITATIONS: {
                "width": 768, "height": 1024,
                "style_suffix": ", invitation design, elegant, beautiful, formal",
                "negative_suffix": ", casual, messy, unprofessional"
            },
            ProductType.BUSINESS_CARDS: {
                "width": 1024, "height": 576,
                "style_suffix": ", business card design, professional, clean, corporate",
                "negative_suffix": ", unprofessional, messy, casual"
            },
            ProductType.WEDDING_INVITATIONS: {
                "width": 768, "height": 1024,
                "style_suffix": ", wedding invitation, elegant, romantic, beautiful",
                "negative_suffix": ", casual, inappropriate, ugly"
            },
            
            # Tipografi ve Sanat
            ProductType.TYPOGRAPHY_POSTERS: {
                "width": 768, "height": 1024,
                "style_suffix": ", typography design, beautiful fonts, artistic lettering",
                "negative_suffix": ", ugly fonts, poor typography, unreadable"
            },
            ProductType.SILHOUETTE_PORTRAITS: {
                "width": 768, "height": 1024,
                "style_suffix": ", silhouette art, black and white, artistic, elegant",
                "negative_suffix": ", colored, detailed, photographic"
            },
            
            # Dijital Sanat Araçları
            ProductType.LIGHTROOM_PRESETS: {
                "width": 1024, "height": 768,
                "style_suffix": ", photo editing preset, professional photography",
                "negative_suffix": ", amateur, low quality, over-processed"
            },
            ProductType.PROCREATE_BRUSHES: {
                "width": 512, "height": 512,
                "style_suffix": ", digital brush texture, artistic, creative",
                "negative_suffix": ", low quality, pixelated, amateur"
            },
            
            # Duvar Kağıdı ve Arka Planlar
            ProductType.WALLPAPERS: {
                "width": 1024, "height": 1024,
                "style_suffix": ", wallpaper design, high resolution, beautiful",
                "negative_suffix": ", low resolution, pixelated, ugly"
            },
            ProductType.ZOOM_BACKGROUNDS: {
                "width": 1920, "height": 1080,
                "style_suffix": ", virtual background, professional, clean",
                "negative_suffix": ", distracting, unprofessional, busy"
            },
            
            # 3D ve Teknik
            ProductType.THREE_D_PRINT_FILES: {
                "width": 1024, "height": 1024,
                "style_suffix": ", 3D model visualization, technical drawing",
                "negative_suffix": ", 2D, flat, non-technical"
            },
            ProductType.DXF_CAD_PLANS: {
                "width": 1024, "height": 768,
                "style_suffix": ", technical drawing, CAD design, precise",
                "negative_suffix": ", artistic, imprecise, sketchy"
            },
            
            # Varsayılan konfigürasyon
            "default": {
                "width": 1024, "height": 1024,
                "style_suffix": ", high quality, professional",
                "negative_suffix": ", low quality, blurry, amateur"
            }
        }
    
    async def check_backend_health(self) -> bool:
        """Backend sağlık kontrolü"""
        if not self.client:
            return False
        
        is_healthy = await self.client.check_health()
        
        if is_healthy:
            logger.success(f"✅ {self.backend.value} hazır")
        else:
            logger.warning(f"⚠️ {self.backend.value} erişilemez")
        
        return is_healthy
    
    async def generate_single_image(self, 
                                   prompt: str,
                                   negative_prompt: str = "",
                                   product_type: ProductType = None,
                                   **kwargs) -> ImageGenerationResult:
        """Tek görsel üret"""
        
        # Ürün tipine özel konfigürasyonları al
        product_config = self._product_type_configs.get(product_type, self._product_type_configs["default"])
        
        # Prompt'u ürün tipine göre optimize et
        optimized_prompt = prompt + product_config["style_suffix"]
        optimized_negative = (negative_prompt or "") + product_config["negative_suffix"]
        
        # Varsayılan parametreleri uygula
        params = {
            "width": kwargs.get("width", product_config["width"]),
            "height": kwargs.get("height", product_config["height"]),
            "steps": settings.SDXL_DEFAULTS["steps"],
            "cfg_scale": settings.SDXL_DEFAULTS["cfg"],
            "backend": self.backend
        }
        params.update(kwargs)
        
        request = ImageGenerationRequest(
            prompt=optimized_prompt,
            negative_prompt=optimized_negative,
            **params
        )
        
        logger.info(f"🖼️ Tek görsel üretimi ({product_type.value if product_type else 'default'}): {request.id}")
        
        # Sağlık kontrolü
        if not await self.check_backend_health():
            return ImageGenerationResult(
                request_id=request.id,
                status=ImageStatus.FAILED,
                error_message=f"{self.backend.value} backend'i erişilemez"
            )
        
        # Retry mekanizması
        max_retries = 3
        for attempt in range(max_retries):
            try:
                result = await self.client.generate_image(request)
                
                # Metadata'ya ürün tipi bilgisini ekle
                if result.metadata is None:
                    result.metadata = {}
                result.metadata.update({
                    "product_type": product_type.value if product_type else None,
                    "original_prompt": prompt,
                    "optimized_prompt": optimized_prompt
                })
                
                if result.status == ImageStatus.COMPLETED:
                    return result
                elif attempt < max_retries - 1:
                    logger.warning(f"🔁 Retry {attempt + 1}/{max_retries}: {request.id}")
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                else:
                    return result
                    
            except Exception as e:
                if attempt < max_retries - 1:
                    logger.warning(f"🔁 Retry {attempt + 1}/{max_retries} - Hata: {e}")
                    await asyncio.sleep(2 ** attempt)
                else:
                    return ImageGenerationResult(
                        request_id=request.id,
                        status=ImageStatus.FAILED,
                        error_message=str(e)
                    )
    
    async def generate_batch_images(self, 
                                   prompts: List[str],
                                   negative_prompts: Optional[List[str]] = None,
                                   product_type: ProductType = None,
                                   **kwargs) -> List[ImageGenerationResult]:
        """Toplu görsel üret"""
        
        if negative_prompts is None:
            negative_prompts = [""] * len(prompts)
        elif len(negative_prompts) != len(prompts):
            negative_prompts = negative_prompts * len(prompts)
            negative_prompts = negative_prompts[:len(prompts)]
        
        logger.info(f"🖼️ Toplu görsel üretimi ({product_type.value if product_type else 'default'}): {len(prompts)} görsel")
        
        # Sağlık kontrolü
        if not await self.check_backend_health():
            return [
                ImageGenerationResult(
                    request_id=str(uuid.uuid4()),
                    status=ImageStatus.FAILED,
                    error_message=f"{self.backend.value} backend'i erişilemez"
                ) for _ in prompts
            ]
        
        # Ürün tipine özel konfigürasyonları al
        configs = self._get_product_type_configs()
        product_config = configs.get(product_type, configs["default"])
        
        # Worker'ı başlat
        await self.queue.start_worker(self.client)
        
        try:
            # İstekleri kuyruğa ekle
            request_ids = []
            for prompt, neg_prompt in zip(prompts, negative_prompts):
                # Prompt'ları ürün tipine göre optimize et
                optimized_prompt = prompt + product_config["style_suffix"]
                optimized_negative = (neg_prompt or "") + product_config["negative_suffix"]
                
                params = {
                    "width": kwargs.get("width", product_config["width"]),
                    "height": kwargs.get("height", product_config["height"]),
                    "steps": settings.SDXL_DEFAULTS["steps"],
                    "cfg_scale": settings.SDXL_DEFAULTS["cfg"],
                    "backend": self.backend,
                    "product_type": product_type
                }
                params.update(kwargs)
                
                request = ImageGenerationRequest(
                    prompt=optimized_prompt,
                    negative_prompt=optimized_negative,
                    **params
                )
                
                request_id = await self.queue.add_request(request)
                request_ids.append(request_id)
            
            # Sonuçları bekle
            results = []
            for request_id in request_ids:
                result = await self.queue.get_result(request_id, timeout=300)
                if result is None:
                    result = ImageGenerationResult(
                        request_id=request_id,
                        status=ImageStatus.FAILED,
                        error_message="Zaman aşımı"
                    )
                # Metadata'ya ürün tipi bilgisini ekle
                if result.metadata is None:
                    result.metadata = {}
                result.metadata["product_type"] = product_type.value if product_type else None
                
                results.append(result)
            
            return results
            
        finally:
            await self.queue.stop_worker()
    
    async def save_images(self, 
                         result: ImageGenerationResult, 
                         output_dir: Optional[Path] = None,
                         filename_prefix: str = "image") -> List[Path]:
        """Görselleri kaydet"""
        
        if result.status != ImageStatus.COMPLETED or not result.images:
            raise ValueError("Kaydedilecek görsel yok")
        
        if output_dir is None:
            output_dir = settings.OUTPUTS_DIR / "images"
        
        output_dir.mkdir(parents=True, exist_ok=True)
        
        saved_paths = []
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        for i, img_base64 in enumerate(result.images):
            try:
                # Base64'ü decode et
                img_data = base64.b64decode(img_base64)
                
                # PIL Image oluştur
                img = Image.open(BytesIO(img_data))
                
                # Dosya adı oluştur
                filename = f"{filename_prefix}_{timestamp}_{i+1}.png"
                filepath = output_dir / filename
                
                # Kaydet
                img.save(filepath, "PNG", dpi=(300, 300))
                saved_paths.append(filepath)
                
                logger.info(f"💾 Görsel kaydedildi: {filename}")
                
            except Exception as e:
                logger.error(f"❌ Görsel kaydetme hatası {i+1}: {e}")
                continue
        
        # Result'a path'leri ekle
        result.image_paths = saved_paths
        
        return saved_paths
    
    async def close(self):
        """Kaynakları temizle"""
        await self.queue.stop_worker()
        if self.client:
            await self.client.close()


# Convenience functions
async def generate_image_from_prompt(prompt: str, 
                                    negative_prompt: str = "",
                                    product_type: ProductType = None,
                                    backend: ImageBackend = None,
                                    **kwargs) -> ImageGenerationResult:
    """Prompt'tan görsel üret"""
    generator = ImageGenerator(backend)
    try:
        return await generator.generate_single_image(prompt, negative_prompt, product_type, **kwargs)
    finally:
        await generator.close()


async def generate_images_from_prompts(prompts: List[str],
                                     negative_prompts: Optional[List[str]] = None,
                                     product_type: ProductType = None,
                                     backend: ImageBackend = None,
                                     **kwargs) -> List[ImageGenerationResult]:
    """Prompt'lardan görsel üret"""
    generator = ImageGenerator(backend)
    try:
        return await generator.generate_batch_images(prompts, negative_prompts, product_type, **kwargs)
    finally:
        await generator.close()


if __name__ == "__main__":
    # Test kodu
    async def test_image_generation():
        logger.info("🧪 Görsel üretimi test ediliyor...")
        
        # Test prompt'ı
        prompt = "a cute cat sitting in a garden, digital art, high quality"
        negative_prompt = "blurry, low quality, watermark"
        
        # Görsel üret
        result = await generate_image_from_prompt(
            prompt=prompt,
            negative_prompt=negative_prompt,
            product_type=ProductType.WALL_ART,
            width=512,
            height=512,
            steps=20
        )
        
        print(f"\n🖼️ Görsel Üretim Sonucu:")
        print(f"ID: {result.request_id}")
        print(f"Durum: {result.status.value}")
        print(f"Süre: {result.generation_time:.1f}s")
        print(f"Görsel sayısı: {len(result.images)}")
        
        if result.error_message:
            print(f"Hata: {result.error_message}")
    
    # Test'i çalıştır
    asyncio.run(test_image_generation())