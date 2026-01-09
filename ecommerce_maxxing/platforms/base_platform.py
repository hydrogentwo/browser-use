from abc import ABC, abstractmethod
from typing import List, Dict, Optional
from pydantic import BaseModel
from langchain_openai import ChatOpenAI
from browser_use import Agent, Browser
import logging

logger = logging.getLogger(__name__)


class PlatformConfig(BaseModel):
    """Configuration for platform integration"""
    username: Optional[str] = None
    password: Optional[str] = None
    api_key: Optional[str] = None
    headless: bool = False
    session_cookies: Optional[str] = None


class BasePlatform(ABC):
    """
    Base class for e-commerce platform integrations
    Defines the interface that all platforms must implement
    """

    def __init__(self, config: PlatformConfig, llm: Optional[ChatOpenAI] = None, browser: Optional[Browser] = None):
        """
        Initialize platform integration

        Args:
            config: Platform configuration
            llm: Language model for agents
            browser: Browser instance
        """
        self.config = config
        self.llm = llm or ChatOpenAI(model="gpt-4o")
        self.browser = browser
        self.platform_name = self.__class__.__name__.replace('Platform', '').lower()

    @abstractmethod
    async def login(self) -> bool:
        """
        Log into the platform

        Returns:
            True if login successful
        """
        pass

    @abstractmethod
    async def create_listing(
        self,
        title: str,
        description: str,
        price: float,
        photos: List[str],
        category: Optional[str] = None,
        condition: Optional[str] = None,
        additional_fields: Optional[Dict] = None,
    ) -> Dict:
        """
        Create a new listing on the platform

        Args:
            title: Listing title
            description: Listing description
            price: Price
            photos: List of photo file paths
            category: Product category
            condition: Product condition
            additional_fields: Platform-specific additional fields

        Returns:
            Dict with listing_id, url, and status
        """
        pass

    @abstractmethod
    async def delete_listing(self, listing_id: str) -> bool:
        """
        Delete/delist a listing

        Args:
            listing_id: Platform-specific listing ID

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    async def update_listing(
        self,
        listing_id: str,
        updates: Dict,
    ) -> bool:
        """
        Update an existing listing

        Args:
            listing_id: Platform-specific listing ID
            updates: Dictionary of fields to update

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    async def get_messages(self) -> List[Dict]:
        """
        Get new messages from buyers

        Returns:
            List of message dictionaries
        """
        pass

    @abstractmethod
    async def send_message(
        self,
        conversation_id: str,
        message: str,
    ) -> bool:
        """
        Send a message to a buyer

        Args:
            conversation_id: Conversation/thread ID
            message: Message text

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    async def get_offers(self) -> List[Dict]:
        """
        Get pending offers on listings

        Returns:
            List of offer dictionaries
        """
        pass

    @abstractmethod
    async def respond_to_offer(
        self,
        offer_id: str,
        action: str,
        counter_price: Optional[float] = None,
    ) -> bool:
        """
        Respond to an offer (accept, decline, counter)

        Args:
            offer_id: Offer ID
            action: "accept", "decline", or "counter"
            counter_price: Price for counter offer

        Returns:
            True if successful
        """
        pass

    @abstractmethod
    async def search_sold_listings(
        self,
        query: str,
        max_results: int = 20,
    ) -> List[Dict]:
        """
        Search sold listings for pricing research

        Args:
            query: Search query
            max_results: Maximum results to return

        Returns:
            List of sold listing dictionaries
        """
        pass

    @abstractmethod
    async def get_my_listings(self) -> List[Dict]:
        """
        Get all active listings for the logged-in user

        Returns:
            List of active listing dictionaries
        """
        pass

    @abstractmethod
    async def search_listings(
        self,
        query: str,
        filters: Optional[Dict] = None,
        max_results: int = 20,
    ) -> List[Dict]:
        """
        Search active listings (for competitor tracking)

        Args:
            query: Search query
            filters: Optional filters (category, condition, price range, etc.)
            max_results: Maximum results

        Returns:
            List of listing dictionaries
        """
        pass

    async def _create_agent(self, task: str) -> Agent:
        """
        Create an agent for this platform

        Args:
            task: Task description for the agent

        Returns:
            Configured Agent instance
        """
        return Agent(
            task=task,
            llm=self.llm,
            browser=self.browser,
        )

    def _extract_listing_id(self, url: str) -> Optional[str]:
        """
        Extract listing ID from URL (platform-specific implementation)

        Args:
            url: Listing URL

        Returns:
            Listing ID or None
        """
        # Override in subclasses with platform-specific logic
        return None
