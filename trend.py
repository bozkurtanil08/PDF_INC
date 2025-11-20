#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v2.0 - Trend Analizi Modülü
Google Trends, RSS/News, Reddit ve Pinterest analizi
"""

import asyncio
import json
import re
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from urllib.parse import quote_plus, urljoin

import httpx
import aiohttp
import async_timeout
import feedparser
from pytrends.request import TrendReq
from bs4 import BeautifulSoup
from loguru import logger
import pandas as pd

import settings
from storage import file_manager

# AsyncFetcher için varsayılan başlıklar
DEFAULT_HEADERS = {
    "User-Agent": "DigitalProductFactory/2.0 (+https://example.local)",
    "Accept": "*/*",
}


class AsyncFetcher:
    """Gelişmiş async HTTP istemcisi - Wikipedia API, RSS feeds ve diğer kaynaklar için"""
    
    def __init__(self, timeout=10, max_retries=2, concurrency=8, headers=None):
        self.timeout = timeout
        self.max_retries = max_retries
        self.semaphore = asyncio.Semaphore(concurrency)
        self.headers = {**DEFAULT_HEADERS, **(headers or {})}
    
    async def _fetch_json(self, session: aiohttp.ClientSession, url: str) -> Dict[str, Any]:
        """JSON veri çekme"""
        async with self.semaphore:
            for attempt in range(self.max_retries + 1):
                try:
                    async with async_timeout.timeout(self.timeout):
                        async with session.get(url) as resp:
                            resp.raise_for_status()
                            return await resp.json()
                except Exception as e:
                    if attempt == self.max_retries:
                        raise
                    await asyncio.sleep(0.5 * (attempt + 1))
    
    async def _fetch_text(self, session: aiohttp.ClientSession, url: str) -> str:
        """Metin veri çekme"""
        async with self.semaphore:
            for attempt in range(self.max_retries + 1):
                try:
                    async with async_timeout.timeout(self.timeout):
                        async with session.get(url) as resp:
                            resp.raise_for_status()
                            return await resp.text()
                except Exception as e:
                    if attempt == self.max_retries:
                        raise
                    await asyncio.sleep(0.5 * (attempt + 1))
    
    async def _fetch_one(self, session: aiohttp.ClientSession, url: str) -> Tuple[str, Any, str]:
        """Tek URL'den veri çek. Dönüş: (url, data_or_error, kind)
        kind: 'json' | 'rss' | 'text' | 'error'
        """
        try:
            if "wikipedia.org/api/rest_v1" in url or "wiktionary.org/api/rest_v1" in url:
                data = await self._fetch_json(session, url)
                return (url, data, "json")
            elif url.endswith(".rss") or "rss" in url or "feeds." in url:
                text = await self._fetch_text(session, url)
                parsed = feedparser.parse(text)
                return (url, parsed, "rss")
            else:
                text = await self._fetch_text(session, url)
                return (url, text, "text")
        except Exception as e:
            return (url, f"{type(e).__name__}: {e}", "error")
    
    async def fetch_all(self, urls: List[str]) -> List[Tuple[str, Any, str]]:
        """Çoklu URL'den eşzamanlı veri çekme"""
        conn = aiohttp.TCPConnector(ssl=False)  # SSL sertifika sorunları için
        async with aiohttp.ClientSession(headers=self.headers, connector=conn) as session:
            tasks = [asyncio.create_task(self._fetch_one(session, u)) for u in urls]
            return await asyncio.gather(*tasks, return_exceptions=False)


@dataclass
class TrendAnalysisRequest:
    """Trend analizi isteği"""
    sources: List[str] = None
    keywords: List[str] = None
    geo: str = 'US'
    timeframe: str = 'today 3-m'
    max_results: int = 50
    categories: List[str] = None
    
    def __post_init__(self):
        if self.sources is None:
            self.sources = ['google', 'rss', 'reddit', 'pinterest']
        if self.keywords is None:
            self.keywords = []
        if self.categories is None:
            self.categories = []


@dataclass
class TrendItem:
    """Trend öğesi veri sınıfı"""
    keyword: str
    score: float
    source: str
    category: str
    related_terms: List[str]
    search_volume: Optional[int] = None
    growth_rate: Optional[float] = None
    timestamp: str = None
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()
        if self.metadata is None:
            self.metadata = {}


@dataclass
class TrendAnalysisResult:
    """Trend analizi sonucu - Otomatik özelliklerle zenginleştirilmiş"""
    trends: List[TrendItem]
    analysis_time: str
    sources_used: List[str]
    total_keywords: int
    top_categories: List[str]
    summary: str
    # Yeni otomatik alanlar
    best_categories: Optional[List[str]] = None
    recommended_product_type: Optional[str] = None
    auto_generated_prompts: Optional[List[str]] = None


