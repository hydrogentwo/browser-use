import logging
import re
from typing import List, Dict, Optional
from .base_platform import BasePlatform

logger = logging.getLogger(__name__)


class PoshmarkPlatform(BasePlatform):
    """Poshmark platform integration"""

    BASE_URL = "https://poshmark.com"

    async def login(self) -> bool:
        """Log into Poshmark"""
        try:
            logger.info("Logging into Poshmark")

            agent = await self._create_agent(
                task=f"""
                Go to {self.BASE_URL}.
                Click "Log In".
                Enter username/email: <secret>username</secret>
                Enter password: <secret>password</secret>
                Complete login.
                """
            )

            agent.sensitive_data = {
                'username': self.config.username,
                'password': self.config.password,
            }

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error logging into Poshmark: {e}")
            return False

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
        """Create Poshmark listing"""
        try:
            logger.info(f"Creating Poshmark listing: {title}")

            # Poshmark requires brand, size, and other fashion-specific fields
            brand = additional_fields.get('brand', 'Other') if additional_fields else 'Other'
            size = additional_fields.get('size', 'One Size') if additional_fields else 'One Size'

            photo_list = '\n'.join(f"- {photo}" for photo in photos)

            agent = await self._create_agent(
                task=f"""
                Go to Poshmark and create a new listing.

                Fill in:
                - Category: {category or 'Women'}
                - Brand: {brand}
                - Title: {title}
                - Size: {size}
                - Condition: {condition or 'Good - Used'}
                - Description: {description}
                - Price: ${price}
                - Upload photos:
                {photo_list}

                Complete and list the item.
                Return the listing URL and ID.
                """
            )

            history = await agent.run()
            result = history.final_result()

            listing_url = self._extract_url_from_result(result)
            listing_id = self._extract_listing_id(listing_url) if listing_url else None

            return {
                'success': True,
                'listing_id': listing_id,
                'url': listing_url,
                'platform': 'poshmark',
            }

        except Exception as e:
            logger.error(f"Error creating Poshmark listing: {e}")
            return {'success': False, 'error': str(e)}

    async def delete_listing(self, listing_id: str) -> bool:
        """Delete Poshmark listing"""
        try:
            agent = await self._create_agent(
                task=f"""
                Go to Poshmark closet/listings.
                Find listing {listing_id}.
                Delete or mark as not for sale.
                Confirm action.
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error deleting Poshmark listing: {e}")
            return False

    async def update_listing(self, listing_id: str, updates: Dict) -> bool:
        """Update Poshmark listing"""
        try:
            update_details = '\n'.join(f"- {k}: {v}" for k, v in updates.items())

            agent = await self._create_agent(
                task=f"""
                Go to Poshmark and find listing {listing_id}.
                Edit the listing:
                {update_details}
                Save changes.
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error updating Poshmark listing: {e}")
            return False

    async def get_messages(self) -> List[Dict]:
        """Get Poshmark messages"""
        try:
            agent = await self._create_agent(
                task="""
                Go to Poshmark messages/inbox.
                Extract unread messages with sender, content, timestamp.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Poshmark messages: {e}")
            return []

    async def send_message(self, conversation_id: str, message: str) -> bool:
        """Send Poshmark message"""
        try:
            agent = await self._create_agent(
                task=f"""
                Open Poshmark conversation {conversation_id}.
                Send message: {message}
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error sending Poshmark message: {e}")
            return False

    async def get_offers(self) -> List[Dict]:
        """Get Poshmark offers"""
        try:
            agent = await self._create_agent(
                task="""
                Go to Poshmark offers section.
                Extract pending offers with amount, buyer, listing.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Poshmark offers: {e}")
            return []

    async def respond_to_offer(
        self,
        offer_id: str,
        action: str,
        counter_price: Optional[float] = None,
    ) -> bool:
        """Respond to Poshmark offer"""
        try:
            action_text = f"counter at ${counter_price}" if action == "counter" else action

            agent = await self._create_agent(
                task=f"""
                Find Poshmark offer {offer_id}.
                {action_text.capitalize()}.
                Confirm action.
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error responding to Poshmark offer: {e}")
            return False

    async def search_sold_listings(self, query: str, max_results: int = 20) -> List[Dict]:
        """Search Poshmark sold listings"""
        try:
            agent = await self._create_agent(
                task=f"""
                Search Poshmark for: {query}
                Filter by sold items.
                Extract up to {max_results} sold listings.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error searching Poshmark sold listings: {e}")
            return []

    async def get_my_listings(self) -> List[Dict]:
        """Get my Poshmark listings"""
        try:
            agent = await self._create_agent(
                task="""
                Go to my Poshmark closet.
                Extract all active listings.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Poshmark listings: {e}")
            return []

    async def search_listings(
        self,
        query: str,
        filters: Optional[Dict] = None,
        max_results: int = 20,
    ) -> List[Dict]:
        """Search Poshmark listings"""
        try:
            filter_text = ""
            if filters:
                filter_text = "Filters:\n" + '\n'.join(f"- {k}: {v}" for k, v in filters.items())

            agent = await self._create_agent(
                task=f"""
                Search Poshmark for: {query}
                {filter_text}
                Extract up to {max_results} listings.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error searching Poshmark listings: {e}")
            return []

    def _extract_listing_id(self, url: str) -> Optional[str]:
        """Extract Poshmark listing ID from URL"""
        if not url:
            return None
        match = re.search(r'/listing/([a-f0-9]+)', url)
        return match.group(1) if match else None

    def _extract_url_from_result(self, result: any) -> Optional[str]:
        """Extract URL from result"""
        if isinstance(result, dict) and 'url' in result:
            return result['url']
        elif isinstance(result, str):
            match = re.search(r'https?://poshmark\.com/\S+', result)
            return match.group(0) if match else None
        return None
