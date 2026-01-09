import logging
import re
from typing import List, Dict, Optional
from .base_platform import BasePlatform

logger = logging.getLogger(__name__)


class MercariPlatform(BasePlatform):
    """Mercari platform integration"""

    BASE_URL = "https://www.mercari.com"

    async def login(self) -> bool:
        """Log into Mercari"""
        try:
            logger.info("Logging into Mercari")

            agent = await self._create_agent(
                task=f"""
                Go to {self.BASE_URL}.
                Click "Sign in" or "Log in".
                Enter email: <secret>username</secret>
                Enter password: <secret>password</secret>
                Complete login.
                Verify login success.
                """
            )

            agent.sensitive_data = {
                'username': self.config.username,
                'password': self.config.password,
            }

            history = await agent.run()
            result = history.final_result()

            return "success" in str(result).lower()

        except Exception as e:
            logger.error(f"Error logging into Mercari: {e}")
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
        """Create Mercari listing"""
        try:
            logger.info(f"Creating Mercari listing: {title}")

            photo_list = '\n'.join(f"- {photo}" for photo in photos)

            agent = await self._create_agent(
                task=f"""
                Go to Mercari and create a new listing.

                Fill in:
                - Title: {title}
                - Category: {category or 'Choose appropriate category'}
                - Condition: {condition or 'Good'}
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
                'platform': 'mercari',
            }

        except Exception as e:
            logger.error(f"Error creating Mercari listing: {e}")
            return {'success': False, 'error': str(e)}

    async def delete_listing(self, listing_id: str) -> bool:
        """Delete Mercari listing"""
        try:
            agent = await self._create_agent(
                task=f"""
                Go to Mercari profile/listings.
                Find listing {listing_id}.
                Delete or delist the item.
                Confirm deletion.
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error deleting Mercari listing: {e}")
            return False

    async def update_listing(self, listing_id: str, updates: Dict) -> bool:
        """Update Mercari listing"""
        try:
            update_details = '\n'.join(f"- {k}: {v}" for k, v in updates.items())

            agent = await self._create_agent(
                task=f"""
                Go to Mercari and find listing {listing_id}.
                Edit the listing with these updates:
                {update_details}
                Save changes.
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error updating Mercari listing: {e}")
            return False

    async def get_messages(self) -> List[Dict]:
        """Get Mercari messages"""
        try:
            agent = await self._create_agent(
                task="""
                Go to Mercari messages/inbox.
                Extract all unread messages with sender, content, and timestamp.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Mercari messages: {e}")
            return []

    async def send_message(self, conversation_id: str, message: str) -> bool:
        """Send Mercari message"""
        try:
            agent = await self._create_agent(
                task=f"""
                Open Mercari conversation {conversation_id}.
                Send message: {message}
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error sending Mercari message: {e}")
            return False

    async def get_offers(self) -> List[Dict]:
        """Get Mercari offers"""
        try:
            agent = await self._create_agent(
                task="""
                Go to Mercari offers section.
                Extract all pending offers with amount, buyer, and listing info.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Mercari offers: {e}")
            return []

    async def respond_to_offer(
        self,
        offer_id: str,
        action: str,
        counter_price: Optional[float] = None,
    ) -> bool:
        """Respond to Mercari offer"""
        try:
            action_text = f"counter offer at ${counter_price}" if action == "counter" else action

            agent = await self._create_agent(
                task=f"""
                Find Mercari offer {offer_id}.
                {action_text.capitalize()} the offer.
                Confirm action.
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error responding to Mercari offer: {e}")
            return False

    async def search_sold_listings(self, query: str, max_results: int = 20) -> List[Dict]:
        """Search Mercari sold listings"""
        try:
            agent = await self._create_agent(
                task=f"""
                Search Mercari for: {query}
                Filter by sold items.
                Extract up to {max_results} sold listings with price, date, condition, URL.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error searching Mercari sold listings: {e}")
            return []

    async def get_my_listings(self) -> List[Dict]:
        """Get my Mercari listings"""
        try:
            agent = await self._create_agent(
                task="""
                Go to my Mercari listings.
                Extract all active listings with title, price, views, likes, URL.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Mercari listings: {e}")
            return []

    async def search_listings(
        self,
        query: str,
        filters: Optional[Dict] = None,
        max_results: int = 20,
    ) -> List[Dict]:
        """Search Mercari listings"""
        try:
            filter_text = ""
            if filters:
                filter_text = "Filters:\n" + '\n'.join(f"- {k}: {v}" for k, v in filters.items())

            agent = await self._create_agent(
                task=f"""
                Search Mercari for: {query}
                {filter_text}
                Extract up to {max_results} listings with details.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error searching Mercari listings: {e}")
            return []

    def _extract_listing_id(self, url: str) -> Optional[str]:
        """Extract Mercari listing ID from URL"""
        if not url:
            return None
        match = re.search(r'/m(\d+)', url)
        return match.group(1) if match else None

    def _extract_url_from_result(self, result: any) -> Optional[str]:
        """Extract URL from result"""
        if isinstance(result, dict) and 'url' in result:
            return result['url']
        elif isinstance(result, str):
            match = re.search(r'https?://(?:www\.)?mercari\.com/\S+', result)
            return match.group(0) if match else None
        return None
