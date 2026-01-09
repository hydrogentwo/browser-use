import logging
import re
from typing import List, Dict, Optional
from .base_platform import BasePlatform

logger = logging.getLogger(__name__)


class EBayPlatform(BasePlatform):
    """eBay platform integration"""

    async def login(self) -> bool:
        """Log into eBay"""
        try:
            logger.info("Logging into eBay")

            agent = await self._create_agent(
                task=f"""
                Go to ebay.com.
                Click on "Sign in" link.
                Enter username: <secret>username</secret>
                Enter password: <secret>password</secret>
                Click sign in button.
                Verify login was successful (check for user profile/account link).
                """
            )

            agent.sensitive_data = {
                'username': self.config.username,
                'password': self.config.password,
            }

            history = await agent.run()
            result = history.final_result()

            logger.info("eBay login completed")
            return "success" in str(result).lower()

        except Exception as e:
            logger.error(f"Error logging into eBay: {e}")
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
        """Create a new eBay listing"""
        try:
            logger.info(f"Creating eBay listing: {title}")

            # Prepare photo paths
            photo_list = '\n'.join(f"- {photo}" for photo in photos)

            agent = await self._create_agent(
                task=f"""
                Create a new listing on eBay.

                1. Go to ebay.com
                2. Click "Sell" button
                3. Choose "Create listing" or "List an item"

                Fill out the listing form:
                - Title: {title}
                - Category: {category if category else 'Auto-detect or choose relevant'}
                - Condition: {condition if condition else 'Used'}
                - Description: {description}
                - Price: ${price}
                - Photos: Upload these files:
                {photo_list}

                Additional details:
                {additional_fields if additional_fields else 'Use defaults'}

                Complete the listing and submit.

                Return the listing URL and listing ID.
                """
            )

            history = await agent.run()
            result = history.final_result()

            # Extract listing URL and ID from result
            listing_url = self._extract_url_from_result(result)
            listing_id = self._extract_listing_id(listing_url) if listing_url else None

            logger.info(f"Created eBay listing: {listing_id}")

            return {
                'success': True,
                'listing_id': listing_id,
                'url': listing_url,
                'platform': 'ebay',
            }

        except Exception as e:
            logger.error(f"Error creating eBay listing: {e}")
            return {
                'success': False,
                'error': str(e),
            }

    async def delete_listing(self, listing_id: str) -> bool:
        """Delete/end an eBay listing"""
        try:
            logger.info(f"Delisting eBay item: {listing_id}")

            agent = await self._create_agent(
                task=f"""
                Go to eBay seller dashboard/active listings.
                Find listing with ID: {listing_id}
                Click "End listing" or "Delete listing"
                Confirm the action.
                Verify the listing was ended successfully.
                """
            )

            history = await agent.run()
            result = history.final_result()

            return "success" in str(result).lower()

        except Exception as e:
            logger.error(f"Error delisting eBay item: {e}")
            return False

    async def update_listing(self, listing_id: str, updates: Dict) -> bool:
        """Update an eBay listing"""
        try:
            logger.info(f"Updating eBay listing: {listing_id}")

            update_details = '\n'.join(
                f"- {key}: {value}" for key, value in updates.items()
            )

            agent = await self._create_agent(
                task=f"""
                Go to eBay seller dashboard.
                Find listing with ID: {listing_id}
                Click "Edit listing" or "Revise listing"

                Update these fields:
                {update_details}

                Save changes.
                Verify update was successful.
                """
            )

            history = await agent.run()
            result = history.final_result()

            return "success" in str(result).lower()

        except Exception as e:
            logger.error(f"Error updating eBay listing: {e}")
            return False

    async def get_messages(self) -> List[Dict]:
        """Get eBay messages"""
        try:
            logger.info("Fetching eBay messages")

            agent = await self._create_agent(
                task="""
                Go to eBay messages/inbox.
                Extract all unread messages including:
                - Sender username
                - Message content
                - Related listing title/ID
                - Timestamp
                - Message ID

                Return structured list of messages.
                """
            )

            history = await agent.run()
            messages = history.final_result()

            return messages if isinstance(messages, list) else []

        except Exception as e:
            logger.error(f"Error fetching eBay messages: {e}")
            return []

    async def send_message(self, conversation_id: str, message: str) -> bool:
        """Send message on eBay"""
        try:
            logger.info(f"Sending eBay message to conversation: {conversation_id}")

            agent = await self._create_agent(
                task=f"""
                Go to eBay messages.
                Open conversation with ID: {conversation_id}
                Type message: {message}
                Send message.
                Verify message was sent.
                """
            )

            history = await agent.run()
            result = history.final_result()

            return "success" in str(result).lower()

        except Exception as e:
            logger.error(f"Error sending eBay message: {e}")
            return False

    async def get_offers(self) -> List[Dict]:
        """Get pending offers on eBay"""
        try:
            logger.info("Fetching eBay offers")

            agent = await self._create_agent(
                task="""
                Go to eBay seller dashboard.
                Navigate to "Offers" or "Best Offers" section.
                Extract all pending offers including:
                - Offer ID
                - Buyer username
                - Offer amount
                - Listing title/ID
                - Expiration time
                - Any buyer message

                Return structured list of offers.
                """
            )

            history = await agent.run()
            offers = history.final_result()

            return offers if isinstance(offers, list) else []

        except Exception as e:
            logger.error(f"Error fetching eBay offers: {e}")
            return []

    async def respond_to_offer(
        self,
        offer_id: str,
        action: str,
        counter_price: Optional[float] = None,
    ) -> bool:
        """Respond to an eBay offer"""
        try:
            logger.info(f"Responding to eBay offer {offer_id}: {action}")

            if action == "counter" and counter_price:
                action_detail = f"Make counter offer of ${counter_price}"
            elif action == "accept":
                action_detail = "Accept the offer"
            elif action == "decline":
                action_detail = "Decline the offer"
            else:
                raise ValueError(f"Invalid action: {action}")

            agent = await self._create_agent(
                task=f"""
                Go to eBay offers section.
                Find offer with ID: {offer_id}
                {action_detail}
                Confirm the action.
                Verify it was successful.
                """
            )

            history = await agent.run()
            result = history.final_result()

            return "success" in str(result).lower()

        except Exception as e:
            logger.error(f"Error responding to eBay offer: {e}")
            return False

    async def search_sold_listings(
        self,
        query: str,
        max_results: int = 20,
    ) -> List[Dict]:
        """Search eBay sold listings"""
        try:
            logger.info(f"Searching eBay sold listings: {query}")

            agent = await self._create_agent(
                task=f"""
                Go to eBay.com.
                Search for: {query}
                Apply filter: "Sold listings" or "Completed items"
                Sort by "Recently sold" or "End date: recent first"

                Extract up to {max_results} sold listings with:
                - Title
                - Sold price
                - Sold date
                - Condition
                - Shipping cost
                - Number of bids
                - Listing URL

                Return structured list of results.
                """
            )

            history = await agent.run()
            listings = history.final_result()

            return listings if isinstance(listings, list) else []

        except Exception as e:
            logger.error(f"Error searching eBay sold listings: {e}")
            return []

    async def get_my_listings(self) -> List[Dict]:
        """Get user's active eBay listings"""
        try:
            logger.info("Fetching my eBay listings")

            agent = await self._create_agent(
                task="""
                Go to eBay seller dashboard.
                Navigate to "Active listings" section.

                Extract all active listings with:
                - Listing ID
                - Title
                - Price
                - Quantity
                - Views count
                - Watchers count
                - Listing URL
                - Time remaining

                Return structured list of listings.
                """
            )

            history = await agent.run()
            listings = history.final_result()

            return listings if isinstance(listings, list) else []

        except Exception as e:
            logger.error(f"Error fetching eBay listings: {e}")
            return []

    async def search_listings(
        self,
        query: str,
        filters: Optional[Dict] = None,
        max_results: int = 20,
    ) -> List[Dict]:
        """Search active eBay listings"""
        try:
            logger.info(f"Searching eBay listings: {query}")

            filter_text = ""
            if filters:
                filter_text = "Apply these filters:\n"
                for key, value in filters.items():
                    filter_text += f"- {key}: {value}\n"

            agent = await self._create_agent(
                task=f"""
                Go to eBay.com.
                Search for: {query}
                {filter_text}

                Extract up to {max_results} listings with:
                - Listing ID
                - Title
                - Price
                - Condition
                - Seller username
                - Seller rating
                - Number of sales
                - Shipping cost
                - Listing URL
                - Number of watchers (if visible)

                Return structured list of results.
                """
            )

            history = await agent.run()
            listings = history.final_result()

            return listings if isinstance(listings, list) else []

        except Exception as e:
            logger.error(f"Error searching eBay listings: {e}")
            return []

    def _extract_listing_id(self, url: str) -> Optional[str]:
        """Extract eBay listing ID from URL"""
        if not url:
            return None

        # eBay URLs typically have /itm/... or contain ?item=...
        patterns = [
            r'/itm/(\d+)',
            r'item=(\d+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)

        return None

    def _extract_url_from_result(self, result: any) -> Optional[str]:
        """Extract URL from agent result"""
        if isinstance(result, dict) and 'url' in result:
            return result['url']
        elif isinstance(result, str):
            # Try to find eBay URL in string
            url_pattern = r'https?://(?:www\.)?ebay\.com/itm/[\w-]+'
            match = re.search(url_pattern, result)
            if match:
                return match.group(0)

        return None