class GoogleTrendsAnalyzer:
    """Google Trends analiz sınıfı"""
    
    def __init__(self):
        self.pytrends = None
        self.weight = settings.TREND_WEIGHTS["google"]
    
    def _init_pytrends(self):
        """PyTrends başlat - method_whitelist uyumluluk düzeltmesi ile"""
        try:
            # Önce basit başlatmayı dene
            try:
                self.pytrends = TrendReq(
                    hl='en-US', 
                    tz=360,
                    timeout=(10, 25),
                    retries=2,
                    backoff_factor=0.1
                )
            except TypeError as te:
                if 'method_whitelist' in str(te):
                    # method_whitelist hatası varsa, daha basit başlatma
                    logger.warning(f"⚠️ method_whitelist hatası, basit başlatma deneniyor: {te}")
                    self.pytrends = TrendReq(hl='en-US', tz=360)
                else:
                    raise te
            return True
        except Exception as e:
            logger.error(f"❌ Google Trends başlatma hatası: {e}")
            return False
    
    async def get_trending_searches(self, geo: str = 'US') -> List[TrendItem]:
        """Güncel trend aramalarını getir"""
        trends = []
        
        try:
            if not self.pytrends:
                if not self._init_pytrends():
                    return trends
            
            logger.info("📈 Google Trends: Güncel trendler alınıyor...")
            
            # Günlük trend aramalar
            daily_trends = self.pytrends.trending_searches(pn=geo)
            
            for i, keyword in enumerate(daily_trends[0].head(20).values):
                score = (20 - i) * self.weight  # Sıralamaya göre skor
                
                trend = TrendItem(
                    keyword=keyword,
                    score=score,
                    source="google_trends",
                    category="daily_trending",
                    related_terms=[],
                    metadata={"geo": geo, "rank": i + 1}
                )
                trends.append(trend)
            
            logger.success(f"✅ Google Trends: {len(trends)} trend alındı")
            
        except Exception as e:
            logger.error(f"❌ Google Trends hatası: {e}")
        
        return trends
    
    async def get_interest_over_time(self, keywords: List[str]) -> List[TrendItem]:
        """Anahtar kelimelerin zaman içindeki ilgisini getir"""
        trends = []
        
        try:
            if not self.pytrends:
                if not self._init_pytrends():
                    return trends
            
            # Batch'ler halinde işle (max 5 keyword)
            for i in range(0, len(keywords), 5):
                batch = keywords[i:i+5]
                
                try:
                    self.pytrends.build_payload(
                        batch, 
                        cat=0, 
                        timeframe='today 3-m',
                        geo='US'
                    )
                    
                    interest_df = self.pytrends.interest_over_time()
                    
                    if not interest_df.empty:
                        for keyword in batch:
                            if keyword in interest_df.columns:
                                avg_interest = interest_df[keyword].mean()
                                recent_interest = interest_df[keyword].tail(4).mean()
                                growth_rate = (recent_interest - avg_interest) / max(avg_interest, 1)
                                
                                score = (avg_interest + recent_interest * 2) * self.weight / 100
                                
                                trend = TrendItem(
                                    keyword=keyword,
                                    score=score,
                                    source="google_trends",
                                    category="interest_over_time",
                                    related_terms=[],
                                    search_volume=int(avg_interest),
                                    growth_rate=growth_rate,
                                    metadata={
                                        "avg_interest": avg_interest,
                                        "recent_interest": recent_interest
                                    }
                                )
                                trends.append(trend)
                    
                    # Rate limiting
                    await asyncio.sleep(1)
                    
                except Exception as e:
                    logger.warning(f"⚠️ Google Trends batch hatası: {e}")
                    continue
            
            logger.success(f"✅ Google Trends: {len(trends)} keyword analizi tamamlandı")
            
        except Exception as e:
            logger.error(f"❌ Google Trends interest analizi hatası: {e}")
        
        return trends


