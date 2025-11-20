#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Dijital Ürün Fabrikası v2.0 - Meta Üretim Modülü
Etsy, KDP, Gumroad, Shopify meta verileri, JSON/CSV çıktı
"""

import json
import csv
import re
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict, field
from pathlib import Path
from enum import Enum
from urllib.parse import quote
from loguru import logger

import settings
from storage import file_manager
from ollama_client import OllamaClient


class Platform(Enum):
    """Desteklenen platformlar"""
    ETSY = "etsy"
    KDP = "kdp"
    GUMROAD = "gumroad"
    SHOPIFY = "shopify"


class ProductType(Enum):
    """Ürün tipleri"""
    # Mevcut tipler
    COLORING_BOOK = "coloring_book"
    WALL_ART = "wall_art"
    MINIMALIST_MAP = "minimalist_map"
    WORKSHEET = "worksheet"
    DIGITAL_PLANNER = "digital_planner"
    PRINTABLE = "printable"
    
    # Yeni ürün tipleri
    STICKERS = "stickers"
    T_SHIRT_DESIGN = "t_shirt_design"
    PUZZLE_BOOKS = "puzzle_books"
    PUZZLE_SUBSCRIPTION = "puzzle_subscription"
    AI_INFLUENCER = "ai_influencer"
    MOCKUPS = "mockups"
    INVITATIONS = "invitations"
    BUSINESS_CARDS = "business_cards"
    TEMPLATES = "templates"
    PERSONALIZED_SONG_SHEETS = "personalized_song_sheets"
    EARRING_CARDS = "earring_cards"
    PRINTABLE_STREET_SIGNS = "printable_street_signs"
    SILHOUETTE_PORTRAITS = "silhouette_portraits"
    TYPOGRAPHY_POSTERS = "typography_posters"
    CANVA_BOX_TEMPLATES = "canva_box_templates"
    EMBROIDERY_DIGITIZING = "embroidery_digitizing"
    SPIRAL_TEXT_ART = "spiral_text_art"
    SPIRAL_HUMAN_PHOTOS = "spiral_human_photos"
    NOTION_TEMPLATES = "notion_templates"
    GOOGLE_SHEETS_TEMPLATES = "google_sheets_templates"
    FRAME_PHOTOS = "frame_photos"
    PROMPT_PACKS = "prompt_packs"
    DIGITAL_PRODUCT_BUNDLES = "digital_product_bundles"
    BIRTHDAY_POSTERS = "birthday_posters"
    CUSTOM_SVG = "custom_svg"
    CUSTOM_POSTERS = "custom_posters"
    CAKE_CUPCAKE_TOPPERS = "cake_cupcake_toppers"
    PERSONALIZED_NAME_PRINTS = "personalized_name_prints"
    WEDDING_INVITATIONS = "wedding_invitations"
    WORDPRESS_THEMES = "wordpress_themes"
    SHOPIFY_THEMES = "shopify_themes"
    CMS_THEMES = "cms_themes"
    HTML_TEMPLATES = "html_templates"
    PSD_TEMPLATES = "psd_templates"
    VECTOR_CLIP_ART = "vector_clip_art"
    DXF_CAD_PLANS = "dxf_cad_plans"
    TINY_HOUSE_PLANS = "tiny_house_plans"
    RESUMES = "resumes"
    TUMBLER_WRAPS = "tumbler_wraps"
    POWERPOINT_TEMPLATES = "powerpoint_templates"
    ONLINE_COURSE_OUTLINES = "online_course_outlines"
    AI_COMIC_FACTORY = "ai_comic_factory"
    SEWING_PATTERNS = "sewing_patterns"
    KNITTING_PATTERNS = "knitting_patterns"
    CROCHET_PATTERNS = "crochet_patterns"
    EMBROIDERY_PATTERNS = "embroidery_patterns"
    PRINTABLE_CARDS = "printable_cards"
    LABELS_GIFT_TAGS = "labels_gift_tags"
    LIGHTROOM_PRESETS = "lightroom_presets"
    PROCREATE_BRUSHES = "procreate_brushes"
    WALLPAPERS = "wallpapers"
    ZOOM_BACKGROUNDS = "zoom_backgrounds"
    WRAPPING_PAPER_PATTERNS = "wrapping_paper_patterns"
    TODO_LISTS = "todo_lists"
    BUDGET_TRACKERS = "budget_trackers"
    MEAL_PLANNERS = "meal_planners"
    CALENDARS = "calendars"
    RECIPE_CARDS = "recipe_cards"
    WORKBOOKS = "workbooks"
    KIDS_LEARNING_MATERIALS = "kids_learning_materials"
    CAFE_RESTAURANT_PRINTABLES = "cafe_restaurant_printables"
    GAME_RPG_ASSETS = "game_rpg_assets"
    THREE_D_PRINT_FILES = "3d_print_files"
    DIGITAL_BOOKMARKS = "digital_bookmarks"


@dataclass
class EtsyMetadata:
    """Etsy meta verileri"""
    title: str = ""  # Max 140 karakter
    tags: List[str] = field(default_factory=list)  # 13-20 tag
    description: str = ""  # Max 13,000 karakter
    materials: List[str] = field(default_factory=list)
    colors: List[str] = field(default_factory=list)
    dimensions: str = ""
    price: float = 0.0
    category_id: int = 0
    subcategory_id: int = 0
    style: List[str] = field(default_factory=list)
    occasion: List[str] = field(default_factory=list)
    recipient: List[str] = field(default_factory=list)
    
    def validate(self) -> List[str]:
        """Validasyon hataları"""
        errors = []
        
        if len(self.title) > 140:
            errors.append(f"Başlık çok uzun: {len(self.title)}/140")
        
        if len(self.tags) < 13:
            errors.append(f"Yetersiz tag: {len(self.tags)}/13 minimum")
        elif len(self.tags) > 20:
            errors.append(f"Çok fazla tag: {len(self.tags)}/20 maksimum")
        
        if len(self.description) > 13000:
            errors.append(f"Açıklama çok uzun: {len(self.description)}/13000")
        
        return errors


@dataclass
class KDPMetadata:
    """KDP meta verileri"""
    title: str = ""
    subtitle: str = ""
    description: str = ""
    keywords: List[str] = field(default_factory=list)  # Max 7
    categories: List[str] = field(default_factory=list)  # Max 2
    language: str = "English"
    trim_size: str = "8.5 x 11 inches"
    bleed: bool = True
    page_count: int = 0
    interior_type: str = "Black & White"
    paper_type: str = "White"
    cover_finish: str = "Matte"
    price: float = 0.0
    royalty_rate: float = 0.35
    
    def validate(self) -> List[str]:
        """Validasyon hataları"""
        errors = []
        
        if len(self.keywords) > 7:
            errors.append(f"Çok fazla anahtar kelime: {len(self.keywords)}/7")
        
        if len(self.categories) > 2:
            errors.append(f"Çok fazla kategori: {len(self.categories)}/2")
        
        if self.page_count < 24:
            errors.append(f"Yetersiz sayfa sayısı: {self.page_count}/24 minimum")
        
        return errors


@dataclass
class GumroadMetadata:
    """Gumroad meta verileri"""
    name: str = ""  # Kısa başlık
    description: str = ""  # Uzun açıklama
    price: float = 0.0
    tags: List[str] = field(default_factory=list)
    category: str = ""
    content_type: str = "digital"
    file_info: Dict[str, Any] = field(default_factory=dict)
    preview_images: List[str] = field(default_factory=list)
    
    def validate(self) -> List[str]:
        """Validasyon hataları"""
        errors = []
        
        if not self.name:
            errors.append("Ürün adı gerekli")
        
        if not self.description:
            errors.append("Açıklama gerekli")
        
        if self.price <= 0:
            errors.append("Geçerli fiyat gerekli")
        
        return errors


@dataclass
class ShopifyMetadata:
    """Shopify meta verileri"""
    title: str = ""
    handle: str = ""  # URL slug
    description: str = ""
    vendor: str = ""
    product_type: str = ""
    tags: List[str] = field(default_factory=list)
    price: float = 0.0
    compare_at_price: float = 0.0
    sku: str = ""
    barcode: str = ""
    inventory_quantity: int = 999
    weight: float = 0.0
    requires_shipping: bool = False
    taxable: bool = True
    seo_title: str = ""
    seo_description: str = ""
    collections: List[str] = field(default_factory=list)
    images: List[str] = field(default_factory=list)
    
    def validate(self) -> List[str]:
        """Validasyon hataları"""
        errors = []
        
        if not self.title:
            errors.append("Başlık gerekli")
        
        if not self.handle:
            errors.append("Handle gerekli")
        
        if self.price <= 0:
            errors.append("Geçerli fiyat gerekli")
        
        return errors


@dataclass
class MetaGenerationRequest:
    """Meta üretim isteği"""
    product_title: str
    product_type: ProductType
    platforms: List[Platform]
    description: str = ""
    keywords: List[str] = field(default_factory=list)
    target_audience: str = ""
    price_range: Tuple[float, float] = (5.0, 25.0)
    images: List[str] = field(default_factory=list)
    additional_info: Dict[str, Any] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class MetaGenerationResult:
    """Meta üretim sonucu"""
    success: bool
    etsy_metadata: Optional[EtsyMetadata] = None
    kdp_metadata: Optional[KDPMetadata] = None
    gumroad_metadata: Optional[GumroadMetadata] = None
    shopify_metadata: Optional[ShopifyMetadata] = None
    output_files: List[Path] = field(default_factory=list)
    generation_time: float = 0.0
    error_message: Optional[str] = None
    validation_errors: Dict[str, List[str]] = field(default_factory=dict)


class TagGenerator:
    """Tag üretici"""
    
    def __init__(self):
        """Tag üretici başlat"""
        self.type_keywords = {
            ProductType.COLORING_BOOK: [
                "coloring book", "adult coloring", "stress relief", "mindfulness",
                "relaxation", "art therapy", "creative", "printable", "digital download"
            ],
            ProductType.WALL_ART: [
                "wall art", "printable art", "home decor", "instant download",
                "digital print", "poster", "artwork", "decoration", "modern art"
            ],
            ProductType.MINIMALIST_MAP: [
                "minimalist map", "custom map", "personalized map", "city map",
                "travel art", "location print", "coordinates", "map art", "geography"
            ],
            ProductType.WORKSHEET: [
                "worksheet", "educational", "learning", "printable", "activity",
                "homework", "practice", "exercise", "study guide"
            ],
            ProductType.DIGITAL_PLANNER: [
                "digital planner", "planner", "organizer", "productivity", "planning",
                "schedule", "journal", "notebook", "hyperlinked", "goodnotes"
            ],
            ProductType.PRINTABLE: [
                "printable", "instant download", "digital", "pdf", "print at home",
                "diy", "craft", "party", "decoration", "template"
            ],
            ProductType.STICKERS: [
                "stickers", "digital stickers", "planner stickers", "decorative stickers",
                "printable stickers", "cute stickers", "journal stickers", "scrapbook", "craft supplies"
            ],
            ProductType.T_SHIRT_DESIGN: [
                "t-shirt design", "shirt design", "apparel design", "clothing design",
                "graphic tee", "print on demand", "fashion design", "trendy design", "custom shirt"
            ],
            ProductType.PUZZLE_BOOKS: [
                "puzzle book", "sudoku", "crossword", "word search", "brain games",
                "logic puzzles", "mental exercise", "puzzle collection", "mind games"
            ],
            ProductType.AI_INFLUENCER: [
                "ai influencer", "digital avatar", "virtual influencer", "ai character",
                "digital persona", "social media avatar", "ai model", "virtual personality", "digital marketing"
            ],
            ProductType.MOCKUPS: [
                "mockup", "product mockup", "design mockup", "presentation template",
                "branding mockup", "showcase template", "display mockup", "marketing material", "professional mockup"
            ],
            ProductType.INVITATIONS: [
                "invitation", "party invitation", "event invitation", "wedding invitation",
                "birthday invitation", "printable invitation", "custom invitation", "celebration", "party supplies"
            ],
            ProductType.BUSINESS_CARDS: [
                "business card", "professional card", "contact card", "networking card",
                "corporate design", "business identity", "professional branding", "card template", "business stationery"
            ],
            ProductType.TEMPLATES: [
                "template", "design template", "layout template", "professional template",
                "business template", "creative template", "customizable template", "editable template", "design resource"
            ],
            ProductType.PERSONALIZED_SONG_SHEETS: [
                "song sheet", "music sheet", "personalized music", "custom song",
                "musical gift", "sheet music", "song lyrics", "music art", "personalized gift"
            ],
            ProductType.EARRING_CARDS: [
                "earring card", "jewelry card", "earring display", "jewelry packaging",
                "product card", "jewelry branding", "earring holder", "jewelry display card", "packaging design"
            ],
            ProductType.PRINTABLE_STREET_SIGNS: [
                "street sign", "road sign", "custom sign", "personalized sign",
                "printable sign", "home decor sign", "wall sign", "decorative sign", "custom street sign"
            ],
            ProductType.SILHOUETTE_PORTRAITS: [
                "silhouette portrait", "custom silhouette", "profile portrait", "shadow art",
                "personalized portrait", "family silhouette", "portrait art", "custom artwork", "minimalist portrait"
            ],
            ProductType.TYPOGRAPHY_POSTERS: [
                "typography poster", "text art", "quote poster", "motivational poster",
                "inspirational art", "word art", "typography design", "text design", "quote art"
            ],
            ProductType.CANVA_BOX_TEMPLATES: [
                "canva template", "box template", "packaging template", "product box",
                "canva design", "template bundle", "design template", "branding template", "marketing template"
            ],
            ProductType.EMBROIDERY_DIGITIZING: [
                "embroidery design", "digitized embroidery", "machine embroidery", "embroidery pattern",
                "stitching design", "embroidery file", "needlework", "textile design", "craft pattern"
            ],
            ProductType.SPIRAL_TEXT_ART: [
                "spiral text", "text art", "spiral design", "creative typography",
                "artistic text", "spiral art", "decorative text", "unique design", "modern art"
            ],
            ProductType.SPIRAL_HUMAN_PHOTOS: [
                "spiral photo", "artistic photo", "creative photography", "photo art",
                "spiral effect", "photo manipulation", "artistic portrait", "creative design", "photo editing"
            ],
            ProductType.NOTION_TEMPLATES: [
                "notion template", "productivity template", "notion dashboard", "organization template",
                "digital planner", "notion workspace", "planning template", "productivity tool", "notion system"
            ],
            ProductType.GOOGLE_SHEETS_TEMPLATES: [
                "google sheets", "spreadsheet template", "excel template", "data template",
                "business template", "tracking template", "calculator template", "productivity sheet", "organization tool"
            ],
            ProductType.FRAME_PHOTOS: [
                "frame photo", "photo frame", "picture frame", "photo display",
                "framed art", "photo mockup", "frame mockup", "photo presentation", "wall art frame"
            ],
            ProductType.PROMPT_PACKS: [
                "prompt pack", "ai prompts", "creative prompts", "writing prompts",
                "art prompts", "design prompts", "inspiration pack", "creative bundle", "prompt collection"
            ],
            ProductType.DIGITAL_PRODUCT_BUNDLES: [
                "digital bundle", "product bundle", "design bundle", "template bundle",
                "creative bundle", "resource pack", "digital collection", "value pack", "mega bundle"
            ],
            ProductType.BIRTHDAY_POSTERS: [
                "birthday poster", "birthday sign", "party poster", "birthday decoration",
                "celebration poster", "birthday art", "party decor", "birthday banner", "custom birthday"
            ],
            ProductType.CUSTOM_SVG: [
                "custom svg", "svg file", "vector graphic", "scalable vector",
                "svg design", "cut file", "cricut file", "silhouette file", "vector art"
            ],
            ProductType.CUSTOM_POSTERS: [
                "custom poster", "personalized poster", "custom art", "poster design",
                "wall poster", "art print", "custom print", "personalized art", "poster art"
            ],
            ProductType.CAKE_CUPCAKE_TOPPERS: [
                "cake topper", "cupcake topper", "party topper", "birthday topper",
                "celebration topper", "dessert decoration", "cake decoration", "party supplies", "edible topper"
            ],
            ProductType.PERSONALIZED_NAME_PRINTS: [
                "name print", "personalized name", "custom name art", "name poster",
                "baby name art", "nursery name", "name design", "personalized gift", "custom typography"
            ],
            ProductType.WEDDING_INVITATIONS: [
                "wedding invitation", "wedding stationery", "bridal invitation", "wedding card",
                "save the date", "wedding suite", "invitation suite", "wedding design", "bridal stationery"
            ],
            ProductType.WORDPRESS_THEMES: [
                "wordpress theme", "website theme", "blog theme", "wp theme",
                "website template", "responsive theme", "professional theme", "business theme", "custom theme"
            ],
            ProductType.SHOPIFY_THEMES: [
                "shopify theme", "ecommerce theme", "store theme", "online shop theme",
                "retail theme", "business theme", "responsive theme", "mobile theme", "professional theme"
            ],
            ProductType.CMS_THEMES: [
                "cms theme", "content management", "website theme", "web template",
                "responsive theme", "professional theme", "business theme", "modern theme", "custom theme"
            ],
            ProductType.HTML_TEMPLATES: [
                "html template", "web template", "website template", "responsive template",
                "bootstrap template", "landing page", "business template", "modern template", "professional template"
            ],
            ProductType.PSD_TEMPLATES: [
                "psd template", "photoshop template", "design template", "layered psd",
                "editable template", "graphic template", "web template", "print template", "design resource"
            ],
            ProductType.VECTOR_CLIP_ART: [
                "vector clipart", "clip art", "vector graphics", "scalable graphics",
                "svg clipart", "illustration", "vector art", "graphic elements", "design elements"
            ],
            ProductType.DXF_CAD_PLANS: [
                "dxf file", "cad plans", "technical drawing", "engineering drawing",
                "autocad file", "blueprint", "construction plans", "architectural plans", "design plans"
            ],
            ProductType.TINY_HOUSE_PLANS: [
                "tiny house plans", "small house plans", "house blueprints", "architectural plans",
                "building plans", "home design", "construction plans", "floor plans", "house design"
            ],
            ProductType.RESUMES: [
                "resume template", "cv template", "professional resume", "job application",
                "career template", "resume design", "modern resume", "creative resume", "professional cv"
            ],
            ProductType.TUMBLER_WRAPS: [
                "tumbler wrap", "cup wrap", "tumbler design", "drinkware design",
                "sublimation design", "tumbler template", "custom tumbler", "personalized tumbler", "drink wrap"
            ],
            ProductType.POWERPOINT_TEMPLATES: [
                "powerpoint template", "presentation template", "slide template", "ppt template",
                "business presentation", "professional slides", "pitch deck", "presentation design", "slide design"
            ],
            ProductType.ONLINE_COURSE_OUTLINES: [
                "course outline", "curriculum template", "lesson plan", "educational template",
                "training outline", "course structure", "learning template", "educational resource", "teaching template"
            ],
            ProductType.AI_COMIC_FACTORY: [
                "ai comic", "comic template", "comic book", "graphic novel",
                "comic strip", "illustration", "comic art", "storytelling", "visual narrative"
            ],
            ProductType.SEWING_PATTERNS: [
                "sewing pattern", "clothing pattern", "dressmaking pattern", "fashion pattern",
                "craft pattern", "diy sewing", "handmade pattern", "tailoring pattern", "garment pattern"
            ],
            ProductType.KNITTING_PATTERNS: [
                "knitting pattern", "knit pattern", "yarn craft", "knitting project",
                "handknit pattern", "knitting design", "fiber craft", "knitting template", "wool craft"
            ],
            ProductType.CROCHET_PATTERNS: [
                "crochet pattern", "crochet design", "yarn pattern", "crochet project",
                "handmade crochet", "fiber craft", "crochet template", "hook craft", "crochet guide"
            ],
            ProductType.EMBROIDERY_PATTERNS: [
                "embroidery pattern", "needlework pattern", "stitching pattern", "hand embroidery",
                "embroidery design", "needlecraft", "textile art", "thread art", "decorative stitching"
            ],
            ProductType.PRINTABLE_CARDS: [
                "printable cards", "greeting cards", "note cards", "thank you cards",
                "holiday cards", "birthday cards", "occasion cards", "stationery", "card template"
            ],
            ProductType.LABELS_GIFT_TAGS: [
                "labels", "gift tags", "printable labels", "custom labels",
                "product labels", "shipping labels", "name tags", "stickers", "tag template"
            ],
            ProductType.LIGHTROOM_PRESETS: [
                "lightroom presets", "photo presets", "photography presets", "photo filters",
                "editing presets", "photo editing", "instagram presets", "portrait presets", "landscape presets"
            ],
            ProductType.PROCREATE_BRUSHES: [
                "procreate brushes", "digital brushes", "ipad brushes", "art brushes",
                "painting brushes", "drawing brushes", "texture brushes", "creative brushes", "digital art tools"
            ],
            ProductType.WALLPAPERS: [
                "wallpaper", "desktop wallpaper", "phone wallpaper", "background",
                "digital wallpaper", "screen background", "aesthetic wallpaper", "mobile wallpaper", "computer background"
            ],
            ProductType.ZOOM_BACKGROUNDS: [
                "zoom background", "virtual background", "video background", "meeting background",
                "professional background", "office background", "conference background", "video call background", "remote work"
            ],
            ProductType.WRAPPING_PAPER_PATTERNS: [
                "wrapping paper", "gift wrap", "wrapping pattern", "holiday wrap",
                "gift paper", "present wrap", "decorative paper", "party wrap", "seasonal wrap"
            ],
            ProductType.TODO_LISTS: [
                "todo list", "task list", "checklist", "productivity list",
                "planning list", "organization tool", "daily planner", "task tracker", "goal tracker"
            ],
            ProductType.BUDGET_TRACKERS: [
                "budget tracker", "expense tracker", "financial planner", "money tracker",
                "budget planner", "spending tracker", "financial template", "budget worksheet", "finance organizer"
            ],
            ProductType.MEAL_PLANNERS: [
                "meal planner", "menu planner", "food planner", "weekly meal plan",
                "meal prep", "diet planner", "nutrition planner", "cooking planner", "meal organizer"
            ],
            ProductType.CALENDARS: [
                "calendar", "printable calendar", "monthly calendar", "yearly calendar",
                "desk calendar", "wall calendar", "planner calendar", "custom calendar", "date planner"
            ],
            ProductType.RECIPE_CARDS: [
                "recipe cards", "recipe template", "cooking cards", "kitchen cards",
                "recipe organizer", "meal cards", "food cards", "cooking template", "recipe collection"
            ],
            ProductType.WORKBOOKS: [
                "workbook", "educational workbook", "learning workbook", "practice workbook",
                "study guide", "exercise book", "activity book", "training workbook", "skill workbook"
            ],
            ProductType.KIDS_LEARNING_MATERIALS: [
                "kids learning", "educational materials", "children activities", "learning activities",
                "educational games", "kids worksheets", "preschool activities", "kindergarten materials", "child education"
            ],
            ProductType.CAFE_RESTAURANT_PRINTABLES: [
                "restaurant menu", "cafe menu", "food menu", "restaurant printables",
                "menu template", "cafe decor", "restaurant decor", "food service", "hospitality printables"
            ],
            ProductType.GAME_RPG_ASSETS: [
                "game assets", "rpg assets", "gaming graphics", "game design",
                "character assets", "game art", "rpg graphics", "game elements", "digital game assets"
            ],
            ProductType.THREE_D_PRINT_FILES: [
                "3d print file", "3d model", "stl file", "3d printing",
                "printable model", "3d design", "digital model", "3d object", "additive manufacturing"
            ],
            ProductType.DIGITAL_BOOKMARKS: [
                "digital bookmark", "printable bookmark", "book marker", "reading bookmark",
                "custom bookmark", "literary bookmark", "book lover gift", "reading accessory", "book club gift"
            ]
        }
    
    # Platform bazlı popüler taglar
    ETSY_POPULAR_TAGS = {
        ProductType.COLORING_BOOK: [
            "coloring book", "adult coloring", "printable", "digital download",
            "relaxation", "mindfulness", "stress relief", "art therapy",
            "instant download", "PDF", "coloring pages", "meditation"
        ],
        ProductType.WALL_ART: [
            "wall art", "printable art", "digital print", "home decor",
            "instant download", "minimalist", "modern art", "gallery wall",
            "bedroom decor", "living room", "office decor", "PDF"
        ],
        ProductType.MINIMALIST_MAP: [
            "map print", "city map", "minimalist map", "custom map",
            "travel art", "location print", "coordinates", "personalized",
            "housewarming gift", "wall decor", "digital download"
        ],
        ProductType.WORKSHEET: [
            "worksheet", "printable", "educational", "learning", "activity",
            "kids worksheet", "homeschool", "teaching resource", "PDF",
            "instant download", "classroom", "study guide"
        ]
    }
    
    @classmethod
    def generate_etsy_tags(cls, product_type: ProductType, 
                          title: str, keywords: List[str]) -> List[str]:
        """Etsy tagları üret"""
        tags = set()
        
        # Ürün tipine göre popüler taglar
        if product_type in cls.ETSY_POPULAR_TAGS:
            tags.update(cls.ETSY_POPULAR_TAGS[product_type][:8])
        
        # Başlıktan taglar çıkar
        title_words = re.findall(r'\b\w+\b', title.lower())
        for word in title_words:
            if len(word) > 3 and word not in ['the', 'and', 'for', 'with']:
                tags.add(word)
        
        # Anahtar kelimelerden taglar
        for keyword in keywords:
            if len(keyword) <= 20:  # Etsy tag limit
                tags.add(keyword.lower())
        
        # Genel taglar
        general_tags = [
            "digital", "printable", "instant", "download", "PDF",
            "home", "decor", "gift", "art", "design"
        ]
        
        for tag in general_tags:
            if len(tags) < 20:
                tags.add(tag)
        
        # 13-20 tag arasında sınırla
        tag_list = list(tags)[:20]
        if len(tag_list) < 13:
            # Eksik tagları doldur
            filler_tags = ["creative", "unique", "modern", "stylish", "quality"]
            for filler in filler_tags:
                if len(tag_list) < 13:
                    tag_list.append(filler)
        
        return tag_list[:20]
    
    @classmethod
    def generate_kdp_keywords(cls, product_type: ProductType, 
                             title: str, description: str) -> List[str]:
        """KDP anahtar kelimeleri üret"""
        keywords = set()
        
        # Ürün tipine göre anahtar kelimeler
        type_keywords = {
            ProductType.COLORING_BOOK: [
                "adult coloring book", "stress relief", "mindfulness coloring",
                "relaxation book", "art therapy", "meditation coloring"
            ],
            ProductType.WALL_ART: [
                "wall art prints", "home decor", "minimalist art",
                "modern prints", "gallery wall", "bedroom decor"
            ],
            ProductType.WORKSHEET: [
                "educational worksheets", "learning activities", "study guide",
                "practice worksheets", "skill building", "homework help"
            ]
        }
        
        if product_type in type_keywords:
            keywords.update(type_keywords[product_type][:4])
        
        # Başlık ve açıklamadan anahtar kelimeler
        text = f"{title} {description}".lower()
        words = re.findall(r'\b\w+\b', text)
        
        # 2-3 kelimelik kombinasyonlar
        for i in range(len(words) - 1):
            phrase = f"{words[i]} {words[i+1]}"
            if len(phrase) <= 50 and len(keywords) < 7:
                keywords.add(phrase)
        
        return list(keywords)[:7]


class PriceCalculator:
    """Fiyat hesaplayıcı"""
    
    # Platform bazlı fiyat çarpanları
    PLATFORM_MULTIPLIERS = {
        Platform.ETSY: 1.0,
        Platform.KDP: 0.8,  # Daha düşük fiyat
        Platform.GUMROAD: 1.2,  # Biraz daha yüksek
        Platform.SHOPIFY: 1.1
    }
    
    # Ürün tipi bazlı temel fiyatlar
    BASE_PRICES = {
        ProductType.COLORING_BOOK: 8.99,
        ProductType.WALL_ART: 4.99,
        ProductType.MINIMALIST_MAP: 6.99,
        ProductType.WORKSHEET: 3.99,
        ProductType.DIGITAL_PLANNER: 12.99,
        ProductType.PRINTABLE: 2.99,
        ProductType.STICKERS: 3.99,
        ProductType.T_SHIRT_DESIGN: 7.99,
        ProductType.PUZZLE_BOOKS: 9.99,
        ProductType.AI_INFLUENCER: 24.99,
        ProductType.MOCKUPS: 14.99,
        ProductType.INVITATIONS: 5.99,
        ProductType.BUSINESS_CARDS: 4.99,
        ProductType.TEMPLATES: 8.99,
        ProductType.PERSONALIZED_SONG_SHEETS: 19.99,
        ProductType.EARRING_CARDS: 3.99,
        ProductType.PRINTABLE_STREET_SIGNS: 5.99,
        ProductType.SILHOUETTE_PORTRAITS: 15.99,
        ProductType.TYPOGRAPHY_POSTERS: 5.99,
        ProductType.CANVA_BOX_TEMPLATES: 12.99,
        ProductType.EMBROIDERY_DIGITIZING: 14.99,
        ProductType.SPIRAL_TEXT_ART: 7.99,
        ProductType.SPIRAL_HUMAN_PHOTOS: 12.99,
        ProductType.NOTION_TEMPLATES: 16.99,
        ProductType.GOOGLE_SHEETS_TEMPLATES: 11.99,
        ProductType.FRAME_PHOTOS: 6.99,
        ProductType.PROMPT_PACKS: 17.99,
        ProductType.DIGITAL_PRODUCT_BUNDLES: 29.99,
        ProductType.BIRTHDAY_POSTERS: 5.99,
        ProductType.CUSTOM_SVG: 8.99,
        ProductType.CUSTOM_POSTERS: 7.99,
        ProductType.CAKE_CUPCAKE_TOPPERS: 4.99,
        ProductType.PERSONALIZED_NAME_PRINTS: 9.99,
        ProductType.WEDDING_INVITATIONS: 12.99,
        ProductType.WORDPRESS_THEMES: 39.99,
        ProductType.SHOPIFY_THEMES: 49.99,
        ProductType.CMS_THEMES: 34.99,
        ProductType.HTML_TEMPLATES: 24.99,
        ProductType.PSD_TEMPLATES: 19.99,
        ProductType.VECTOR_CLIP_ART: 7.99,
        ProductType.DXF_CAD_PLANS: 29.99,
        ProductType.TINY_HOUSE_PLANS: 59.99,
        ProductType.RESUMES: 6.99,
        ProductType.TUMBLER_WRAPS: 8.99,
        ProductType.POWERPOINT_TEMPLATES: 16.99,
        ProductType.ONLINE_COURSE_OUTLINES: 24.99,
        ProductType.AI_COMIC_FACTORY: 34.99,
        ProductType.SEWING_PATTERNS: 14.99,
        ProductType.KNITTING_PATTERNS: 11.99,
        ProductType.CROCHET_PATTERNS: 11.99,
        ProductType.EMBROIDERY_PATTERNS: 9.99,
        ProductType.PRINTABLE_CARDS: 4.99,
        ProductType.LABELS_GIFT_TAGS: 3.99,
        ProductType.LIGHTROOM_PRESETS: 19.99,
        ProductType.PROCREATE_BRUSHES: 16.99,
        ProductType.WALLPAPERS: 5.99,
        ProductType.ZOOM_BACKGROUNDS: 6.99,
        ProductType.WRAPPING_PAPER_PATTERNS: 4.99,
        ProductType.TODO_LISTS: 2.99,
        ProductType.BUDGET_TRACKERS: 7.99,
        ProductType.MEAL_PLANNERS: 6.99,
        ProductType.CALENDARS: 5.99,
        ProductType.RECIPE_CARDS: 4.99,
        ProductType.WORKBOOKS: 11.99,
        ProductType.KIDS_LEARNING_MATERIALS: 8.99,
        ProductType.CAFE_RESTAURANT_PRINTABLES: 7.99,
        ProductType.GAME_RPG_ASSETS: 21.99,
        ProductType.THREE_D_PRINT_FILES: 24.99,
        ProductType.DIGITAL_BOOKMARKS: 2.99
    }
    
    @classmethod
    def calculate_price(cls, product_type: ProductType, 
                      platform: Platform,
                      price_range: Tuple[float, float] = (5.0, 25.0)) -> float:
        """Fiyat hesapla"""
        
        # Temel fiyat
        base_price = cls.BASE_PRICES.get(product_type, 5.99)
        
        # Platform çarpanı
        multiplier = cls.PLATFORM_MULTIPLIERS.get(platform, 1.0)
        
        # Hesaplanan fiyat
        calculated_price = base_price * multiplier
        
        # Fiyat aralığında sınırla
        min_price, max_price = price_range
        final_price = max(min_price, min(max_price, calculated_price))
        
        # .99 ile bitir
        return round(final_price - 0.01, 2)


class MetaGenerator:
    """Ana meta üretici sınıfı"""
    
    def __init__(self):
        self.ollama_client = OllamaClient()
        self.tag_generator = TagGenerator()
        self.price_calculator = PriceCalculator()
    
    async def generate_metadata(self, request: MetaGenerationRequest) -> MetaGenerationResult:
        """Meta verileri üret"""
        start_time = datetime.now()
        
        try:
            logger.info(f"🏷️ Meta üretimi başlatıldı: {request.product_title}")
            
            result = MetaGenerationResult(success=True)
            
            # Platform bazlı meta verileri üret
            for platform in request.platforms:
                if platform == Platform.ETSY:
                    result.etsy_metadata = await self._generate_etsy_metadata(request)
                elif platform == Platform.KDP:
                    result.kdp_metadata = await self._generate_kdp_metadata(request)
                elif platform == Platform.GUMROAD:
                    result.gumroad_metadata = await self._generate_gumroad_metadata(request)
                elif platform == Platform.SHOPIFY:
                    result.shopify_metadata = await self._generate_shopify_metadata(request)
            
            # Validasyon
            result.validation_errors = self._validate_metadata(result)
            
            # Dosyaları kaydet
            result.output_files = await self._save_metadata_files(request, result)
            
            result.generation_time = (datetime.now() - start_time).total_seconds()
            
            logger.success(f"✅ Meta üretimi tamamlandı ({result.generation_time:.1f}s)")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Meta üretim hatası: {e}")
            
            return MetaGenerationResult(
                success=False,
                error_message=str(e),
                generation_time=(datetime.now() - start_time).total_seconds()
            )
    
    async def _generate_etsy_metadata(self, request: MetaGenerationRequest) -> EtsyMetadata:
        """Etsy meta verileri üret"""
        logger.debug("🏷️ Etsy meta verileri üretiliyor...")
        
        # Başlığı optimize et (140 karakter limit)
        title = request.product_title[:140]
        
        # Tagları üret
        tags = self.tag_generator.generate_etsy_tags(
            request.product_type, request.product_title, request.keywords
        )
        
        # Açıklama üret
        description_prompt = f"""
