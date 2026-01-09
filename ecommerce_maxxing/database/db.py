import json
import logging
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
import uuid

logger = logging.getLogger(__name__)


class Database:
    """Simple JSON-based database for storing products, listings, and competitors"""

    def __init__(self, db_dir: str = "data"):
        """
        Initialize database

        Args:
            db_dir: Directory to store database files
        """
        self.db_dir = Path(db_dir)
        self.db_dir.mkdir(parents=True, exist_ok=True)

        # Database files
        self.products_file = self.db_dir / "products.json"
        self.listings_file = self.db_dir / "listings.json"
        self.competitors_file = self.db_dir / "competitors.json"

        # Initialize if doesn't exist
        self._init_files()

    def _init_files(self):
        """Initialize database files if they don't exist"""
        for file in [self.products_file, self.listings_file, self.competitors_file]:
            if not file.exists():
                self._write_file(file, [])

    def _read_file(self, file_path: Path) -> List[Dict]:
        """Read JSON file"""
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error reading {file_path}: {e}")
            return []

    def _write_file(self, file_path: Path, data: List[Dict]):
        """Write JSON file"""
        try:
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=2, default=str)
        except Exception as e:
            logger.error(f"Error writing {file_path}: {e}")

    # Product operations
    def add_product(self, product: Dict) -> str:
        """Add a product"""
        products = self._read_file(self.products_file)

        if 'id' not in product:
            product['id'] = str(uuid.uuid4())

        if 'created_at' not in product:
            product['created_at'] = datetime.now().isoformat()

        product['updated_at'] = datetime.now().isoformat()

        products.append(product)
        self._write_file(self.products_file, products)

        logger.info(f"Added product: {product['id']}")
        return product['id']

    def get_product(self, product_id: str) -> Optional[Dict]:
        """Get a product by ID"""
        products = self._read_file(self.products_file)
        for product in products:
            if product['id'] == product_id:
                return product
        return None

    def update_product(self, product_id: str, updates: Dict) -> bool:
        """Update a product"""
        products = self._read_file(self.products_file)
        for i, product in enumerate(products):
            if product['id'] == product_id:
                product.update(updates)
                product['updated_at'] = datetime.now().isoformat()
                products[i] = product
                self._write_file(self.products_file, products)
                logger.info(f"Updated product: {product_id}")
                return True
        return False

    def delete_product(self, product_id: str) -> bool:
        """Delete a product"""
        products = self._read_file(self.products_file)
        products = [p for p in products if p['id'] != product_id]
        self._write_file(self.products_file, products)
        logger.info(f"Deleted product: {product_id}")
        return True

    def get_all_products(self) -> List[Dict]:
        """Get all products"""
        return self._read_file(self.products_file)

    # Listing operations
    def add_listing(self, listing: Dict) -> str:
        """Add a listing"""
        listings = self._read_file(self.listings_file)

        if 'id' not in listing:
            listing['id'] = str(uuid.uuid4())

        if 'created_at' not in listing:
            listing['created_at'] = datetime.now().isoformat()

        listing['updated_at'] = datetime.now().isoformat()

        listings.append(listing)
        self._write_file(self.listings_file, listings)

        logger.info(f"Added listing: {listing['id']}")
        return listing['id']

    def get_listing(self, listing_id: str) -> Optional[Dict]:
        """Get a listing by ID"""
        listings = self._read_file(self.listings_file)
        for listing in listings:
            if listing['id'] == listing_id:
                return listing
        return None

    def update_listing(self, listing_id: str, updates: Dict) -> bool:
        """Update a listing"""
        listings = self._read_file(self.listings_file)
        for i, listing in enumerate(listings):
            if listing['id'] == listing_id:
                listing.update(updates)
                listing['updated_at'] = datetime.now().isoformat()
                listings[i] = listing
                self._write_file(self.listings_file, listings)
                logger.info(f"Updated listing: {listing_id}")
                return True
        return False

    def delete_listing(self, listing_id: str) -> bool:
        """Delete a listing"""
        listings = self._read_file(self.listings_file)
        listings = [l for l in listings if l['id'] != listing_id]
        self._write_file(self.listings_file, listings)
        logger.info(f"Deleted listing: {listing_id}")
        return True

    def get_listings_by_product(self, product_id: str) -> List[Dict]:
        """Get all listings for a product"""
        listings = self._read_file(self.listings_file)
        return [l for l in listings if l.get('product_id') == product_id]

    def get_active_listings(self) -> List[Dict]:
        """Get all active listings"""
        listings = self._read_file(self.listings_file)
        return [l for l in listings if l.get('status') == 'active']

    def get_all_listings(self) -> List[Dict]:
        """Get all listings"""
        return self._read_file(self.listings_file)

    # Competitor operations
    def add_competitor(self, competitor: Dict) -> str:
        """Add a competitor listing"""
        competitors = self._read_file(self.competitors_file)

        if 'id' not in competitor:
            competitor['id'] = str(uuid.uuid4())

        if 'first_seen_at' not in competitor:
            competitor['first_seen_at'] = datetime.now().isoformat()

        competitor['last_checked_at'] = datetime.now().isoformat()

        competitors.append(competitor)
        self._write_file(self.competitors_file, competitors)

        logger.info(f"Added competitor: {competitor['id']}")
        return competitor['id']

    def get_competitor(self, competitor_id: str) -> Optional[Dict]:
        """Get a competitor by ID"""
        competitors = self._read_file(self.competitors_file)
        for competitor in competitors:
            if competitor['id'] == competitor_id:
                return competitor
        return None

    def update_competitor(self, competitor_id: str, updates: Dict) -> bool:
        """Update a competitor"""
        competitors = self._read_file(self.competitors_file)
        for i, competitor in enumerate(competitors):
            if competitor['id'] == competitor_id:
                competitor.update(updates)
                competitor['last_checked_at'] = datetime.now().isoformat()
                competitors[i] = competitor
                self._write_file(self.competitors_file, competitors)
                logger.info(f"Updated competitor: {competitor_id}")
                return True
        return False

    def get_competitors_by_product(self, product_id: str) -> List[Dict]:
        """Get competitors for a product"""
        competitors = self._read_file(self.competitors_file)
        return [
            c for c in competitors
            if product_id in c.get('our_product_ids', [])
        ]

    def get_active_competitors(self) -> List[Dict]:
        """Get all active competitor listings"""
        competitors = self._read_file(self.competitors_file)
        return [c for c in competitors if c.get('is_active', True)]

    def get_all_competitors(self) -> List[Dict]:
        """Get all competitors"""
        return self._read_file(self.competitors_file)