class RSSNewsAnalyzer:
    """RSS/News analiz sınıfı"""
    
    def __init__(self):
        self.weight = settings.TREND_WEIGHTS["rss"]
        self.rss_feeds = [
            "https://feeds.feedburner.com/TechCrunch",
            "https://rss.cnn.com/rss/edition.rss",
            "https://feeds.bbci.co.uk/news/rss.xml",
            "https://www.reddit.com/r/technology/.rss",
            "https://www.reddit.com/r/business/.rss",
            "https://trends.google.com/trends/trendingsearches/daily/rss?geo=US",
            "https://feeds.reuters.com/reuters/businessNews",
            "https://feeds.reuters.com/reuters/technologyNews",
            "https://www.wired.com/feed/rss",
            "https://feeds.feedburner.com/venturebeat/SZYF",
            "https://feeds.feedburner.com/oreilly/radar",
            "https://feeds.feedburner.com/fastcompany/headlines",
            "https://feeds.feedburner.com/entrepreneur/latest",
            "https://feeds.feedburner.com/inc/headlines",
            "https://feeds.feedburner.com/time/business",
            "https://feeds.feedburner.com/forbes/business"
        ]
    
    async def analyze_rss_feeds(self) -> List[TrendItem]:
        """RSS feed'lerini analiz et - AsyncFetcher ile"""
        trends = []
        
        logger.info("📰 RSS/News: Feed'ler analiz ediliyor...")
        
        # AsyncFetcher ile tüm RSS feed'lerini eşzamanlı çek
        fetcher = AsyncFetcher(timeout=30, max_retries=2, concurrency=4)
        results = await fetcher.fetch_all(self.rss_feeds)
        
        for url, data, kind in results:
            try:
                if kind == "error":
                    logger.warning(f"⚠️ RSS feed hatası {url}: {data}")
                    continue
                
                if kind == "rss":
                    feed = data  # feedparser.parse sonucu
                    
                    for entry in feed.entries[:10]:  # Son 10 haber
                        title = entry.get('title', '')
                        summary = entry.get('summary', '')
                        
                        # Anahtar kelimeleri çıkar
                        keywords = self._extract_keywords(title + " " + summary)
                        
                        for keyword in keywords:
                            score = self.weight * (1 + len(keywords) * 0.1)
                            
                            trend = TrendItem(
                                keyword=keyword,
                                score=score,
                                source="rss_news",
                                category="news",
                                related_terms=keywords,
                                metadata={
                                    "title": title,
                                    "feed_url": url,
                                    "published": entry.get('published', '')
                                }
                            )
                            trends.append(trend)
                else:
                    logger.warning(f"⚠️ Beklenmeyen veri tipi {kind} for {url}")
                    
            except Exception as e:
                logger.warning(f"⚠️ RSS analiz hatası {url}: {e}")
                continue
        
        logger.success(f"✅ RSS/News: {len(trends)} trend alındı")
        return trends
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Metinden anahtar kelimeleri çıkar"""
        # Basit keyword extraction
        text = re.sub(r'[^a-zA-Z\s]', '', text.lower())
        words = text.split()
        
        # Stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
            'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we',
            'they', 'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'its',
            'our', 'their', 'from', 'up', 'about', 'into', 'over', 'after'
        }
        
        # Filtrele ve 2+ karakter olanları al
        keywords = [
            word for word in words 
            if len(word) > 2 and word not in stop_words
        ]
        
        # Frekansa göre sırala ve ilk 5'ini al
        word_freq = {}
        for word in keywords:
            word_freq[word] = word_freq.get(word, 0) + 1
        
        sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, freq in sorted_words[:5] if freq > 1]


class RedditAnalyzer:
    """Reddit analiz sınıfı"""
    
    def __init__(self):
        self.weight = settings.TREND_WEIGHTS["reddit"]
        self.subreddits = [
            "technology", "business", "entrepreneur", "startups",
            "design", "art", "crafts", "DIY", "productivity",
            "investing", "personalfinance", "marketing"
        ]
    
    async def analyze_reddit_trends(self) -> List[TrendItem]:
        """Reddit trendlerini analiz et - AsyncFetcher ile"""
        trends = []
        
        logger.info("🔴 Reddit: Subreddit'ler analiz ediliyor...")
        
        # Reddit API URL'lerini hazırla
        reddit_urls = [
            f"https://www.reddit.com/r/{subreddit}/hot.json?limit=25"
            for subreddit in self.subreddits
        ]
        
        # AsyncFetcher ile tüm subreddit'leri eşzamanlı çek
        fetcher = AsyncFetcher(
            timeout=30, 
            max_retries=2, 
            concurrency=3,  # Reddit rate limiting için düşük
            headers={"User-Agent": "TrendAnalyzer/1.0"}
        )
        results = await fetcher.fetch_all(reddit_urls)
        
        for url, data, kind in results:
            try:
                if kind == "error":
                    subreddit = url.split('/r/')[1].split('/')[0]
                    logger.warning(f"⚠️ Reddit r/{subreddit} hatası: {data}")
                    continue
                
                if kind == "json":
                    subreddit = url.split('/r/')[1].split('/')[0]
                    posts = data.get('data', {}).get('children', [])
                    
                    for post in posts:
                        post_data = post.get('data', {})
                        title = post_data.get('title', '')
                        upvotes = post_data.get('ups', 0)
                        comments = post_data.get('num_comments', 0)
                        
                        # Skor hesapla (upvote + comment sayısına göre)
                        engagement_score = upvotes + (comments * 2)
                        score = (engagement_score / 1000) * self.weight
                        
                        # Başlıktan anahtar kelimeler çıkar
                        keywords = self._extract_reddit_keywords(title)
                        
                        for keyword in keywords:
                            trend = TrendItem(
                                keyword=keyword,
                                score=score,
                                source="reddit",
                                category=subreddit,
                                related_terms=keywords,
                                metadata={
                                    "title": title,
                                    "subreddit": subreddit,
                                    "upvotes": upvotes,
                                    "comments": comments,
                                    "engagement_score": engagement_score
                                }
                            )
                            trends.append(trend)
                else:
                    logger.warning(f"⚠️ Beklenmeyen veri tipi {kind} for {url}")
                    
            except Exception as e:
                logger.warning(f"⚠️ Reddit analiz hatası {url}: {e}")
                continue
        
        logger.success(f"✅ Reddit: {len(trends)} trend alındı")
        return trends
    
    def _extract_reddit_keywords(self, title: str) -> List[str]:
        """Reddit başlığından anahtar kelimeler çıkar"""
        # Özel karakterleri temizle
        title = re.sub(r'[^a-zA-Z\s]', '', title.lower())
        words = title.split()
        
        # Reddit-specific stop words
        reddit_stop_words = {
            'reddit', 'post', 'question', 'help', 'advice', 'opinion',
            'thoughts', 'discussion', 'update', 'meta', 'serious'
        }
        
        # Genel stop words ile birleştir
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should'
        } | reddit_stop_words
        
        # Filtrele
        keywords = [
            word for word in words 
            if len(word) > 2 and word not in stop_words
        ]
        
        return keywords[:3]  # İlk 3 kelime


class PinterestAnalyzer:
    """Pinterest analiz sınıfı"""
    
    def __init__(self):
        self.weight = settings.TREND_WEIGHTS["pinterest"]
    
    async def analyze_pinterest_trends(self) -> List[TrendItem]:
        """Pinterest trendlerini analiz et - AsyncFetcher ile"""
        trends = []
        
        logger.info("📌 Pinterest: Trend'ler analiz ediliyor...")
        
        # Pinterest kategorileri
        categories = [
            "home-decor", "diy-crafts", "fashion", "food", "travel",
            "wedding", "art", "design", "business", "quotes"
        ]
        
        # Pinterest URL'lerini hazırla
        urls = [f"https://www.pinterest.com/search/pins/?q={category}&rs=typed" for category in categories]
        
        # AsyncFetcher ile Pinterest sayfalarını çek
        fetcher = AsyncFetcher(
            timeout=30, 
            max_retries=2, 
            concurrency=3,  # Pinterest rate limiting için düşük
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        )
        
        try:
            results = await fetcher.fetch_all(urls)
            
            for i, (url, data, kind) in enumerate(results):
                if kind == "error":
                    logger.warning(f"⚠️ Pinterest {categories[i]} hatası: {data}")
                    continue
                
                if kind == "text":
                    try:
                        soup = BeautifulSoup(data, 'html.parser')
                        category = categories[i]
                        
                        # Pin başlıklarını bul
                        pin_titles = soup.find_all('div', {'data-test-id': 'pin-title'})
                        
                        for pin_title in pin_titles[:10]:
                            title_text = pin_title.get_text(strip=True)
                            if title_text:
                                keywords = self._extract_pinterest_keywords(title_text)
                                
                                for keyword in keywords:
                                    score = self.weight * (1 + len(keywords) * 0.1)
                                    
                                    trend = TrendItem(
                                        keyword=keyword,
                                        score=score,
                                        source="pinterest",
                                        category=category,
                                        related_terms=keywords,
                                        metadata={
                                            "title": title_text,
                                            "category": category
                                        }
                                    )
                                    trends.append(trend)
                    
                    except Exception as e:
                        logger.warning(f"⚠️ Pinterest {categories[i]} parse hatası: {e}")
                        continue
                
                # Rate limiting için kısa bekleme
                await asyncio.sleep(0.5)
        
        except Exception as e:
            logger.error(f"❌ Pinterest analizi genel hatası: {e}")
            return []
        
        logger.success(f"✅ Pinterest: {len(trends)} trend alındı")
        return trends
    
    def _extract_pinterest_keywords(self, title: str) -> List[str]:
        """Pinterest başlığından anahtar kelimeler çıkar"""
        # Hashtag'leri ve özel karakterleri temizle
        title = re.sub(r'#\w+', '', title)  # Hashtag'leri kaldır
        title = re.sub(r'[^a-zA-Z\s]', '', title.lower())
        words = title.split()
        
        # Pinterest-specific stop words
        pinterest_stop_words = {
            'pin', 'pinterest', 'board', 'idea', 'ideas', 'inspiration',
            'diy', 'tutorial', 'how', 'make', 'create', 'easy', 'simple'
        }
        
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were'
        } | pinterest_stop_words
        
        keywords = [
            word for word in words 
            if len(word) > 2 and word not in stop_words
        ]
        
        return keywords[:4]  # İlk 4 kelime


class WikipediaAnalyzer:
    """Wikipedia API'den trend analizi"""
    
    def __init__(self, weight: float = 0.7):
        self.weight = weight
    
    async def analyze_wikipedia_trends(self, topics: Optional[List[str]] = None) -> List[TrendItem]:
        """Wikipedia'dan popüler konuları analiz et"""
        if not topics:
            topics = [
                "artificial intelligence", "machine learning", "cryptocurrency", "blockchain",
                "digital marketing", "e-commerce", "remote work", "productivity",
                "social media", "content creation", "startup", "entrepreneurship",
                "sustainable technology", "health tech", "fintech", "edtech"
            ]
        
        trends = []
        
        # Wikipedia API URL'lerini hazırla
        base_url = "https://en.wikipedia.org/api/rest_v1/page/summary/"
        urls = [f"{base_url}{topic.replace(' ', '_')}" for topic in topics]
        
        # AsyncFetcher ile Wikipedia sayfalarını çek
        fetcher = AsyncFetcher(timeout=15, max_retries=2, concurrency=6)
        
        try:
            results = await fetcher.fetch_all(urls)
            
            for i, (url, data, kind) in enumerate(results):
                if kind == "error":
                    logger.warning(f"⚠️ Wikipedia {topics[i]} hatası: {data}")
                    continue
                
                if kind == "json" and isinstance(data, dict):
                    try:
                        title = data.get('title', topics[i])
                        extract = data.get('extract', '')
                        
                        if extract:
                            # Extract'tan anahtar kelimeler çıkar
                            keywords = self._extract_wikipedia_keywords(extract, title)
                            
                            # Wikipedia page views (simulated score)
                            page_score = len(extract) / 100  # Extract uzunluğu popülerlik göstergesi
                            
                            for keyword in keywords:
                                score = self.weight * (page_score + 1)
                                
                                trend = TrendItem(
                                    keyword=keyword,
                                    score=score,
                                    source="wikipedia",
                                    category=self._categorize_topic(topics[i]),
                                    related_terms=keywords,
                                    metadata={
                                        "title": title,
                                        "extract_length": len(extract),
                                        "topic": topics[i],
                                        "url": data.get('content_urls', {}).get('desktop', {}).get('page', '')
                                    }
                                )
                                trends.append(trend)
                    
                    except Exception as e:
                        logger.warning(f"⚠️ Wikipedia {topics[i]} parse hatası: {e}")
                        continue
        
        except Exception as e:
            logger.error(f"❌ Wikipedia analizi genel hatası: {e}")
            return []
        
        logger.success(f"✅ Wikipedia: {len(trends)} trend alındı")
        return trends
    
    def _extract_wikipedia_keywords(self, extract: str, title: str) -> List[str]:
        """Wikipedia extract'ından anahtar kelimeler çıkar"""
        # Title'ı da dahil et
        text = f"{title} {extract}".lower()
        
        # Özel karakterleri temizle
        text = re.sub(r'[^a-zA-Z\s]', '', text)
        words = text.split()
        
        # Stop words
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
            'of', 'with', 'by', 'is', 'are', 'was', 'were', 'been', 'have', 'has',
            'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should', 'may',
            'might', 'must', 'can', 'this', 'that', 'these', 'those', 'i', 'you',
            'he', 'she', 'it', 'we', 'they', 'me', 'him', 'her', 'us', 'them'
        }
        
        # Teknoloji ve iş terimleri öncelikli
        priority_terms = {
            'artificial', 'intelligence', 'machine', 'learning', 'digital', 'technology',
            'software', 'application', 'platform', 'system', 'data', 'analytics',
            'automation', 'innovation', 'solution', 'service', 'business', 'market',
            'industry', 'development', 'research', 'science', 'engineering'
        }
        
        keywords = []
        for word in words:
            if (len(word) > 3 and word not in stop_words and 
                (word in priority_terms or word.isalpha())):
                keywords.append(word)
        
        # Öncelikli terimleri başa al
        priority_keywords = [w for w in keywords if w in priority_terms]
        other_keywords = [w for w in keywords if w not in priority_terms]
        
        return (priority_keywords + other_keywords)[:6]  # İlk 6 kelime
    
    def _categorize_topic(self, topic: str) -> str:
        """Konuyu kategorize et"""
        topic_lower = topic.lower()
        
        if any(term in topic_lower for term in ['ai', 'artificial', 'machine', 'learning']):
            return 'Technology'
        elif any(term in topic_lower for term in ['crypto', 'blockchain', 'bitcoin']):
            return 'Finance'
        elif any(term in topic_lower for term in ['marketing', 'business', 'startup']):
            return 'Business'
        elif any(term in topic_lower for term in ['health', 'medical', 'fitness']):
            return 'Health'
        elif any(term in topic_lower for term in ['education', 'learning', 'course']):
            return 'Education'
        elif any(term in topic_lower for term in ['social', 'media', 'content']):
            return 'Social Media'
        else:
            return 'Technology'  # Varsayılan kategori


