#!/usr/bin/env python3
"""
E-commerce Maxxing - AI-Powered E-commerce Listing Optimizer

Main application entry point
"""

import asyncio
import logging
import os
from pathlib import Path
from typing import List, Optional

from langchain_openai import ChatOpenAI
from browser_use import Browser

from .services import (
    BackgroundRemovalService,
    PhotoOptimizerService,
    OCRService,
    ImageSearchService,
    PricingEngine,
    CreditSystem,
    TrainingDataManager,
)
from .platforms import get_platform, PlatformConfig
from .database import Database
from .models import Product, ProductPhoto, Listing, ListingStatus, Platform

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class EcommerceMaxxingApp:
    """Main application class"""

    def __init__(
        self,
        user_id: str = "default_user",
        headless: bool = False,
    ):
        """
        Initialize the application

        Args:
            user_id: User identifier
            headless: Run browser in headless mode
        """
        self.user_id = user_id
        self.headless = headless

        # Initialize services
        self.bg_remover = BackgroundRemovalService()
        self.photo_optimizer = PhotoOptimizerService()
        self.ocr_service = OCRService()
        self.pricing_engine = PricingEngine()
        self.credit_system = CreditSystem()
        self.training_manager = TrainingDataManager()

        # Initialize database
        self.db = Database()

        # LLM for agents
        self.llm = ChatOpenAI(model="gpt-4o")

        # Browser (shared across platforms)
        self.browser = None

        # Platforms
        self.platforms = {}

        logger.info("E-commerce Maxxing App initialized")

    async def _get_browser(self) -> Browser:
        """Get or create browser instance"""
        if self.browser is None:
            self.browser = Browser()
        return self.browser

    async def process_product_photos(
        self,
        product_id: str,
        photo_paths: List[str],
    ) -> dict:
        """
        Process product photos: remove backgrounds and optimize order

        Args:
            product_id: Product ID
            photo_paths: List of photo file paths

        Returns:
            Processing results
        """
        logger.info(f"Processing photos for product {product_id}")

        results = {
            'product_id': product_id,
            'original_photos': photo_paths,
            'processed_photos': [],
            'optimized_order': [],
        }

        try:
            # Remove backgrounds
            logger.info("Removing backgrounds...")
            processed_paths = await self.bg_remover.batch_remove_backgrounds(
                photo_paths,
                add_white_background=True,
            )
            results['processed_photos'] = processed_paths

            # Optimize photo order
            logger.info("Optimizing photo order...")
            optimized_order, scores = await self.photo_optimizer.optimize_photo_order(
                processed_paths,
            )
            results['optimized_order'] = optimized_order
            results['order_scores'] = scores

            # Update product in database
            self.db.update_product(product_id, {
                'photos': [
                    {
                        'original_path': orig,
                        'processed_path': proc,
                        'optimal_order': i,
                        'order_score': score,
                    }
                    for i, (orig, proc, score) in enumerate(
                        zip(photo_paths, processed_paths, scores)
                    )
                ]
            })

            logger.info("Photo processing complete")
            return results

        except Exception as e:
            logger.error(f"Error processing photos: {e}")
            results['error'] = str(e)
            return results

    async def identify_product(
        self,
        product_id: str,
        photo_paths: List[str],
    ) -> dict:
        """
        Identify product using OCR and reverse image search

        Args:
            product_id: Product ID
            photo_paths: List of photo paths

        Returns:
            Identification results
        """
        logger.info(f"Identifying product {product_id}")

        try:
            # Extract text from photos
            logger.info("Extracting text with OCR...")
            ocr_results = await self.ocr_service.extract_product_identifiers(
                photo_paths
            )

            # Initialize image search service
            browser = await self._get_browser()
            image_search = ImageSearchService(llm=self.llm, browser=browser)

            # Perform reverse image search
            logger.info("Performing reverse image search...")
            identification = await image_search.identify_product_from_image(
                photo_paths[0],  # Use first photo
                ocr_text=ocr_results.get('all_text', []),
            )

            # Update product in database
            self.db.update_product(product_id, {
                'ocr_text': ocr_results.get('all_text', []),
                'identified_brand': ocr_results.get('brands', [None])[0],
                'identified_model': ocr_results.get('model_numbers', [None])[0],
                'reverse_search_matches': identification.get('matches', []),
            })

            logger.info(f"Product identification complete: {identification}")
            return {
                'product_id': product_id,
                'ocr_results': ocr_results,
                'identification': identification,
            }

        except Exception as e:
            logger.error(f"Error identifying product: {e}")
            return {
                'product_id': product_id,
                'error': str(e),
            }

    async def get_pricing_recommendation(
        self,
        product_id: str,
        platform: str = "ebay",
    ) -> dict:
        """
        Get pricing recommendation for a product

        Args:
            product_id: Product ID
            platform: Target platform

        Returns:
            Pricing recommendation
        """
        logger.info(f"Getting pricing recommendation for {product_id}")

        try:
            product = self.db.get_product(product_id)
            if not product:
                return {'error': 'Product not found'}

            # Get product name
            product_name = product.get('identified_model') or product.get('user_title', 'unknown')

            # Search sold listings
            browser = await self._get_browser()
            platform_config = PlatformConfig(headless=self.headless)
            platform_instance = get_platform(platform, platform_config)
            platform_instance.llm = self.llm
            platform_instance.browser = browser

            logger.info(f"Searching sold listings on {platform}...")
            sold_listings = await platform_instance.search_sold_listings(
                query=product_name,
                max_results=30,
            )

            # Analyze pricing
            condition = product.get('condition', 'good')
            pricing_analysis = await self.pricing_engine.analyze_comparable_listings(
                product_name=product_name,
                condition=condition,
                platform=platform,
                sold_listings=sold_listings,
            )

            # Update product
            if pricing_analysis['success']:
                self.db.update_product(product_id, {
                    'suggested_price': pricing_analysis['suggested_price'],
                    'comparable_listings': pricing_analysis.get('comparables', []),
                    'price_confidence': pricing_analysis.get('confidence', 0.0),
                })

            logger.info(f"Pricing analysis complete: ${pricing_analysis.get('suggested_price')}")
            return pricing_analysis

        except Exception as e:
            logger.error(f"Error getting pricing recommendation: {e}")
            return {'error': str(e)}

    async def create_listing_on_platform(
        self,
        product_id: str,
        platform_name: str,
        platform_credentials: dict,
    ) -> dict:
        """
        Create a listing on a specific platform

        Args:
            product_id: Product ID
            platform_name: Platform name (ebay, mercari, etc.)
            platform_credentials: Platform login credentials

        Returns:
            Listing result
        """
        logger.info(f"Creating listing for {product_id} on {platform_name}")

        try:
            product = self.db.get_product(product_id)
            if not product:
                return {'error': 'Product not found'}

            # Get platform instance
            platform_config = PlatformConfig(
                username=platform_credentials.get('username'),
                password=platform_credentials.get('password'),
                headless=self.headless,
            )

            browser = await self._get_browser()
            platform = get_platform(platform_name, platform_config)
            platform.llm = self.llm
            platform.browser = browser

            # Login to platform
            logger.info(f"Logging into {platform_name}...")
            login_success = await platform.login()
            if not login_success:
                return {'error': f'Failed to login to {platform_name}'}

            # Prepare listing data
            title = product.get('optimized_title') or product.get('user_title', 'Product')
            description = product.get('optimized_description') or product.get('user_description', '')
            price = product.get('user_price') or product.get('suggested_price', 0)

            # Get optimized photos
            photos = [p['processed_path'] for p in product.get('photos', [])]
            if not photos:
                photos = [p['original_path'] for p in product.get('photos', [])]

            # Create listing
            logger.info("Creating listing...")
            result = await platform.create_listing(
                title=title,
                description=description,
                price=price,
                photos=photos,
                condition=product.get('condition'),
            )

            if result['success']:
                # Save listing to database
                listing_id = self.db.add_listing({
                    'product_id': product_id,
                    'platform': platform_name,
                    'platform_listing_id': result['listing_id'],
                    'url': result['url'],
                    'title': title,
                    'description': description,
                    'price': price,
                    'photo_urls': photos,
                    'status': 'active',
                })

                logger.info(f"Listing created: {result['url']}")
                return {
                    'success': True,
                    'listing_id': listing_id,
                    'platform_listing_id': result['listing_id'],
                    'url': result['url'],
                }
            else:
                return result

        except Exception as e:
            logger.error(f"Error creating listing: {e}")
            return {'error': str(e)}

    async def monitor_platforms(self) -> dict:
        """
        Monitor all platforms for messages, offers, and sold items

        Returns:
            Monitoring results
        """
        logger.info("Monitoring platforms...")

        results = {
            'messages': [],
            'offers': [],
            'sold_items': [],
        }

        try:
            # Get all active listings
            active_listings = self.db.get_active_listings()

            # Group by platform
            platforms_to_check = {}
            for listing in active_listings:
                platform_name = listing['platform']
                if platform_name not in platforms_to_check:
                    platforms_to_check[platform_name] = []
                platforms_to_check[platform_name].append(listing)

            # Check each platform
            for platform_name, listings in platforms_to_check.items():
                logger.info(f"Checking {platform_name}...")

                # Get platform instance (would need credentials)
                # For now, skip if credentials not available
                # In practice, load from config

                # TODO: Check for messages, offers, sold items

            return results

        except Exception as e:
            logger.error(f"Error monitoring platforms: {e}")
            return {'error': str(e)}

    async def close(self):
        """Clean up resources"""
        if self.browser:
            await self.browser.close()


