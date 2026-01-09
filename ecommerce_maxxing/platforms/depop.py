import logging
import re
from typing import List, Dict, Optional
from .base_platform import BasePlatform

logger = logging.getLogger(__name__)


class DepopPlatform(BasePlatform):
    """Depop platform integration"""

    BASE_URL = "https://www.depop.com"

    async def login(self) -> bool:
        """Log into Depop"""
        try:
            logger.info("Logging into Depop")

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
            logger.error(f"Error logging into Depop: {e}")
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
        """Create Depop listing"""
        try:
            logger.info(f"Creating Depop listing: {title}")

            photo_list = '\n'.join(f"- {photo}" for photo in photos)

            agent = await self._create_agent(
                task=f"""
                Go to Depop and create a new listing (click + or "Sell" button).

                Fill in:
                - Upload photos:
                {photo_list}
                - Title: {title}
                - Description: {description}
                - Category: {category or 'Choose appropriate'}
                - Condition: {condition or 'Good'}
                - Price: ${price}

                Complete and post the item.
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
                'platform': 'depop',
            }

        except Exception as e:
            logger.error(f"Error creating Depop listing: {e}")
            return {'success': False, 'error': str(e)}

    async def delete_listing(self, listing_id: str) -> bool:
        """Delete Depop listing"""
        try:
            agent = await self._create_agent(
                task=f"""
                Go to Depop profile/shop.
                Find listing {listing_id}.
                Delete the listing.
                Confirm deletion.
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error deleting Depop listing: {e}")
            return False

    async def update_listing(self, listing_id: str, updates: Dict) -> bool:
        """Update Depop listing"""
        try:
            update_details = '\n'.join(f"- {k}: {v}" for k, v in updates.items())

            agent = await self._create_agent(
                task=f"""
                Go to Depop and find listing {listing_id}.
                Edit the listing:
                {update_details}
                Save changes.
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error updating Depop listing: {e}")
            return False

    async def get_messages(self) -> List[Dict]:
        """Get Depop messages"""
        try:
            agent = await self._create_agent(
                task="""
                Go to Depop messages.
                Extract unread messages with sender, content, timestamp.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Depop messages: {e}")
            return []

    async def send_message(self, conversation_id: str, message: str) -> bool:
        """Send Depop message"""
        try:
            agent = await self._create_agent(
                task=f"""
                Open Depop conversation {conversation_id}.
                Send message: {message}
                """
            )

            history = await agent.run()
            return "success" in str(history.final_result()).lower()

        except Exception as e:
            logger.error(f"Error sending Depop message: {e}")
            return False

    async def get_offers(self) -> List[Dict]:
        """Get Depop offers"""
        try:
            # Depop may not have formal offers system like eBay
            # Messages might contain offer negotiations
            agent = await self._create_agent(
                task="""
                Go to Depop messages.
                Look for messages containing price offers.
                Extract and return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Depop offers: {e}")
            return []

    async def respond_to_offer(
        self,
        offer_id: str,
        action: str,
        counter_price: Optional[float] = None,
    ) -> bool:
        """Respond to Depop offer"""
        # Depop doesn't have formal offer system, so respond via message
        try:
            if action == "accept":
                message = "Offer accepted! Ready to complete the purchase?"
            elif action == "decline":
                message = "Thank you for your interest, but I can't accept that offer."
            elif action == "counter" and counter_price:
                message = f"I can do ${counter_price}. Let me know if that works!"
            else:
                return False

            return await self.send_message(offer_id, message)

        except Exception as e:
            logger.error(f"Error responding to Depop offer: {e}")
            return False

    async def search_sold_listings(self, query: str, max_results: int = 20) -> List[Dict]:
        """Search Depop sold listings"""
        try:
            agent = await self._create_agent(
                task=f"""
                Search Depop for: {query}
                Filter by sold items (if available).
                Extract up to {max_results} sold listings.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error searching Depop sold listings: {e}")
            return []

    async def get_my_listings(self) -> List[Dict]:
        """Get my Depop listings"""
        try:
            agent = await self._create_agent(
                task="""
                Go to my Depop shop/profile.
                Extract all active listings.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error fetching Depop listings: {e}")
            return []

    async def search_listings(
        self,
        query: str,
        filters: Optional[Dict] = None,
        max_results: int = 20,
    ) -> List[Dict]:
        """Search Depop listings"""
        try:
            filter_text = ""
            if filters:
                filter_text = "Filters:\n" + '\n'.join(f"- {k}: {v}" for k, v in filters.items())

            agent = await self._create_agent(
                task=f"""
                Search Depop for: {query}
                {filter_text}
                Extract up to {max_results} listings.
                Return as structured list.
                """
            )

            history = await agent.run()
            return history.final_result() if isinstance(history.final_result(), list) else []

        except Exception as e:
            logger.error(f"Error searching Depop listings: {e}")
            return []

    def _extract_listing_id(self, url: str) -> Optional[str]:
        """Extract Depop listing ID from URL"""
        if not url:
            return None
        match = re.search(r'/products/([a-zA-Z0-9_-]+)', url)
        return match.group(1) if match else None

    def _extract_url_from_result(self, result: any) -> Optional[str]:
        """Extract URL from result"""
        if isinstance(result, dict) and 'url' in result:
            return result['url']
        elif isinstance(result, str):
            match = re.search(r'https?://(?:www\.)?depop\.com/\S+', result)
            return match.group(0) if match else None
        return None