Etsy için ürün açıklaması yaz:
Ürün: {request.product_title}
Tip: {request.product_type.value}
Hedef kitle: {request.target_audience}

Açıklama özellikleri:
- Satış odaklı ve ikna edici
- Ürünün faydalarını vurgula
- Kullanım alanlarını belirt
- Dijital ürün olduğunu açıkla
- Maksimum 500 kelime
"""
        
        description = await self.ollama_client.generate_text(
            description_prompt, max_tokens=800
        )
        
        # Fiyat hesapla
        price = self.price_calculator.calculate_price(
            request.product_type, Platform.ETSY, request.price_range
        )
        
        # Malzemeler ve renkler
        materials = ["Digital", "PDF", "Printable"]
        colors = self._extract_colors_from_title(request.product_title)
        
        return EtsyMetadata(
            title=title,
            tags=tags,
            description=description,
            materials=materials,
            colors=colors,
            price=price,
            dimensions="Digital File",
            style=["Modern", "Minimalist"],
            occasion=["Any Occasion"],
            recipient=["Adults", "Everyone"]
        )
    
    async def _generate_kdp_metadata(self, request: MetaGenerationRequest) -> KDPMetadata:
        """KDP meta verileri üret"""
        logger.debug("🏷️ KDP meta verileri üretiliyor...")
        
        # Alt başlık üret
        subtitle_prompt = f"""
