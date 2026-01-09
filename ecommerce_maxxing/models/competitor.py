from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
from .listing import Platform


class CompetitorActionType(str, Enum):
    LISTED = "listed"
    PRICE_CHANGE = "price_change"
    SOLD = "sold"
    DELISTED = "delisted"
    PROMOTED = "promoted"


class CompetitorAction(BaseModel):
    """Model for tracking competitor actions"""
    action_type: CompetitorActionType
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class CompetitorListing(BaseModel):
    """Model for tracking competitor listings"""
    id: str
    platform: Platform
    listing_url: str

    # Seller info
    seller_username: str
    seller_rating: Optional[float] = None
    seller_sales_count: Optional[int] = None

    # Listing details
    title: str
    description: Optional[str] = None
    current_price: float
    original_price: Optional[float] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    condition: Optional[str] = None

    # Photos
    photo_urls: List[str] = []

    # Engagement metrics
    views: Optional[int] = None
    likes: Optional[int] = None

    # Status
    is_active: bool = True
    is_sold: bool = False

    # Tracking
    first_seen_at: datetime = Field(default_factory=datetime.now)
    last_checked_at: datetime = Field(default_factory=datetime.now)
    sold_at: Optional[datetime] = None

    # Action history
    actions: List[CompetitorAction] = []

    # Analysis
    is_similar_to_our_products: bool = False
    similarity_score: float = 0.0
    our_product_ids: List[str] = []

    # Notes
    notes: str = ""
