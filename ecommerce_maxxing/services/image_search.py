import logging
from typing import List, Dict, Optional
from pathlib import Path
import base64
from langchain_openai import ChatOpenAI
from browser_use import Agent, Browser

logger = logging.getLogger(__name__)


class ImageSearchService:
    """Service for reverse image search to identify products"""

    def __init__(self, llm: Optional[ChatOpenAI] = None, browser: Optional[Browser] = None):
        """
        Initialize the image search service

        Args:
            llm: Language model for the agent
            browser: Browser instance (optional, will create if not provided)
        """
        self.llm = llm or ChatOpenAI(model="gpt-4o")
        self.browser = browser

    async def search_google_images(
        self,
        image_path: str,
        max_results: int = 10,
    ) -> List[Dict]:
        """
        Perform reverse image search on Google Images

        Args:
            image_path: Path to the image file
            max_results: Maximum number of results to return

        Returns:
            List of search results with URLs, titles, and sources
        """
        try:
            logger.info(f"Performing reverse image search for {image_path}")

            # Create agent for Google Image search
            agent = Agent(
                task=f"""
                Go to Google Images (images.google.com).
                Click on the camera icon to search by image.
                Upload the image from the local system.
                Wait for results to load.
                Extract the top {max_results} results including:
                - Product title/description
                - Source URL
                - Price if visible
                - Platform/website name

                Return the results in a structured format.
                """,
                llm=self.llm,
                browser=self.browser,
            )

            history = await agent.run()
            results = history.final_result()

            logger.info(f"Found {len(results)} results from Google Images")
            return self._parse_search_results(results)

        except Exception as e:
            logger.error(f"Error performing Google image search: {e}")
            return []

    async def search_tineye(
        self,
        image_path: str,
        max_results: int = 10,
    ) -> List[Dict]:
        """
        Perform reverse image search on TinEye

        Args:
            image_path: Path to the image file
            max_results: Maximum number of results

        Returns:
            List of search results
        """
        try:
            logger.info(f"Performing TinEye search for {image_path}")

            agent = Agent(
                task=f"""
                Go to TinEye (tineye.com).
                Upload the image using the upload button.
                Wait for results to load.
                Extract the top {max_results} matches including:
                - Source URL
                - Image size
                - Website domain
                - Date found

                Return the results in a structured format.
                """,
                llm=self.llm,
                browser=self.browser,
            )

            history = await agent.run()
            results = history.final_result()

            logger.info(f"Found {len(results)} results from TinEye")
            return self._parse_search_results(results)

        except Exception as e:
            logger.error(f"Error performing TinEye search: {e}")
            return []

    async def search_ebay_image(
        self,
        image_path: str,
        category: Optional[str] = None,
    ) -> List[Dict]:
        """
        Search for similar items on eBay using image search

        Args:
            image_path: Path to the image file
            category: Optional category to narrow search

        Returns:
            List of matching eBay listings
        """
        try:
            logger.info(f"Searching eBay by image: {image_path}")

            category_filter = f"in category {category}" if category else ""

            agent = Agent(
                task=f"""
                Go to eBay.com.
                Use eBay's image search feature (look for "Search by image" or camera icon).
                Upload the image.
                {category_filter}
                Wait for results to load.
                Extract sold listings (filter by "Sold items" if available).
                For each sold listing, extract:
                - Title
                - Sold price
                - Sold date
                - Condition
                - Shipping cost
                - Item URL
                - Number of bids

                Focus on the top 20 most relevant sold listings.
                Return the results in a structured format.
                """,
                llm=self.llm,
                browser=self.browser,
            )

            history = await agent.run()
            results = history.final_result()

            logger.info(f"Found {len(results)} results from eBay")
            return self._parse_ebay_results(results)

        except Exception as e:
            logger.error(f"Error searching eBay by image: {e}")
            return []

    async def search_multiple_platforms(
        self,
        image_path: str,
    ) -> Dict[str, List[Dict]]:
        """
        Search across multiple platforms for the same image

        Args:
            image_path: Path to the image file

        Returns:
            Dictionary mapping platform names to results
        """
        results = {
            'google': [],
            'tineye': [],
            'ebay': [],
        }

        try:
            # Run searches in parallel would be ideal, but for now sequential
            results['google'] = await self.search_google_images(image_path)
            results['ebay'] = await self.search_ebay_image(image_path)
            # TinEye can be optional as it's mainly for tracking image usage
            # results['tineye'] = await self.search_tineye(image_path)

        except Exception as e:
            logger.error(f"Error in multi-platform search: {e}")

        return results

    def _parse_search_results(self, results: any) -> List[Dict]:
        """Parse and structure search results"""
        # This would parse the results from the agent
        # For now, return as-is if already structured
        if isinstance(results, list):
            return results
        elif isinstance(results, str):
            # Try to extract structured data from text
            return [{'raw_result': results}]
        return []

    def _parse_ebay_results(self, results: any) -> List[Dict]:
        """Parse eBay-specific results"""
        parsed = self._parse_search_results(results)

        # Ensure eBay-specific fields are present
        for result in parsed:
            result['platform'] = 'ebay'
            if 'price' not in result and 'sold_price' in result:
                result['price'] = result['sold_price']

        return parsed

    async def identify_product_from_image(
        self,
        image_path: str,
        ocr_text: Optional[List[str]] = None,
    ) -> Dict:
        """
        Comprehensive product identification from image

        Combines reverse image search with OCR text to identify product

        Args:
            image_path: Path to the image file
            ocr_text: Optional pre-extracted OCR text

        Returns:
            Dictionary with product identification info
        """
        try:
            # Search multiple platforms
            search_results = await self.search_multiple_platforms(image_path)

            # Combine all results
            all_matches = []
            for platform, results in search_results.items():
                all_matches.extend(results)

            # Analyze matches to determine most likely product
            identification = self._analyze_matches(all_matches, ocr_text)

            logger.info(f"Product identification: {identification}")
            return identification

        except Exception as e:
            logger.error(f"Error identifying product: {e}")
            return {
                'identified': False,
                'confidence': 0.0,
                'error': str(e),
            }

    def _analyze_matches(
        self,
        matches: List[Dict],
        ocr_text: Optional[List[str]],
    ) -> Dict:
        """
        Analyze search matches to identify the product

        Args:
            matches: List of search result matches
            ocr_text: OCR text from image

        Returns:
            Product identification info
        """
        if not matches:
            return {
                'identified': False,
                'confidence': 0.0,
                'reason': 'No matches found',
            }

        # Group by similar titles/products
        product_groups = self._group_similar_products(matches)

        # Find most common product
        if product_groups:
            best_match = max(product_groups.items(), key=lambda x: len(x[1]))
            product_name, instances = best_match

            # Calculate confidence based on:
            # - Number of matches
            # - Consistency across platforms
            # - Overlap with OCR text
            confidence = min(len(instances) / 10.0, 1.0)

            if ocr_text:
                # Boost confidence if OCR text matches
                ocr_lower = ' '.join(ocr_text).lower()
                if product_name.lower() in ocr_lower:
                    confidence = min(confidence + 0.2, 1.0)

            return {
                'identified': True,
                'product_name': product_name,
                'confidence': confidence,
                'match_count': len(instances),
                'matches': instances[:5],  # Top 5 matches
                'platforms': list(set(m.get('platform', 'unknown') for m in instances)),
            }

        return {
            'identified': False,
            'confidence': 0.0,
            'reason': 'Could not identify consistent product',
        }

    def _group_similar_products(self, matches: List[Dict]) -> Dict[str, List[Dict]]:
        """Group similar products together"""
        groups = {}

        for match in matches:
            # Extract product name (simplified)
            title = match.get('title', match.get('product_name', ''))

            if not title:
                continue

            # Normalize title
            normalized = title.lower().strip()

            # Find similar group or create new one
            found_group = False
            for group_name in groups:
                if self._titles_similar(normalized, group_name):
                    groups[group_name].append(match)
                    found_group = True
                    break

            if not found_group:
                groups[normalized] = [match]

        return groups

    def _titles_similar(self, title1: str, title2: str) -> bool:
        """Check if two titles refer to the same product"""
        # Simple similarity check - could be improved with fuzzy matching
        words1 = set(title1.split())
        words2 = set(title2.split())

        if len(words1) == 0 or len(words2) == 0:
            return False

        # Calculate Jaccard similarity
        intersection = len(words1 & words2)
        union = len(words1 | words2)

        similarity = intersection / union if union > 0 else 0

        return similarity > 0.5