async def main():
    """Main entry point"""
    import argparse

    parser = argparse.ArgumentParser(
        description="E-commerce Maxxing - AI-Powered Listing Optimizer"
    )
    parser.add_argument('command', choices=[
        'process-photos',
        'identify',
        'price',
        'list',
        'monitor',
    ], help='Command to run')
    parser.add_argument('--product-id', help='Product ID')
    parser.add_argument('--photos', nargs='+', help='Photo paths')
    parser.add_argument('--platform', default='ebay', help='Platform name')
    parser.add_argument('--headless', action='store_true', help='Run in headless mode')

    args = parser.parse_args()

    app = EcommerceMaxxingApp(headless=args.headless)

    try:
        if args.command == 'process-photos':
            if not args.product_id or not args.photos:
                print("Error: --product-id and --photos required")
                return

            result = await app.process_product_photos(args.product_id, args.photos)
            print(f"Results: {result}")

        elif args.command == 'identify':
            if not args.product_id or not args.photos:
                print("Error: --product-id and --photos required")
                return

            result = await app.identify_product(args.product_id, args.photos)
            print(f"Results: {result}")

        elif args.command == 'price':
            if not args.product_id:
                print("Error: --product-id required")
                return

            result = await app.get_pricing_recommendation(
                args.product_id,
                args.platform,
            )
            print(f"Pricing: {result}")

        elif args.command == 'list':
            if not args.product_id:
                print("Error: --product-id required")
                return

            print("Note: Platform credentials needed. Configure in settings.")

        elif args.command == 'monitor':
            result = await app.monitor_platforms()
            print(f"Monitoring results: {result}")

    finally:
        await app.close()


if __name__ == "__main__":
    asyncio.run(main())
