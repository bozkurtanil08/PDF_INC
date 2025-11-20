#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v2.0 - Ollama LLM İstemcisi
httpx.stream, watchdog, retry, fallback modeller ve cancel event desteği
"""

import asyncio
import json
import random
import time
from typing import AsyncGenerator, Dict, List, Optional, Union, Callable
from dataclasses import dataclass
from contextlib import asynccontextmanager

import httpx
from loguru import logger

import settings


@dataclass
class GenerationRequest:
    """Üretim isteği veri sınıfı"""
    prompt: str
    model: str
    system: Optional[str] = None
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    stream: bool = True
    options: Optional[Dict] = None


@dataclass
class GenerationResponse:
    """Üretim yanıtı veri sınıfı"""
    content: str
    model: str
    total_duration: Optional[int] = None
    load_duration: Optional[int] = None
    prompt_eval_count: Optional[int] = None
    eval_count: Optional[int] = None
    done: bool = True
    error: Optional[str] = None


class OllamaConnectionError(Exception):
    """Ollama bağlantı hatası"""
    pass


class OllamaTimeoutError(Exception):
    """Ollama timeout hatası"""
    pass


class OllamaModelError(Exception):
    """Ollama model hatası"""
    pass


class WatchdogTimer:
    """Watchdog timer sınıfı"""
    
    def __init__(self, timeout: float, callback: Callable):
        self.timeout = timeout
        self.callback = callback
        self._task: Optional[asyncio.Task] = None
        self._cancelled = False
    
    async def start(self):
        """Timer'ı başlat"""
        self._cancelled = False
        self._task = asyncio.create_task(self._run())
    
    async def _run(self):
        """Timer çalıştır"""
        try:
            await asyncio.sleep(self.timeout)
            if not self._cancelled:
                await self.callback()
        except asyncio.CancelledError:
            pass
    
    def reset(self):
        """Timer'ı sıfırla"""
        if self._task and not self._task.done():
            self._task.cancel()
        asyncio.create_task(self.start())
    
    def cancel(self):
        """Timer'ı iptal et"""
        self._cancelled = True
        if self._task and not self._task.done():
            self._task.cancel()


class RetryManager:
    """Retry yönetimi sınıfı"""
    
    def __init__(self, max_retries: int = 5, base_delay: float = 1.0, max_delay: float = 20.0):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
    
    def calculate_delay(self, attempt: int) -> float:
        """Exponential backoff + jitter hesapla"""
        delay = min(self.base_delay * (2 ** attempt), self.max_delay)
        jitter = random.uniform(0.1, 0.3) * delay
        return delay + jitter
    
    async def execute(self, func: Callable, *args, **kwargs):
        """Retry ile fonksiyon çalıştır"""
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                return await func(*args, **kwargs)
            
            except (httpx.ConnectError, httpx.TimeoutException, OllamaConnectionError) as e:
                last_exception = e
                
                if attempt == self.max_retries:
                    logger.error(f"🛑 Maksimum retry sayısına ulaşıldı: {e}")
                    raise
                
                delay = self.calculate_delay(attempt)
                logger.warning(f"🔁 Retry {attempt + 1}/{self.max_retries}, {delay:.1f}s bekle: {e}")
                await asyncio.sleep(delay)
            
            except Exception as e:
                # Diğer hatalar için retry yapma
                logger.error(f"❌ Retry yapılamayan hata: {e}")
                raise
        
        raise last_exception