class TrendAnalyzer:
    """Ana trend analiz sınıfı"""
    
    def __init__(self):
        self.google_analyzer = GoogleTrendsAnalyzer()
        self.rss_analyzer = RSSNewsAnalyzer()
        self.reddit_analyzer = RedditAnalyzer()
        self.pinterest_analyzer = PinterestAnalyzer()
        self.wikipedia_analyzer = WikipediaAnalyzer()
    
    async def analyze_all_trends(self, 
                               custom_keywords: Optional[List[str]] = None) -> TrendAnalysisResult:
        """Tüm kaynaklardan otomatik trend analizi yap - Hiçbir parametre gerektirmez"""
        logger.info("🚀 Otomatik Trend Analizi: Tüm kaynaklar analiz ediliyor...")
        start_time = time.time()
        
        all_trends = []
        sources_used = []
        
        # Otomatik popüler anahtar kelimeler - Dijital ürünler için en trend kategoriler
        auto_keywords = [
            "artificial intelligence", "AI tools", "productivity apps", "digital marketing",
            "online courses", "e-learning", "remote work", "automation", "chatbot",
            "social media tools", "content creation", "video editing", "graphic design",
            "cryptocurrency", "blockchain", "NFT", "metaverse", "web3", "startup",
            "entrepreneurship", "passive income", "digital nomad", "freelancing",
            "personal branding", "influencer marketing", "email marketing", "SEO tools",
            "website builder", "mobile app", "SaaS", "subscription business",
            "mindfulness", "meditation app", "fitness tracker", "health tech",
            "sustainable living", "eco-friendly", "zero waste", "minimalism"
        ]
        
        # Custom keywords varsa onları da ekle
        if custom_keywords:
            auto_keywords.extend(custom_keywords)
        
        # Paralel analiz
        tasks = []
        
        # Google Trends - Güncel trendler
        tasks.append(self._safe_analyze("google_trending", self.google_analyzer.get_trending_searches))
        
        # Google Trends - Otomatik anahtar kelimeler
        tasks.append(self._safe_analyze("google_keywords", 
                                      lambda: self.google_analyzer.get_interest_over_time(auto_keywords)))
        
        # RSS/News
        tasks.append(self._safe_analyze("rss", self.rss_analyzer.analyze_rss_feeds))
        
        # Reddit
        tasks.append(self._safe_analyze("reddit", self.reddit_analyzer.analyze_reddit_trends))
        
        # Pinterest
        tasks.append(self._safe_analyze("pinterest", self.pinterest_analyzer.analyze_pinterest_trends))
        
        # Wikipedia
        tasks.append(self._safe_analyze("wikipedia", self.wikipedia_analyzer.analyze_wikipedia_trends))
        
        # Tüm analizleri çalıştır
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Sonuçları birleştir
        for source, trends in results:
            if isinstance(trends, list) and trends:
                all_trends.extend(trends)
                sources_used.append(source)
        
        # Trendleri skorla ve birleştir
        final_trends = self._merge_and_score_trends(all_trends)
        
        # En iyi 50 trendi seç
        top_trends = sorted(final_trends, key=lambda x: x.score, reverse=True)[:50]
        
        # Kategorileri analiz et
        categories = {}
        for trend in top_trends:
            categories[trend.category] = categories.get(trend.category, 0) + 1
        
        top_categories = sorted(categories.items(), key=lambda x: x[1], reverse=True)[:10]
        top_categories = [cat for cat, count in top_categories]
        
        # Otomatik kategori ve ürün tipi belirleme
        best_categories = self._determine_best_categories(top_trends)
        recommended_product_type = self._select_optimal_product_type(top_trends, best_categories)
        auto_prompts = self._generate_trend_based_prompts(top_trends, best_categories, recommended_product_type)
        
        # Özet oluştur (otomatik bilgilerle zenginleştirilmiş)
        analysis_time = time.time() - start_time
        summary = self._create_enhanced_analysis_summary(top_trends, analysis_time, best_categories, recommended_product_type)
        
        result = TrendAnalysisResult(
            trends=top_trends,
            analysis_time=datetime.now().isoformat(),
            sources_used=sources_used,
            total_keywords=len(all_trends),
            top_categories=top_categories,
            summary=summary,
            best_categories=best_categories,
            recommended_product_type=recommended_product_type,
            auto_generated_prompts=auto_prompts
        )
        
        # Sonuçları kaydet
        await self._save_results(result)
        
        logger.success(f"🏁 Trend Analizi tamamlandı: {len(top_trends)} trend, {analysis_time:.1f}s")
        return result
    
    async def _safe_analyze(self, source: str, analyzer_func) -> Tuple[str, List[TrendItem]]:
        """Güvenli analiz wrapper"""
        try:
            trends = await analyzer_func()
            logger.info(f"✅ {source}: {len(trends)} trend alındı")
            return source, trends
        except Exception as e:
            logger.error(f"❌ {source} analizi başarısız: {e}")
            return source, []
    
    def _determine_best_categories(self, trends: List[TrendItem]) -> List[str]:
        """Trend verilerine dayalı en iyi kategorileri belirle"""
        category_scores = {}
        
        for trend in trends:
            category = trend.category
            if category not in category_scores:
                category_scores[category] = 0
            category_scores[category] += trend.score
        
        # En yüksek skorlu kategorileri seç
        sorted_categories = sorted(category_scores.items(), key=lambda x: x[1], reverse=True)
        best_categories = [cat for cat, score in sorted_categories[:5]]  # Top 5 kategori
        
        logger.info(f"🎯 En iyi kategoriler belirlendi: {best_categories}")
        return best_categories
    
    def _select_optimal_product_type(self, trends: List[TrendItem], categories: List[str]) -> str:
        """Trend ve kategorilere dayalı optimal ürün tipi seç"""
        # Kategori bazlı ürün tipi eşleştirmesi
        category_product_mapping = {
            "Technology": "SaaS Uygulaması",
            "Business": "İş Araçları",
            "Education": "Online Kurs",
            "Health": "Sağlık Uygulaması",
            "Entertainment": "Dijital İçerik",
            "Design": "Tasarım Şablonları",
            "Marketing": "Pazarlama Araçları",
            "Finance": "Fintech Uygulaması",
            "Lifestyle": "Yaşam Tarzı Uygulaması",
            "Productivity": "Verimlilik Araçları"
        }
        
        # En yüksek skorlu kategoriye göre ürün tipi seç
        if categories:
            primary_category = categories[0]
            for cat_key, product_type in category_product_mapping.items():
                if cat_key.lower() in primary_category.lower():
                    logger.info(f"🎯 Önerilen ürün tipi: {product_type} (Kategori: {primary_category})")
                    return product_type
        
        # Varsayılan ürün tipi
        default_product = "Dijital Ürün"
        logger.info(f"🎯 Varsayılan ürün tipi seçildi: {default_product}")
        return default_product
    
    def _generate_trend_based_prompts(self, trends: List[TrendItem], categories: List[str], product_type: str) -> List[str]:
        """Trend verilerine dayalı otomatik prompt'lar oluştur"""
        prompts = []
        
        # En popüler trendlerden ilk 3'ünü al
        top_trends = trends[:3]
        
        for i, trend in enumerate(top_trends, 1):
            prompt = f"'{trend.keyword}' trendine dayalı {product_type.lower()} geliştir. "
            prompt += f"Hedef kategori: {trend.category}. "
            prompt += f"İlgili terimler: {', '.join(trend.related_terms[:3])}. "
            prompt += f"Modern, kullanıcı dostu ve trend odaklı bir çözüm sun."
            prompts.append(prompt)
        
        # Kategori bazlı genel prompt
        if categories:
            general_prompt = f"{categories[0]} kategorisinde {product_type.lower()} için "
            general_prompt += f"güncel trendleri ({', '.join([t.keyword for t in top_trends])}) "
            general_prompt += f"kullanan yenilikçi bir konsept geliştir."
            prompts.append(general_prompt)
        
        logger.info(f"✨ {len(prompts)} otomatik prompt oluşturuldu")
        return prompts
    
    def _create_enhanced_analysis_summary(self, trends: List[TrendItem], analysis_time: float, 
                                        categories: List[str], product_type: str) -> str:
        """Otomatik bilgilerle zenginleştirilmiş analiz özeti oluştur"""
        summary = f"🚀 OTOMATİK TREND ANALİZİ RAPORU\n"
        summary += f"{'='*50}\n\n"
        
        summary += f"📊 GENEL BİLGİLER:\n"
        summary += f"• Toplam Trend: {len(trends)}\n"
        summary += f"• Analiz Süresi: {analysis_time:.2f} saniye\n"
        summary += f"• Önerilen Ürün Tipi: {product_type}\n\n"
        
        summary += f"🎯 EN İYİ KATEGORİLER:\n"
        for i, category in enumerate(categories[:5], 1):
            summary += f"  {i}. {category}\n"
        summary += "\n"
        
        summary += f"🔥 TOP 10 TREND:\n"
        for i, trend in enumerate(trends[:10], 1):
            summary += f"  {i}. {trend.keyword} (Skor: {trend.score:.2f}, Kategori: {trend.category})\n"
        
        summary += f"\n✨ Bu analiz tamamen otomatik olarak gerçekleştirildi!\n"
        summary += f"Hiçbir manuel müdahale gerektirmeden en güncel trendler belirlendi."
        
        return summary
    
    def _merge_and_score_trends(self, trends: List[TrendItem]) -> List[TrendItem]:
        """Trendleri birleştir ve skorla"""
        keyword_trends = {}
        
        for trend in trends:
            keyword = trend.keyword.lower().strip()
            
            if keyword in keyword_trends:
                # Mevcut trend ile birleştir
                existing = keyword_trends[keyword]
                existing.score += trend.score
                existing.related_terms.extend(trend.related_terms)
                existing.related_terms = list(set(existing.related_terms))  # Duplicate'leri kaldır
                
                # Metadata'yı birleştir
                if 'sources' not in existing.metadata:
                    existing.metadata['sources'] = [existing.source]
                existing.metadata['sources'].append(trend.source)
                existing.metadata['sources'] = list(set(existing.metadata['sources']))
                
            else:
                # Yeni trend ekle
                trend.keyword = keyword
                trend.related_terms = list(set(trend.related_terms))
                keyword_trends[keyword] = trend
        
        return list(keyword_trends.values())
    
    def _generate_summary(self, trends: List[TrendItem], sources: List[str], analysis_time: float) -> str:
        """Analiz özeti oluştur"""
        top_keywords = [trend.keyword for trend in trends[:10]]
        
        summary = f"""
🔍 TREND ANALİZİ ÖZETİ

⏱️ Analiz Süresi: {analysis_time:.1f} saniye
📊 Kaynak Sayısı: {len(sources)}
🔥 Toplam Trend: {len(trends)}

🏆 EN POPÜLER TRENDLER:
{chr(10).join(f"{i+1}. {keyword}" for i, keyword in enumerate(top_keywords))}

📈 KULLANILAN KAYNAKLAR:
{chr(10).join(f"• {source.replace('_', ' ').title()}" for source in sources)}

💡 Bu trendler dijital ürün fikirleri için kullanılabilir.
        """.strip()
        
        return summary
    
    async def _save_results(self, result: TrendAnalysisResult):
        """Sonuçları kaydet"""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"trends_{timestamp}.json"
            filepath = settings.OUTPUTS_DIR / "trends" / filename
            
            # Dizini oluştur
            filepath.parent.mkdir(parents=True, exist_ok=True)
            
            # JSON formatında kaydet
            data = {
                "analysis_time": result.analysis_time,
                "sources_used": result.sources_used,
                "total_keywords": result.total_keywords,
                "top_categories": result.top_categories,
                "summary": result.summary,
                "trends": [asdict(trend) for trend in result.trends]
            }
            
            file_manager.atomic_write_json(filepath, data)
            
            # CSV formatında da kaydet
            csv_filepath = filepath.with_suffix('.csv')
            df = pd.DataFrame([asdict(trend) for trend in result.trends])
            df.to_csv(csv_filepath, index=False, encoding='utf-8')
            
            logger.info(f"💾 Trend sonuçları kaydedildi: {filename}")
            
        except Exception as e:
            logger.error(f"❌ Trend sonuçları kaydetme hatası: {e}")


# Convenience functions
async def analyze_trends(custom_keywords: Optional[List[str]] = None) -> TrendAnalysisResult:
    """Basit trend analizi"""
    analyzer = TrendAnalyzer()
    return await analyzer.analyze_all_trends(custom_keywords)


async def get_trending_keywords(limit: int = 20) -> List[str]:
    """Sadece trend anahtar kelimeleri getir"""
    result = await analyze_trends()
    return [trend.keyword for trend in result.trends[:limit]]


if __name__ == "__main__":
    # Test kodu
    async def test_trends():
        logger.info("🧪 Trend analizi test ediliyor...")
        
        # Test analizi
        result = await analyze_trends(["artificial intelligence", "digital art", "productivity"])
        
        print(f"\n{result.summary}")
        print(f"\nİlk 10 Trend:")
        for i, trend in enumerate(result.trends[:10], 1):
            print(f"{i}. {trend.keyword} (Skor: {trend.score:.2f}, Kaynak: {trend.source})")
    
    asyncio.run(test_trends())