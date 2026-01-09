#!/usr/bin/env python3
"""
Example usage of E-commerce Maxxing

This script demonstrates the full workflow:
1. Create a product
2. Process photos (background removal + optimization)
3. Identify the product (OCR + image search)
4. Get pricing recommendation
5. Create listings on multiple platforms
"""

import asyncio
import os
from pathlib import Path

from main import EcommerceMaxxingApp


async def example_workflow():
    """Complete example workflow"""

    print("=== E-commerce Maxxing Example ===\n")

    # Initialize app
    app = EcommerceMaxxingApp(headless=False)

    try:
        # Step 1: Create a product
        print("Step 1: Creating product...")
        product_id = app.db.add_product({
            'user_title': 'Nike Air Jordan 1 Retro High',
            'user_description': 'Classic Jordan 1 in excellent condition. Size 10. Minor wear on soles.',
            'condition': 'excellent',
        })
        print(f"✓ Product created: {product_id}\n")

        # Step 2: Process photos
        print("Step 2: Processing photos...")
        print("  - Removing backgrounds...")
        print("  - Optimizing photo order...")

        # Example photo paths (replace with actual paths)
        photo_paths = [
            'example_photos/jordan1_front.jpg',
            'example_photos/jordan1_side.jpg',
            'example_photos/jordan1_tag.jpg',
        ]

        # Check if photos exist, if not skip this step
        if all(Path(p).exists() for p in photo_paths):
            photo_result = await app.process_product_photos(product_id, photo_paths)
            print(f"✓ Photos processed")
            print(f"  Optimized order: {[Path(p).name for p in photo_result['optimized_order']]}\n")
        else:
            print("⚠ Example photos not found, skipping photo processing\n")
            photo_paths = []  # Empty for subsequent steps

        # Step 3: Identify product
        if photo_paths:
            print("Step 3: Identifying product...")
            print("  - Extracting text with OCR...")
            print("  - Performing reverse image search...")

            identify_result = await app.identify_product(product_id, photo_paths)

            if identify_result.get('identification', {}).get('identified'):
                identification = identify_result['identification']
                print(f"✓ Product identified!")
                print(f"  Name: {identification['product_name']}")
                print(f"  Confidence: {identification['confidence']*100:.0f}%")
                print(f"  Matches found: {identification['match_count']}\n")
            else:
                print("⚠ Could not automatically identify product")
                print("  You can manually confirm the match to earn credits!\n")

        # Step 4: Get pricing recommendation
        print("Step 4: Getting pricing recommendation...")
        print("  - Searching sold listings on eBay...")
        print("  - Analyzing comparable items...")

        pricing = await app.get_pricing_recommendation(
            product_id=product_id,
            platform='ebay'
        )

        if pricing.get('success'):
            print(f"✓ Pricing analysis complete!")
            print(f"  Suggested price: ${pricing['suggested_price']}")
            print(f"  Price range: ${pricing['price_range']['min']} - ${pricing['price_range']['max']}")
            print(f"  Confidence: {pricing['confidence']*100:.0f}%")
            print(f"  Based on {pricing['comparable_count']} comparable listings")
            print(f"  Strategy: {pricing['strategy']['name']}")
            print(f"  Market trend: {pricing['market_insights']['price_trend']}\n")
        else:
            print(f"⚠ Could not get pricing: {pricing.get('reason', 'Unknown error')}\n")

        # Step 5: Create listing (example - requires credentials)
        print("Step 5: Creating listings...")
        print("  Note: Platform credentials needed for actual listing")
        print("  Set EBAY_USERNAME and EBAY_PASSWORD environment variables")

        if os.getenv('EBAY_USERNAME') and os.getenv('EBAY_PASSWORD'):
            listing_result = await app.create_listing_on_platform(
                product_id=product_id,
                platform_name='ebay',
                platform_credentials={
                    'username': os.getenv('EBAY_USERNAME'),
                    'password': os.getenv('EBAY_PASSWORD'),
                }
            )

            if listing_result.get('success'):
                print(f"✓ Listing created on eBay!")
                print(f"  URL: {listing_result['url']}")
            else:
                print(f"⚠ Listing failed: {listing_result.get('error')}")
        else:
            print("  Skipping automatic listing (no credentials)")

        # Display summary
        print("\n" + "="*50)
        print("Summary")
        print("="*50)

        product = app.db.get_product(product_id)
        print(f"Product ID: {product_id}")
        print(f"Title: {product.get('user_title')}")
        print(f"Condition: {product.get('condition')}")
        if product.get('identified_brand'):
            print(f"Brand: {product.get('identified_brand')}")
        if product.get('suggested_price'):
            print(f"Suggested Price: ${product.get('suggested_price')}")

        listings = app.db.get_listings_by_product(product_id)
        print(f"Listings created: {len(listings)}")
        for listing in listings:
            print(f"  - {listing['platform']}: {listing['url']}")

        print("\n✨ Workflow complete!")

        # Training data stats
        print("\nTraining Data Stats:")
        stats = app.training_manager.get_training_stats()
        print(f"  Total samples: {stats['total_samples']}")
        print(f"  Product matches: {stats['product_matches']['total']}")
        print(f"  Photo orderings: {stats['photo_orderings']['total']}")
        print(f"  Pricing feedback: {stats['pricing_feedback']['total']}")

        # Credit stats
        credits = app.credit_system.get_user_credits(app.user_id)
        print(f"\nYour Credits: {credits}")

    finally:
        # Clean up
        await app.close()


async def simple_example():
    """Simpler example showing individual features"""

    print("=== Simple Example: Pricing Analysis ===\n")

    app = EcommerceMaxxingApp(headless=True)

    try:
        # Create product
        product_id = app.db.add_product({
            'user_title': 'PlayStation 5 Console',
            'condition': 'like_new',
        })

        # Get pricing
        pricing = await app.get_pricing_recommendation(product_id, platform='ebay')

        if pricing.get('success'):
            print(f"Suggested Price: ${pricing['suggested_price']}")
            print(f"Confidence: {pricing['confidence']*100:.0f}%")
            print(f"Comparables: {pricing['comparable_count']}")
        else:
            print(f"Error: {pricing.get('reason')}")

    finally:
        await app.close()


if __name__ == "__main__":
    # Run the full workflow example
    asyncio.run(example_workflow())

    # Or run the simple example
    # asyncio.run(simple_example())