KDP kitabı için alt başlık yaz:
Ana başlık: {request.product_title}
Ürün tipi: {request.product_type.value}

Alt başlık kısa ve açıklayıcı olmalı (maksimum 5 kelime).
"""
        
        subtitle = await self.ollama_client.generate_text(
            subtitle_prompt, max_tokens=100
        )
        
        # Açıklama üret
        description_prompt = f"""
KDP için kitap açıklaması yaz:
Kitap: {request.product_title}
Tip: {request.product_type.value}

Açıklama özellikleri:
- Kitabın içeriğini açıkla
- Hedef kitleyi belirt
- Faydalarını vurgula
- Maksimum 300 kelime
"""
        
        description = await self.ollama_client.generate_text(
            description_prompt, max_tokens=600
        )
        
        # Anahtar kelimeler
        keywords = self.tag_generator.generate_kdp_keywords(
            request.product_type, request.product_title, description
        )
        
        # Kategoriler
        categories = self._get_kdp_categories(request.product_type)
        
        # Fiyat
        price = self.price_calculator.calculate_price(
            request.product_type, Platform.KDP, request.price_range
        )
        
        return KDPMetadata(
            title=request.product_title,
            subtitle=subtitle.strip(),
            description=description,
            keywords=keywords,
            categories=categories,
            price=price,
            page_count=self._estimate_page_count(request.product_type)
        )
    
    async def _generate_gumroad_metadata(self, request: MetaGenerationRequest) -> GumroadMetadata:
        """Gumroad meta verileri üret"""
        logger.debug("🏷️ Gumroad meta verileri üretiliyor...")
        
        # Uzun açıklama üret
        description_prompt = f"""
