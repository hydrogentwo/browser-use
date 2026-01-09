from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class PhotoProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class ProductPhoto(BaseModel):
    """Model for product photos"""
    original_path: str
    processed_path: Optional[str] = None
    background_removed_path: Optional[str] = None
    order_score: float = 0.0
    optimal_order: Optional[int] = None
    processing_status: PhotoProcessingStatus = PhotoProcessingStatus.PENDING
    created_at: datetime = Field(default_factory=datetime.now)


class ProductCondition(str, Enum):
    NEW_WITH_TAGS = "new_with_tags"
    NEW_WITHOUT_TAGS = "new_without_tags"
    LIKE_NEW = "like_new"
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


class Product(BaseModel):
    """Model for a product to be listed"""
    id: str
    photos: List[ProductPhoto] = []

    # Item identification
    ocr_text: List[str] = []
    identified_brand: Optional[str] = None
    identified_model: Optional[str] = None
    identified_category: Optional[str] = None
    reverse_search_matches: List[dict] = []

    # Pricing information
    suggested_price: Optional[float] = None
    comparable_listings: List[dict] = []
    price_confidence: float = 0.0

    # User provided information
    user_title: Optional[str] = None
    user_description: Optional[str] = None
    user_price: Optional[float] = None
    condition: Optional[ProductCondition] = None

    # Generated listing information
    optimized_title: Optional[str] = None
    optimized_description: Optional[str] = None
    tags: List[str] = []

    # Training feedback
    user_confirmed_match: Optional[str] = None
    credit_awarded: bool = False

    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)