class OllamaClient:
    """Ollama LLM İstemcisi"""
    
    def __init__(self):
        self.base_url = settings.SERVER_OLLAMA
        self.primary_model = settings.OLLAMA_MODEL_PRIMARY
        self.fallback_models = settings.OLLAMA_FALLBACKS
        self.timeout = httpx.Timeout(
            connect=settings.CONNECT_TIMEOUT,
            read=settings.READ_TIMEOUT,
            write=settings.CONNECT_TIMEOUT,
            pool=settings.READ_TIMEOUT
        )
        self.retry_manager = RetryManager(
            max_retries=settings.RETRIES,
            base_delay=1.0,
            max_delay=settings.BACKOFF_MAX
        )
        self._client: Optional[httpx.AsyncClient] = None
        self._cancel_event = asyncio.Event()
    
    async def __aenter__(self):
        """Async context manager giriş"""
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=self.timeout,
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager çıkış"""
        if self._client:
            await self._client.aclose()
    
    def cancel(self):
        """İşlemi iptal et"""
        self._cancel_event.set()
        logger.info("🛑 İptal: Ollama işlemi iptal edildi")
    
    def reset_cancel(self):
        """İptal durumunu sıfırla"""
        self._cancel_event.clear()
    
    async def health_check(self) -> bool:
        """Ollama sunucu sağlık kontrolü"""
        try:
            if not self._client:
                raise OllamaConnectionError("Client başlatılmamış")
            
            response = await self._client.get("/api/tags")
            if response.status_code == 200:
                logger.success("✅ Health: Ollama sunucusu hazır")
                return True
            else:
                logger.error(f"❌ Health: Ollama yanıt kodu {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"❌ Health: Ollama bağlantı hatası: {e}")
            return False
    
    async def list_models(self) -> List[str]:
        """Mevcut modelleri listele"""
        try:
            if not self._client:
                raise OllamaConnectionError("Client başlatılmamış")
            
            response = await self._client.get("/api/tags")
            response.raise_for_status()
            
            data = response.json()
            models = [model["name"] for model in data.get("models", [])]
            
            logger.info(f"ℹ️ Mevcut modeller: {', '.join(models)}")
            return models
            
        except Exception as e:
            logger.error(f"❌ Model listesi alınamadı: {e}")
            return []
    
    async def pull_model(self, model: str) -> bool:
        """Model indir"""
        try:
            if not self._client:
                raise OllamaConnectionError("Client başlatılmamış")
            
            logger.info(f"⬇️ Pull: {model} modeli indiriliyor...")
            
            async with self._client.stream(
                "POST",
                "/api/pull",
                json={"name": model},
                timeout=httpx.Timeout(connect=5, read=300)  # Model indirme için uzun timeout
            ) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if self._cancel_event.is_set():
                        logger.warning("🛑 İptal: Model indirme iptal edildi")
                        return False
                    
                    if line.strip():
                        try:
                            data = json.loads(line)
                            status = data.get("status", "")
                            
                            if "downloading" in status.lower():
                                completed = data.get("completed", 0)
                                total = data.get("total", 0)
                                if total > 0:
                                    percent = (completed / total) * 100
                                    logger.info(f"⬇️ Pull: {model} %{percent:.1f} tamamlandı")
                            
                            elif data.get("status") == "success":
                                logger.success(f"✅ Pull: {model} modeli başarıyla indirildi")
                                return True
                                
                        except json.JSONDecodeError:
                            continue
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Pull: {model} model indirme hatası: {e}")
            return False
    
    async def ensure_model(self, model: str) -> bool:
        """Modelin mevcut olduğundan emin ol"""
        models = await self.list_models()
        
        if model in models:
            return True
        
        logger.info(f"ℹ️ Model bulunamadı, indiriliyor: {model}")
        return await self.pull_model(model)
    
    async def _generate_stream(self, request: GenerationRequest) -> AsyncGenerator[str, None]:
        """Stream üretim (internal)"""
        if not self._client:
            raise OllamaConnectionError("Client başlatılmamış")
        
        # Model kontrolü
        if not await self.ensure_model(request.model):
            raise OllamaModelError(f"Model hazırlanamadı: {request.model}")
        
        # Request payload
        payload = {
            "model": request.model,
            "prompt": request.prompt,
            "stream": True,
            "options": request.options or {}
        }
        
        if request.system:
            payload["system"] = request.system
        
        if request.temperature is not None:
            payload["options"]["temperature"] = request.temperature
        
        if request.max_tokens:
            payload["options"]["num_predict"] = request.max_tokens
        
        logger.info(f"📡 Stream: {request.model} ile üretim başladı")
        
        # Watchdog timer
        watchdog_triggered = False
        
        async def watchdog_callback():
            nonlocal watchdog_triggered
            watchdog_triggered = True
            logger.warning(f"⚠️ Idle: {settings.WATCHDOG_IDLE}s boyunca veri gelmedi")
        
        watchdog = WatchdogTimer(settings.WATCHDOG_IDLE, watchdog_callback)
        await watchdog.start()
        
        try:
            async with self._client.stream(
                "POST",
                "/api/generate",
                json=payload
            ) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    # İptal kontrolü
                    if self._cancel_event.is_set():
                        logger.warning("🛑 İptal: Stream iptal edildi")
                        break
                    
                    # Watchdog kontrolü
                    if watchdog_triggered:
                        logger.error("⚠️ Idle: Watchdog timeout")
                        raise OllamaTimeoutError("Watchdog timeout")
                    
                    # Watchdog reset
                    watchdog.reset()
                    
                    if line.strip():
                        try:
                            data = json.loads(line)
                            
                            if "response" in data:
                                chunk = data["response"]
                                if chunk:
                                    yield chunk
                            
                            if data.get("done", False):
                                logger.success("✅ Stream: Üretim tamamlandı")
                                break
                                
                        except json.JSONDecodeError as e:
                            logger.warning(f"⚠️ JSON parse hatası: {e}")
                            continue
        
        finally:
            watchdog.cancel()
    
    async def generate_stream(self, request: GenerationRequest) -> AsyncGenerator[str, None]:
        """Retry ile stream üretim"""
        async def _stream_wrapper():
            async for chunk in self._generate_stream(request):
                yield chunk
        
        # Retry wrapper
        async def _retry_stream():
            return self._generate_stream(request)
        
        try:
            stream_gen = await self.retry_manager.execute(_retry_stream)
            async for chunk in stream_gen:
                yield chunk
        except Exception as e:
            logger.error(f"❌ Stream üretim hatası: {e}")
            raise
    
    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        """Tam metin üretimi"""
        content_parts = []
        model_used = request.model
        
        try:
            async for chunk in self.generate_stream(request):
                content_parts.append(chunk)
            
            content = "".join(content_parts)
            
            return GenerationResponse(
                content=content,
                model=model_used,
                done=True
            )
            
        except Exception as e:
            logger.error(f"❌ Üretim hatası: {e}")
            return GenerationResponse(
                content="",
                model=model_used,
                done=False,
                error=str(e)
            )
    
    async def generate_with_fallback(self, 
                                   prompt: str, 
                                   system: Optional[str] = None,
                                   temperature: float = 0.7,
                                   max_tokens: Optional[int] = None) -> GenerationResponse:
        """Fallback modeller ile üretim"""
        models_to_try = [self.primary_model] + self.fallback_models
        
        for i, model in enumerate(models_to_try):
            try:
                logger.info(f"🧠 Prompt: {model} ile deneniyor ({i+1}/{len(models_to_try)})")
                
                request = GenerationRequest(
                    prompt=prompt,
                    model=model,
                    system=system,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                
                response = await self.generate(request)
                
                if response.done and not response.error:
                    logger.success(f"✅ Başarılı: {model} ile üretim tamamlandı")
                    return response
                else:
                    logger.warning(f"⚠️ {model} başarısız: {response.error}")
                    
            except Exception as e:
                logger.warning(f"⚠️ {model} hatası: {e}")
                
                if i < len(models_to_try) - 1:
                    logger.info(f"🔄 Fallback: {models_to_try[i+1]} modeline geçiliyor")
                    continue
        
        # Tüm modeller başarısız
        logger.error("❌ Tüm fallback modeller başarısız")
        return GenerationResponse(
            content="",
            model=self.primary_model,
            done=False,
            error="Tüm modeller başarısız"
        )
    
    async def generate_batch(self, 
                           prompts: List[str], 
                           system: Optional[str] = None,
                           temperature: float = 0.7,
                           max_tokens: Optional[int] = None,
                           max_concurrent: int = 3) -> List[GenerationResponse]:
        """Batch üretim"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def _generate_single(prompt: str) -> GenerationResponse:
            async with semaphore:
                return await self.generate_with_fallback(
                    prompt=prompt,
                    system=system,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
        
        logger.info(f"🧠 Batch: {len(prompts)} prompt işleniyor (max {max_concurrent} eşzamanlı)")
        
        tasks = [_generate_single(prompt) for prompt in prompts]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Exception'ları handle et
        results = []
        for i, response in enumerate(responses):
            if isinstance(response, Exception):
                logger.error(f"❌ Batch {i+1} hatası: {response}")
                results.append(GenerationResponse(
                    content="",
                    model=self.primary_model,
                    done=False,
                    error=str(response)
                ))
            else:
                results.append(response)
        
        successful = sum(1 for r in results if r.done)
        logger.info(f"🏁 Batch tamamlandı: {successful}/{len(prompts)} başarılı")
        
        return results


# Convenience functions
async def generate_text(prompt: str, 
                       system: Optional[str] = None,
                       temperature: float = 0.7,
                       max_tokens: Optional[int] = None) -> str:
    """Basit metin üretimi"""
    async with OllamaClient() as client:
        response = await client.generate_with_fallback(
            prompt=prompt,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return response.content


async def generate_texts(prompts: List[str],
                        system: Optional[str] = None,
                        temperature: float = 0.7,
                        max_tokens: Optional[int] = None) -> List[str]:
    """Batch metin üretimi"""
    async with OllamaClient() as client:
        responses = await client.generate_batch(
            prompts=prompts,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens
        )
        return [r.content for r in responses]


if __name__ == "__main__":
    # Test kodu
    async def test_ollama():
        logger.info("🧪 Ollama client test ediliyor...")
        
        async with OllamaClient() as client:
            # Health check
            healthy = await client.health_check()
            if not healthy:
                logger.error("❌ Ollama sunucusu hazır değil")
                return
            
            # Model listesi
            models = await client.list_models()
            logger.info(f"Mevcut modeller: {models}")
            
            # Test üretimi
            response = await client.generate_with_fallback(
                prompt="Merhaba, nasılsın?",
                temperature=0.7
            )
            
            if response.done:
                logger.success(f"✅ Test başarılı: {response.content[:100]}...")
            else:
                logger.error(f"❌ Test başarısız: {response.error}")
    
    asyncio.run(test_ollama())