Gumroad için ürün açıklaması yaz:
Ürün: {request.product_title}
Tip: {request.product_type.value}

Açıklama özellikleri:
- Detaylı ve kapsamlı
- Ürünün değerini vurgula
- Kullanım talimatları ekle
- Dijital ürün avantajlarını belirt
- Maksimum 1000 kelime
"""
        
        description = await self.ollama_client.generate_text(
            description_prompt, max_tokens=1500
        )
        
        # Fiyat
        price = self.price_calculator.calculate_price(
            request.product_type, Platform.GUMROAD, request.price_range
        )
        
        # Taglar
        tags = [tag for tag in self.tag_generator.generate_etsy_tags(
            request.product_type, request.product_title, request.keywords
        )[:10]]  # Gumroad için 10 tag limit
        
        return GumroadMetadata(
            name=request.product_title,
            description=description,
            price=price,
            tags=tags,
            category=self._get_gumroad_category(request.product_type),
            content_type="digital",
            file_info={
                "format": "PDF",
                "size": "Digital Download",
                "pages": self._estimate_page_count(request.product_type)
            }
        )
    
    async def _generate_shopify_metadata(self, request: MetaGenerationRequest) -> ShopifyMetadata:
        """Shopify meta verileri üret"""
        logger.debug("🏷️ Shopify meta verileri üretiliyor...")
        
        # Handle (URL slug) oluştur
        handle = self._create_shopify_handle(request.product_title)
        
        # SEO başlık ve açıklama
        seo_title = f"{request.product_title} - Digital Download"
        
        seo_description_prompt = f"""
