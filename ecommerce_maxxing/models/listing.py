from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime
from enum import Enum


class Platform(str, Enum):
    EBAY = "ebay"
    MERCARI = "mercari"
    POSHMARK = "poshmark"
    DEPOP = "depop"
    FACEBOOK_MARKETPLACE = "facebook_marketplace"
    ETSY = "etsy"
    GRAILED = "grailed"
    VINTED = "vinted"


class ListingStatus(str, Enum):
    DRAFT = "draft"
    PENDING = "pending"
    ACTIVE = "active"
    SOLD = "sold"
    CANCELLED = "cancelled"
    ERROR = "error"


class Offer(BaseModel):
    """Model for an offer on a listing"""
    platform: Platform
    offer_id: str
    amount: float
    buyer_username: Optional[str] = None
    message: Optional[str] = None
    status: str = "pending"
    created_at: datetime = Field(default_factory=datetime.now)


class Message(BaseModel):
    """Model for a message about a listing"""
    platform: Platform
    message_id: str
    sender_username: str
    content: str
    is_read: bool = False
    replied: bool = False
    created_at: datetime = Field(default_factory=datetime.now)


class Listing(BaseModel):
    """Model for a listing on a platform"""
    id: str
    product_id: str
    platform: Platform

    # Listing details
    platform_listing_id: Optional[str] = None
    url: Optional[str] = None
    title: str
    description: str
    price: float
    shipping_cost: float = 0.0
    photo_urls: List[str] = []

    # Status
    status: ListingStatus = ListingStatus.DRAFT
    views: int = 0
    likes: int = 0
    offers: List[Offer] = []
    messages: List[Message] = []

    # Platform-specific data
    platform_data: Dict = {}

    # Tracking
    listed_at: Optional[datetime] = None
    sold_at: Optional[datetime] = None
    delisted_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

    # Analytics
    price_changes: List[dict] = []
    promotion_history: List[dict] = []
