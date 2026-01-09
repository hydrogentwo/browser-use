"""Configuration management for E-commerce Maxxing"""

import os
from pathlib import Path
from typing import Optional
from pydantic import BaseModel


class Config(BaseModel):
    """Application configuration"""

    # API Keys
    openai_api_key: Optional[str] = None

    # Directories
    data_dir: str = "data"
    photos_dir: str = "photos"
    processed_photos_dir: str = "processed_photos"
    training_data_dir: str = "training_data"

    # Browser settings
    headless: bool = False
    browser_timeout: int = 120000  # 2 minutes

    # Platform credentials (use environment variables in production)
    ebay_username: Optional[str] = None
    ebay_password: Optional[str] = None

    mercari_username: Optional[str] = None
    mercari_password: Optional[str] = None

    poshmark_username: Optional[str] = None
    poshmark_password: Optional[str] = None

    depop_username: Optional[str] = None
    depop_password: Optional[str] = None

    # Model settings
    default_model: str = "gpt-4o"
    vision_enabled: bool = True

    # Photo processing
    remove_backgrounds: bool = True
    optimize_photo_order: bool = True

    # Pricing
    min_comparables: int = 5
    max_comparables: int = 30
    days_back_for_comparables: int = 90

    # Monitoring
    check_interval_minutes: int = 30
    auto_respond_to_messages: bool = False

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables"""
        return cls(
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            ebay_username=os.getenv("EBAY_USERNAME"),
            ebay_password=os.getenv("EBAY_PASSWORD"),
            mercari_username=os.getenv("MERCARI_USERNAME"),
            mercari_password=os.getenv("MERCARI_PASSWORD"),
            poshmark_username=os.getenv("POSHMARK_USERNAME"),
            poshmark_password=os.getenv("POSHMARK_PASSWORD"),
            depop_username=os.getenv("DEPOP_USERNAME"),
            depop_password=os.getenv("DEPOP_PASSWORD"),
            headless=os.getenv("HEADLESS", "false").lower() == "true",
        )


# Global config instance
config = Config.from_env()