Shopify için SEO açıklaması yaz:
Ürün: {request.product_title}
Tip: {request.product_type.value}

SEO açıklaması:
- Arama motorları için optimize edilmiş
- Ana anahtar kelimeleri içermeli
- Maksimum 160 karakter
"""
        
        seo_description = await self.ollama_client.generate_text(
            seo_description_prompt, max_tokens=200
        )
        
        # Ürün açıklaması
        description_prompt = f"""
Shopify için ürün açıklaması yaz:
Ürün: {request.product_title}
Tip: {request.product_type.value}

Açıklama özellikleri:
- E-ticaret odaklı
- Ürün özelliklerini listele
- Satın alma teşviki
- HTML formatında
- Maksimum 500 kelime
"""
        
        description = await self.ollama_client.generate_text(
            description_prompt, max_tokens=800
        )
        
        # Fiyat
        price = self.price_calculator.calculate_price(
            request.product_type, Platform.SHOPIFY, request.price_range
        )
        
        # Taglar
        tags = [tag.replace(" ", "-") for tag in self.tag_generator.generate_etsy_tags(
            request.product_type, request.product_title, request.keywords
        )[:15]]  # Shopify için 15 tag
        
        return ShopifyMetadata(
            title=request.product_title,
            handle=handle,
            description=description,
            vendor="Digital Product Factory",
            product_type=request.product_type.value.replace("_", " ").title(),
            tags=tags,
            price=price,
            compare_at_price=price * 1.3,  # %30 indirim görünümü
            sku=self._generate_sku(request.product_type, request.product_title),
            requires_shipping=False,
            seo_title=seo_title[:70],  # SEO title limit
            seo_description=seo_description[:160],  # Meta description limit
            collections=[request.product_type.value.replace("_", " ").title()]
        )
    
    def _validate_metadata(self, result: MetaGenerationResult) -> Dict[str, List[str]]:
        """Meta verileri validasyonu"""
        validation_errors = {}
        
        if result.etsy_metadata:
            errors = result.etsy_metadata.validate()
            if errors:
                validation_errors["etsy"] = errors
        
        if result.kdp_metadata:
            errors = result.kdp_metadata.validate()
            if errors:
                validation_errors["kdp"] = errors
        
        if result.gumroad_metadata:
            errors = result.gumroad_metadata.validate()
            if errors:
                validation_errors["gumroad"] = errors
        
        if result.shopify_metadata:
            errors = result.shopify_metadata.validate()
            if errors:
                validation_errors["shopify"] = errors
        
        return validation_errors
    
    async def _save_metadata_files(self, request: MetaGenerationRequest, 
                                  result: MetaGenerationResult) -> List[Path]:
        """Meta veri dosyalarını kaydet"""
        output_files = []
        
        # Çıktı dizini
        output_dir = settings.OUTPUTS_DIR / "metadata"
        output_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base_filename = self._sanitize_filename(request.product_title)
        
        # JSON dosyası
        json_file = output_dir / f"{base_filename}_{timestamp}.json"
        json_data = {
            "request": asdict(request),
            "result": {
                "etsy": asdict(result.etsy_metadata) if result.etsy_metadata else None,
                "kdp": asdict(result.kdp_metadata) if result.kdp_metadata else None,
                "gumroad": asdict(result.gumroad_metadata) if result.gumroad_metadata else None,
                "shopify": asdict(result.shopify_metadata) if result.shopify_metadata else None
            },
            "validation_errors": result.validation_errors,
            "generated_at": datetime.now().isoformat()
        }
        
        await file_manager.write_json(json_file, json_data)
        output_files.append(json_file)
        
        # Platform bazlı CSV dosyaları
        if result.etsy_metadata:
            csv_file = output_dir / f"{base_filename}_etsy_{timestamp}.csv"
            await self._save_etsy_csv(csv_file, result.etsy_metadata)
            output_files.append(csv_file)
        
        if result.shopify_metadata:
            csv_file = output_dir / f"{base_filename}_shopify_{timestamp}.csv"
            await self._save_shopify_csv(csv_file, result.shopify_metadata)
            output_files.append(csv_file)
        
        logger.info(f"🏷️ Meta dosyaları kaydedildi: {len(output_files)} dosya")
        
        return output_files
    
    async def _save_etsy_csv(self, file_path: Path, metadata: EtsyMetadata):
        """Etsy CSV dosyası kaydet"""
        headers = [
            "Title", "Description", "Tags", "Materials", "Colors",
            "Dimensions", "Price", "Category", "Style", "Occasion", "Recipient"
        ]
        
        row = [
            metadata.title,
            metadata.description,
            "|".join(metadata.tags),
            "|".join(metadata.materials),
            "|".join(metadata.colors),
            metadata.dimensions,
            metadata.price,
            metadata.category_id,
            "|".join(metadata.style),
            "|".join(metadata.occasion),
            "|".join(metadata.recipient)
        ]
        
        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(headers)
            writer.writerow(row)
    
    async def _save_shopify_csv(self, file_path: Path, metadata: ShopifyMetadata):
        """Shopify CSV dosyası kaydet"""
        headers = [
            "Handle", "Title", "Body (HTML)", "Vendor", "Product Type",
            "Tags", "Published", "Option1 Name", "Option1 Value", "Variant SKU",
            "Variant Grams", "Variant Inventory Tracker", "Variant Inventory Qty",
            "Variant Inventory Policy", "Variant Fulfillment Service",
            "Variant Price", "Variant Compare At Price", "Variant Requires Shipping",
            "Variant Taxable", "Image Src", "Image Position", "Image Alt Text",
            "Gift Card", "SEO Title", "SEO Description", "Google Shopping Category",
            "Google Shopping Gender", "Google Shopping Age Group", "Google Shopping MPN",
            "Google Shopping AdWords Grouping", "Google Shopping AdWords Labels",
            "Google Shopping Condition", "Google Shopping Custom Product",
            "Google Shopping Custom Label 0", "Google Shopping Custom Label 1",
            "Google Shopping Custom Label 2", "Google Shopping Custom Label 3",
            "Google Shopping Custom Label 4", "Variant Image", "Variant Weight Unit",
            "Variant Tax Code", "Cost per item", "Status"
        ]
        
        row = [
            metadata.handle, metadata.title, metadata.description, metadata.vendor,
            metadata.product_type, "|".join(metadata.tags), "TRUE", "Title", "Default Title",
            metadata.sku, metadata.weight, "shopify", metadata.inventory_quantity,
            "deny", "manual", metadata.price, metadata.compare_at_price,
            "FALSE" if not metadata.requires_shipping else "TRUE",
            "TRUE" if metadata.taxable else "FALSE", "", "", "", "FALSE",
            metadata.seo_title, metadata.seo_description, "", "", "", "", "", "",
            "new", "FALSE", "", "", "", "", "", "", "g", "", "", "active"
        ]
        
        with open(file_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(headers)
            writer.writerow(row)
    
    def _extract_colors_from_title(self, title: str) -> List[str]:
        """Başlıktan renkleri çıkar"""
        colors = [
            "black", "white", "red", "blue", "green", "yellow", "orange",
            "purple", "pink", "brown", "gray", "grey", "gold", "silver"
        ]
        
        found_colors = []
        title_lower = title.lower()
        
        for color in colors:
            if color in title_lower:
                found_colors.append(color.title())
        
        return found_colors[:5]  # Maksimum 5 renk
    
    def _get_kdp_categories(self, product_type: ProductType) -> List[str]:
        """KDP kategorileri"""
        categories = {
            ProductType.COLORING_BOOK: ["Arts & Photography > Drawing", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.WALL_ART: ["Arts & Photography > Decorative Arts & Design", "Crafts, Hobbies & Home > Home Improvement & Design"],
            ProductType.WORKSHEET: ["Education & Teaching > Schools & Teaching", "Children's Books > Education & Reference"],
            ProductType.MINIMALIST_MAP: ["Arts & Photography > Decorative Arts & Design", "Travel > Maps & Atlases"],
            ProductType.DIGITAL_PLANNER: ["Business & Money > Management & Leadership", "Self-Help > Personal Transformation"],
            ProductType.PRINTABLE: ["Crafts, Hobbies & Home > Crafts & Hobbies", "Arts & Photography > Graphic Design"],
            ProductType.STICKERS: ["Crafts, Hobbies & Home > Crafts & Hobbies", "Arts & Photography > Graphic Design"],
            ProductType.T_SHIRT_DESIGN: ["Arts & Photography > Graphic Design", "Crafts, Hobbies & Home > Fashion & Style"],
            ProductType.PUZZLE_BOOKS: ["Humor & Entertainment > Puzzles & Games", "Education & Teaching > Test Preparation"],
            ProductType.AI_INFLUENCER: ["Computers & Technology > Digital Media", "Business & Money > Marketing & Sales"],
            ProductType.MOCKUPS: ["Arts & Photography > Graphic Design", "Business & Money > Marketing & Sales"],
            ProductType.INVITATIONS: ["Crafts, Hobbies & Home > Weddings", "Arts & Photography > Graphic Design"],
            ProductType.BUSINESS_CARDS: ["Business & Money > Small Business & Entrepreneurship", "Arts & Photography > Graphic Design"],
            ProductType.TEMPLATES: ["Business & Money > Management & Leadership", "Arts & Photography > Graphic Design"],
            ProductType.PERSONALIZED_SONG_SHEETS: ["Arts & Photography > Music", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.EARRING_CARDS: ["Crafts, Hobbies & Home > Jewelry & Beadwork", "Arts & Photography > Graphic Design"],
            ProductType.PRINTABLE_STREET_SIGNS: ["Crafts, Hobbies & Home > Home Improvement & Design", "Arts & Photography > Graphic Design"],
            ProductType.SILHOUETTE_PORTRAITS: ["Arts & Photography > Individual Artists", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.TYPOGRAPHY_POSTERS: ["Arts & Photography > Graphic Design", "Crafts, Hobbies & Home > Home Improvement & Design"],
            ProductType.CANVA_BOX_TEMPLATES: ["Arts & Photography > Graphic Design", "Business & Money > Marketing & Sales"],
            ProductType.EMBROIDERY_DIGITIZING: ["Crafts, Hobbies & Home > Needlecrafts & Textile Crafts", "Arts & Photography > Graphic Design"],
            ProductType.SPIRAL_TEXT_ART: ["Arts & Photography > Graphic Design", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.SPIRAL_HUMAN_PHOTOS: ["Arts & Photography > Individual Artists", "Arts & Photography > Portraits & Selfies"],
            ProductType.NOTION_TEMPLATES: ["Business & Money > Management & Leadership", "Computers & Technology > Software"],
            ProductType.GOOGLE_SHEETS_TEMPLATES: ["Business & Money > Accounting", "Computers & Technology > Software"],
            ProductType.FRAME_PHOTOS: ["Arts & Photography > Individual Artists", "Crafts, Hobbies & Home > Home Improvement & Design"],
            ProductType.PROMPT_PACKS: ["Computers & Technology > Digital Media", "Arts & Photography > Graphic Design"],
            ProductType.DIGITAL_PRODUCT_BUNDLES: ["Business & Money > Marketing & Sales", "Arts & Photography > Graphic Design"],
            ProductType.BIRTHDAY_POSTERS: ["Crafts, Hobbies & Home > Parties & Celebrations", "Arts & Photography > Graphic Design"],
            ProductType.CUSTOM_SVG: ["Arts & Photography > Graphic Design", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.CUSTOM_POSTERS: ["Arts & Photography > Graphic Design", "Crafts, Hobbies & Home > Home Improvement & Design"],
            ProductType.CAKE_CUPCAKE_TOPPERS: ["Crafts, Hobbies & Home > Parties & Celebrations", "Cookbooks, Food & Wine > Baking"],
            ProductType.PERSONALIZED_NAME_PRINTS: ["Arts & Photography > Individual Artists", "Crafts, Hobbies & Home > Home Improvement & Design"],
            ProductType.WEDDING_INVITATIONS: ["Crafts, Hobbies & Home > Weddings", "Arts & Photography > Graphic Design"],
            ProductType.WORDPRESS_THEMES: ["Computers & Technology > Web Development & Design", "Business & Money > Marketing & Sales"],
            ProductType.SHOPIFY_THEMES: ["Computers & Technology > Web Development & Design", "Business & Money > E-commerce"],
            ProductType.CMS_THEMES: ["Computers & Technology > Web Development & Design", "Computers & Technology > Software"],
            ProductType.HTML_TEMPLATES: ["Computers & Technology > Web Development & Design", "Computers & Technology > Programming"],
            ProductType.PSD_TEMPLATES: ["Arts & Photography > Graphic Design", "Computers & Technology > Digital Media"],
            ProductType.VECTOR_CLIP_ART: ["Arts & Photography > Graphic Design", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.DXF_CAD_PLANS: ["Engineering & Transportation > Engineering", "Crafts, Hobbies & Home > Home Improvement & Design"],
            ProductType.TINY_HOUSE_PLANS: ["Crafts, Hobbies & Home > Home Improvement & Design", "Engineering & Transportation > Engineering"],
            ProductType.RESUMES: ["Business & Money > Job Hunting & Careers", "Education & Teaching > Higher & Continuing Education"],
            ProductType.TUMBLER_WRAPS: ["Crafts, Hobbies & Home > Crafts & Hobbies", "Arts & Photography > Graphic Design"],
            ProductType.POWERPOINT_TEMPLATES: ["Business & Money > Management & Leadership", "Education & Teaching > Schools & Teaching"],
            ProductType.ONLINE_COURSE_OUTLINES: ["Education & Teaching > Higher & Continuing Education", "Business & Money > Skills"],
            ProductType.AI_COMIC_FACTORY: ["Comics & Graphic Novels > Graphic Novels", "Computers & Technology > Digital Media"],
            ProductType.SEWING_PATTERNS: ["Crafts, Hobbies & Home > Needlecrafts & Textile Crafts", "Crafts, Hobbies & Home > Fashion & Style"],
            ProductType.KNITTING_PATTERNS: ["Crafts, Hobbies & Home > Needlecrafts & Textile Crafts", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.CROCHET_PATTERNS: ["Crafts, Hobbies & Home > Needlecrafts & Textile Crafts", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.EMBROIDERY_PATTERNS: ["Crafts, Hobbies & Home > Needlecrafts & Textile Crafts", "Arts & Photography > Decorative Arts & Design"],
            ProductType.PRINTABLE_CARDS: ["Crafts, Hobbies & Home > Parties & Celebrations", "Arts & Photography > Graphic Design"],
            ProductType.LABELS_GIFT_TAGS: ["Crafts, Hobbies & Home > Parties & Celebrations", "Arts & Photography > Graphic Design"],
            ProductType.LIGHTROOM_PRESETS: ["Arts & Photography > Photography & Video", "Computers & Technology > Digital Media"],
            ProductType.PROCREATE_BRUSHES: ["Arts & Photography > Drawing", "Computers & Technology > Digital Media"],
            ProductType.WALLPAPERS: ["Arts & Photography > Decorative Arts & Design", "Computers & Technology > Digital Media"],
            ProductType.ZOOM_BACKGROUNDS: ["Business & Money > Management & Leadership", "Computers & Technology > Digital Media"],
            ProductType.WRAPPING_PAPER_PATTERNS: ["Crafts, Hobbies & Home > Parties & Celebrations", "Arts & Photography > Graphic Design"],
            ProductType.TODO_LISTS: ["Self-Help > Personal Transformation", "Business & Money > Management & Leadership"],
            ProductType.BUDGET_TRACKERS: ["Business & Money > Personal Finance", "Self-Help > Personal Transformation"],
            ProductType.MEAL_PLANNERS: ["Health, Fitness & Dieting > Nutrition", "Cookbooks, Food & Wine > Meal Planning"],
            ProductType.CALENDARS: ["Calendars > Appointment Calendars & Planners", "Business & Money > Management & Leadership"],
            ProductType.RECIPE_CARDS: ["Cookbooks, Food & Wine > Regional & International", "Crafts, Hobbies & Home > Crafts & Hobbies"],
            ProductType.WORKBOOKS: ["Education & Teaching > Schools & Teaching", "Self-Help > Personal Transformation"],
            ProductType.KIDS_LEARNING_MATERIALS: ["Children's Books > Education & Reference", "Education & Teaching > Early Childhood Education"],
            ProductType.CAFE_RESTAURANT_PRINTABLES: ["Business & Money > Industries > Hospitality, Travel & Tourism", "Arts & Photography > Graphic Design"],
            ProductType.GAME_RPG_ASSETS: ["Humor & Entertainment > Puzzles & Games", "Arts & Photography > Graphic Design"],
            ProductType.THREE_D_PRINT_FILES: ["Engineering & Transportation > Engineering", "Computers & Technology > Digital Media"],
            ProductType.DIGITAL_BOOKMARKS: ["Arts & Photography > Graphic Design", "Crafts, Hobbies & Home > Crafts & Hobbies"]
        }
        
        return categories.get(product_type, ["Arts & Photography", "Crafts, Hobbies & Home"])
    
    def _get_gumroad_category(self, product_type: ProductType) -> str:
        """Gumroad kategorisi"""
        categories = {
            ProductType.COLORING_BOOK: "Art",
            ProductType.WALL_ART: "Design",
            ProductType.MINIMALIST_MAP: "Design",
            ProductType.WORKSHEET: "Education",
            ProductType.DIGITAL_PLANNER: "Productivity",
            ProductType.PRINTABLE: "Design",
            ProductType.STICKERS: "Design",
            ProductType.T_SHIRT_DESIGN: "Design",
            ProductType.PUZZLE_BOOKS: "Education",
            ProductType.AI_INFLUENCER: "Digital Marketing",
            ProductType.MOCKUPS: "Design",
            ProductType.INVITATIONS: "Design",
            ProductType.BUSINESS_CARDS: "Business",
            ProductType.TEMPLATES: "Design",
            ProductType.PERSONALIZED_SONG_SHEETS: "Music",
            ProductType.EARRING_CARDS: "Design",
            ProductType.PRINTABLE_STREET_SIGNS: "Design",
            ProductType.SILHOUETTE_PORTRAITS: "Art",
            ProductType.TYPOGRAPHY_POSTERS: "Design",
            ProductType.CANVA_BOX_TEMPLATES: "Design",
            ProductType.EMBROIDERY_DIGITIZING: "Crafts",
            ProductType.SPIRAL_TEXT_ART: "Art",
            ProductType.SPIRAL_HUMAN_PHOTOS: "Art",
            ProductType.NOTION_TEMPLATES: "Productivity",
            ProductType.GOOGLE_SHEETS_TEMPLATES: "Productivity",
            ProductType.FRAME_PHOTOS: "Art",
            ProductType.PROMPT_PACKS: "Digital Marketing",
            ProductType.DIGITAL_PRODUCT_BUNDLES: "Business",
            ProductType.BIRTHDAY_POSTERS: "Design",
            ProductType.CUSTOM_SVG: "Design",
            ProductType.CUSTOM_POSTERS: "Design",
            ProductType.CAKE_CUPCAKE_TOPPERS: "Design",
            ProductType.PERSONALIZED_NAME_PRINTS: "Art",
            ProductType.WEDDING_INVITATIONS: "Design",
            ProductType.WORDPRESS_THEMES: "Web Development",
            ProductType.SHOPIFY_THEMES: "Web Development",
            ProductType.CMS_THEMES: "Web Development",
            ProductType.HTML_TEMPLATES: "Web Development",
            ProductType.PSD_TEMPLATES: "Design",
            ProductType.VECTOR_CLIP_ART: "Design",
            ProductType.DXF_CAD_PLANS: "Engineering",
            ProductType.TINY_HOUSE_PLANS: "Architecture",
            ProductType.RESUMES: "Business",
            ProductType.TUMBLER_WRAPS: "Design",
            ProductType.POWERPOINT_TEMPLATES: "Business",
            ProductType.ONLINE_COURSE_OUTLINES: "Education",
            ProductType.AI_COMIC_FACTORY: "Art",
            ProductType.SEWING_PATTERNS: "Crafts",
            ProductType.KNITTING_PATTERNS: "Crafts",
            ProductType.CROCHET_PATTERNS: "Crafts",
            ProductType.EMBROIDERY_PATTERNS: "Crafts",
            ProductType.PRINTABLE_CARDS: "Design",
            ProductType.LABELS_GIFT_TAGS: "Design",
            ProductType.LIGHTROOM_PRESETS: "Photography",
            ProductType.PROCREATE_BRUSHES: "Art",
            ProductType.WALLPAPERS: "Design",
            ProductType.ZOOM_BACKGROUNDS: "Design",
            ProductType.WRAPPING_PAPER_PATTERNS: "Design",
            ProductType.TODO_LISTS: "Productivity",
            ProductType.BUDGET_TRACKERS: "Finance",
            ProductType.MEAL_PLANNERS: "Health & Fitness",
            ProductType.CALENDARS: "Productivity",
            ProductType.RECIPE_CARDS: "Food & Drink",
            ProductType.WORKBOOKS: "Education",
            ProductType.KIDS_LEARNING_MATERIALS: "Education",
            ProductType.CAFE_RESTAURANT_PRINTABLES: "Business",
            ProductType.GAME_RPG_ASSETS: "Gaming",
            ProductType.THREE_D_PRINT_FILES: "3D",
            ProductType.DIGITAL_BOOKMARKS: "Design"
        }
        
        return categories.get(product_type, "Art")
    
    def _estimate_page_count(self, product_type: ProductType) -> int:
        """Sayfa sayısını tahmin et"""
        page_counts = {
            ProductType.COLORING_BOOK: 50,
            ProductType.WALL_ART: 1,
            ProductType.MINIMALIST_MAP: 1,
            ProductType.WORKSHEET: 10,
            ProductType.DIGITAL_PLANNER: 100,
            ProductType.PRINTABLE: 5,
            ProductType.STICKERS: 1,
            ProductType.T_SHIRT_DESIGN: 1,
            ProductType.PUZZLE_BOOKS: 80,
            ProductType.AI_INFLUENCER: 20,
            ProductType.MOCKUPS: 5,
            ProductType.INVITATIONS: 2,
            ProductType.BUSINESS_CARDS: 1,
            ProductType.TEMPLATES: 15,
            ProductType.PERSONALIZED_SONG_SHEETS: 2,
            ProductType.EARRING_CARDS: 1,
            ProductType.PRINTABLE_STREET_SIGNS: 1,
            ProductType.SILHOUETTE_PORTRAITS: 1,
            ProductType.TYPOGRAPHY_POSTERS: 1,
            ProductType.CANVA_BOX_TEMPLATES: 5,
            ProductType.EMBROIDERY_DIGITIZING: 1,
            ProductType.SPIRAL_TEXT_ART: 1,
            ProductType.SPIRAL_HUMAN_PHOTOS: 1,
            ProductType.NOTION_TEMPLATES: 25,
            ProductType.GOOGLE_SHEETS_TEMPLATES: 5,
            ProductType.FRAME_PHOTOS: 1,
            ProductType.PROMPT_PACKS: 30,
            ProductType.DIGITAL_PRODUCT_BUNDLES: 50,
            ProductType.BIRTHDAY_POSTERS: 1,
            ProductType.CUSTOM_SVG: 1,
            ProductType.CUSTOM_POSTERS: 1,
            ProductType.CAKE_CUPCAKE_TOPPERS: 2,
            ProductType.PERSONALIZED_NAME_PRINTS: 1,
            ProductType.WEDDING_INVITATIONS: 3,
            ProductType.WORDPRESS_THEMES: 1,
            ProductType.SHOPIFY_THEMES: 1,
            ProductType.CMS_THEMES: 1,
            ProductType.HTML_TEMPLATES: 1,
            ProductType.PSD_TEMPLATES: 1,
            ProductType.VECTOR_CLIP_ART: 10,
            ProductType.DXF_CAD_PLANS: 5,
            ProductType.TINY_HOUSE_PLANS: 15,
            ProductType.RESUMES: 2,
            ProductType.TUMBLER_WRAPS: 1,
            ProductType.POWERPOINT_TEMPLATES: 20,
            ProductType.ONLINE_COURSE_OUTLINES: 40,
            ProductType.AI_COMIC_FACTORY: 25,
            ProductType.SEWING_PATTERNS: 8,
            ProductType.KNITTING_PATTERNS: 6,
            ProductType.CROCHET_PATTERNS: 6,
            ProductType.EMBROIDERY_PATTERNS: 4,
            ProductType.PRINTABLE_CARDS: 4,
            ProductType.LABELS_GIFT_TAGS: 2,
            ProductType.LIGHTROOM_PRESETS: 1,
            ProductType.PROCREATE_BRUSHES: 1,
            ProductType.WALLPAPERS: 1,
            ProductType.ZOOM_BACKGROUNDS: 1,
            ProductType.WRAPPING_PAPER_PATTERNS: 2,
            ProductType.TODO_LISTS: 12,
            ProductType.BUDGET_TRACKERS: 15,
            ProductType.MEAL_PLANNERS: 30,
            ProductType.CALENDARS: 12,
            ProductType.RECIPE_CARDS: 20,
            ProductType.WORKBOOKS: 60,
            ProductType.KIDS_LEARNING_MATERIALS: 35,
            ProductType.CAFE_RESTAURANT_PRINTABLES: 8,
            ProductType.GAME_RPG_ASSETS: 25,
            ProductType.THREE_D_PRINT_FILES: 1,
            ProductType.DIGITAL_BOOKMARKS: 2
        }
        
        return page_counts.get(product_type, 25)
    
    def _create_shopify_handle(self, title: str) -> str:
        """Shopify handle oluştur"""
        # Küçük harfe çevir ve özel karakterleri temizle
        handle = re.sub(r'[^a-zA-Z0-9\s-]', '', title.lower())
        # Boşlukları tire ile değiştir
        handle = re.sub(r'\s+', '-', handle)
        # Çoklu tireleri tek tire yap
        handle = re.sub(r'-+', '-', handle)
        # Başındaki ve sonundaki tireleri kaldır
        handle = handle.strip('-')
        
        return handle[:100]  # Shopify handle limit
    
    def _generate_sku(self, product_type: ProductType, title: str) -> str:
        """SKU oluştur"""
        type_prefix = {
            ProductType.COLORING_BOOK: "CB",
            ProductType.WALL_ART: "WA",
            ProductType.MINIMALIST_MAP: "MM",
            ProductType.WORKSHEET: "WS",
            ProductType.DIGITAL_PLANNER: "DP",
            ProductType.PRINTABLE: "PR",
            ProductType.STICKERS: "ST",
            ProductType.T_SHIRT_DESIGN: "TD",
            ProductType.PUZZLE_BOOKS: "PB",
            ProductType.AI_INFLUENCER: "AI",
            ProductType.MOCKUPS: "MU",
            ProductType.INVITATIONS: "IN",
            ProductType.BUSINESS_CARDS: "BC",
            ProductType.TEMPLATES: "TM",
            ProductType.PERSONALIZED_SONG_SHEETS: "PS",
            ProductType.EARRING_CARDS: "EC",
            ProductType.PRINTABLE_STREET_SIGNS: "SS",
            ProductType.SILHOUETTE_PORTRAITS: "SP",
            ProductType.TYPOGRAPHY_POSTERS: "TP",
            ProductType.CANVA_BOX_TEMPLATES: "CT",
            ProductType.EMBROIDERY_DIGITIZING: "ED",
            ProductType.SPIRAL_TEXT_ART: "SA",
            ProductType.SPIRAL_HUMAN_PHOTOS: "SH",
            ProductType.NOTION_TEMPLATES: "NT",
            ProductType.GOOGLE_SHEETS_TEMPLATES: "GS",
            ProductType.FRAME_PHOTOS: "FP",
            ProductType.PROMPT_PACKS: "PP",
            ProductType.DIGITAL_PRODUCT_BUNDLES: "DB",
            ProductType.BIRTHDAY_POSTERS: "BP",
            ProductType.CUSTOM_SVG: "CS",
            ProductType.CUSTOM_POSTERS: "CP",
            ProductType.CAKE_CUPCAKE_TOPPERS: "CC",
            ProductType.PERSONALIZED_NAME_PRINTS: "PN",
            ProductType.WEDDING_INVITATIONS: "WI",
            ProductType.WORDPRESS_THEMES: "WT",
            ProductType.SHOPIFY_THEMES: "ST",
            ProductType.CMS_THEMES: "CM",
            ProductType.HTML_TEMPLATES: "HT",
            ProductType.PSD_TEMPLATES: "PT",
            ProductType.VECTOR_CLIP_ART: "VC",
            ProductType.DXF_CAD_PLANS: "DC",
            ProductType.TINY_HOUSE_PLANS: "TH",
            ProductType.RESUMES: "RS",
            ProductType.TUMBLER_WRAPS: "TW",
            ProductType.POWERPOINT_TEMPLATES: "PP",
            ProductType.ONLINE_COURSE_OUTLINES: "OC",
            ProductType.AI_COMIC_FACTORY: "AC",
            ProductType.SEWING_PATTERNS: "SW",
            ProductType.KNITTING_PATTERNS: "KN",
            ProductType.CROCHET_PATTERNS: "CR",
            ProductType.EMBROIDERY_PATTERNS: "EP",
            ProductType.PRINTABLE_CARDS: "PC",
            ProductType.LABELS_GIFT_TAGS: "LG",
            ProductType.LIGHTROOM_PRESETS: "LR",
            ProductType.PROCREATE_BRUSHES: "PB",
            ProductType.WALLPAPERS: "WP",
            ProductType.ZOOM_BACKGROUNDS: "ZB",
            ProductType.WRAPPING_PAPER_PATTERNS: "WR",
            ProductType.TODO_LISTS: "TD",
            ProductType.BUDGET_TRACKERS: "BT",
            ProductType.MEAL_PLANNERS: "MP",
            ProductType.CALENDARS: "CL",
            ProductType.RECIPE_CARDS: "RC",
            ProductType.WORKBOOKS: "WB",
            ProductType.KIDS_LEARNING_MATERIALS: "KL",
            ProductType.CAFE_RESTAURANT_PRINTABLES: "CF",
            ProductType.GAME_RPG_ASSETS: "GA",
            ProductType.THREE_D_PRINT_FILES: "3D",
            ProductType.DIGITAL_BOOKMARKS: "DM"
        }
        
        prefix = type_prefix.get(product_type, "DP")
        
        # Başlıktan kısa kod oluştur
        words = re.findall(r'\b\w+\b', title.upper())
        code = ''.join([word[:2] for word in words[:3]])
        
        # Timestamp ekle
        timestamp = datetime.now().strftime("%m%d")
        
        return f"{prefix}-{code}-{timestamp}"
    
    def _sanitize_filename(self, filename: str) -> str:
        """Dosya adını temizle"""
        # Özel karakterleri kaldır
        sanitized = re.sub(r'[^a-zA-Z0-9\s-_]', '', filename)
        # Boşlukları alt çizgi ile değiştir
        sanitized = re.sub(r'\s+', '_', sanitized)
        # Çoklu alt çizgileri tek alt çizgi yap
        sanitized = re.sub(r'_+', '_', sanitized)
        
        return sanitized[:50]  # Maksimum 50 karakter


# Convenience functions
async def generate_platform_metadata(product_title: str,
                                    product_type: ProductType,
                                    platforms: List[Platform],
                                    description: str = "",
                                    keywords: List[str] = None) -> MetaGenerationResult:
    """Platform meta verileri üret"""
    if keywords is None:
        keywords = []
    
    request = MetaGenerationRequest(
        product_title=product_title,
        product_type=product_type,
        platforms=platforms,
        description=description,
        keywords=keywords
    )
    
    generator = MetaGenerator()
    return await generator.generate_metadata(request)


async def generate_all_platform_metadata(product_title: str,
                                        product_type: ProductType) -> MetaGenerationResult:
    """Tüm platformlar için meta veri üret"""
    platforms = [Platform.ETSY, Platform.KDP, Platform.GUMROAD, Platform.SHOPIFY]
    
    return await generate_platform_metadata(
        product_title, product_type, platforms
    )


if __name__ == "__main__":
    import asyncio
    
    # Test kodu
    async def test_meta_generation():
        logger.info("🧪 Meta üretimi test ediliyor...")
        
        request = MetaGenerationRequest(
            product_title="Minimalist Mountain Landscape Coloring Book",
            product_type=ProductType.COLORING_BOOK,
            platforms=[Platform.ETSY, Platform.KDP],
            description="Beautiful mountain landscapes for relaxation",
            keywords=["mountain", "landscape", "nature", "relaxation"],
            target_audience="Adults who enjoy coloring"
        )
        
        generator = MetaGenerator()
        result = await generator.generate_metadata(request)
        
        print(f"\n🏷️ Meta Üretim Sonucu:")
        print(f"Başarılı: {result.success}")
        print(f"Süre: {result.generation_time:.1f}s")
        print(f"Çıktı dosyaları: {len(result.output_files)}")
        
        if result.etsy_metadata:
            print(f"\nEtsy Tagları: {len(result.etsy_metadata.tags)}")
            print(f"Etsy Fiyat: ${result.etsy_metadata.price}")
        
        if result.kdp_metadata:
            print(f"\nKDP Anahtar Kelimeler: {len(result.kdp_metadata.keywords)}")
            print(f"KDP Fiyat: ${result.kdp_metadata.price}")
        
        if result.validation_errors:
            print(f"\nValidasyon Hataları: {result.validation_errors}")
        
        if result.error_message:
            print(f"Hata: {result.error_message}")
    
    # Test'i çalıştır
    asyncio.run(test_meta_generation())