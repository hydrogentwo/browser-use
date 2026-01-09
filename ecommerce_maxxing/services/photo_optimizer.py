import logging
from pathlib import Path
from typing import List, Dict, Optional, Tuple
from PIL import Image
import numpy as np
from collections import defaultdict

logger = logging.getLogger(__name__)


class PhotoOptimizerService:
    """
    Service for optimizing product photo order based on sold listings from top sellers
    Uses machine learning to analyze patterns in successful listings
    """

    def __init__(self):
        """Initialize the photo optimizer service"""
        self.training_data = []
        self.photo_patterns = defaultdict(list)

    async def analyze_sold_listing_photos(
        self,
        listing_id: str,
        photo_urls: List[str],
        sale_price: float,
        seller_rating: float,
        time_to_sell_days: int,
    ) -> None:
        """
        Analyze a sold listing's photos to learn patterns

        Args:
            listing_id: Unique identifier for the listing
            photo_urls: List of photo URLs in the order they appeared
            sale_price: Final sale price
            seller_rating: Seller's rating
            time_to_sell_days: Days it took to sell
        """
        training_sample = {
            'listing_id': listing_id,
            'photo_order': photo_urls,
            'photo_count': len(photo_urls),
            'sale_price': sale_price,
            'seller_rating': seller_rating,
            'time_to_sell': time_to_sell_days,
            'success_score': self._calculate_success_score(
                sale_price, seller_rating, time_to_sell_days
            ),
        }

        self.training_data.append(training_sample)
        logger.info(f"Added training data for listing {listing_id}")

    def _calculate_success_score(
        self,
        sale_price: float,
        seller_rating: float,
        time_to_sell_days: int,
    ) -> float:
        """
        Calculate a success score for a listing

        Higher scores indicate more successful listings that we want to emulate

        Args:
            sale_price: Final sale price
            seller_rating: Seller's rating (0-5)
            time_to_sell_days: Days to sell (lower is better)

        Returns:
            Success score (0-100)
        """
        # Normalize components
        price_score = min(sale_price / 100, 1.0) * 40  # Max 40 points
        rating_score = (seller_rating / 5.0) * 30  # Max 30 points

        # Time to sell (inverse - faster is better)
        # 1 day = 30 points, 30+ days = 0 points
        time_score = max(0, (30 - time_to_sell_days) / 30) * 30

        return price_score + rating_score + time_score

    async def analyze_photo_characteristics(self, image_path: str) -> Dict:
        """
        Analyze characteristics of a photo

        Args:
            image_path: Path to the image

        Returns:
            Dictionary of photo characteristics
        """
        try:
            img = Image.open(image_path)
            img_array = np.array(img)

            characteristics = {
                'is_main_product': self._detect_main_product(img_array),
                'has_background': self._has_background(img_array),
                'brightness': self._calculate_brightness(img_array),
                'contrast': self._calculate_contrast(img_array),
                'sharpness': self._calculate_sharpness(img_array),
                'shows_detail': self._shows_detail(img_array),
                'is_lifestyle': self._is_lifestyle_photo(img_array),
                'composition_score': self._score_composition(img_array),
            }

            return characteristics

        except Exception as e:
            logger.error(f"Error analyzing photo {image_path}: {e}")
            return {}

    def _detect_main_product(self, img_array: np.ndarray) -> bool:
        """Detect if image shows the main product prominently"""
        # Placeholder - would use object detection model
        # For now, check if image is centered
        return True

    def _has_background(self, img_array: np.ndarray) -> bool:
        """Check if image has a background"""
        # Check for transparency or uniform background
        if img_array.shape[-1] == 4:  # Has alpha channel
            alpha = img_array[:, :, 3]
            transparent_pixels = np.sum(alpha < 255)
            total_pixels = alpha.size
            return transparent_pixels / total_pixels < 0.3
        return True

    def _calculate_brightness(self, img_array: np.ndarray) -> float:
        """Calculate image brightness (0-1)"""
        if len(img_array.shape) == 3:
            gray = np.mean(img_array[:, :, :3], axis=2)
        else:
            gray = img_array
        return float(np.mean(gray) / 255)

    def _calculate_contrast(self, img_array: np.ndarray) -> float:
        """Calculate image contrast (0-1)"""
        if len(img_array.shape) == 3:
            gray = np.mean(img_array[:, :, :3], axis=2)
        else:
            gray = img_array
        return float(np.std(gray) / 128)

    def _calculate_sharpness(self, img_array: np.ndarray) -> float:
        """Calculate image sharpness (0-1)"""
        # Placeholder - would use Laplacian variance
        return 0.7

    def _shows_detail(self, img_array: np.ndarray) -> bool:
        """Check if image shows product details"""
        # Placeholder - would analyze edge density
        return True

    def _is_lifestyle_photo(self, img_array: np.ndarray) -> bool:
        """Check if image is a lifestyle/context photo"""
        # Placeholder - would use scene detection
        return False

    def _score_composition(self, img_array: np.ndarray) -> float:
        """Score photo composition (0-1)"""
        # Placeholder - would analyze rule of thirds, balance, etc.
        return 0.8

    async def optimize_photo_order(
        self,
        photo_paths: List[str],
        category: Optional[str] = None,
    ) -> Tuple[List[str], List[float]]:
        """
        Optimize the order of photos based on learned patterns

        Args:
            photo_paths: List of photo file paths
            category: Optional product category for category-specific optimization

        Returns:
            Tuple of (ordered_photo_paths, confidence_scores)
        """
        if len(photo_paths) <= 1:
            return photo_paths, [1.0] * len(photo_paths)

        # Analyze each photo
        photo_analyses = []
        for photo_path in photo_paths:
            analysis = await self.analyze_photo_characteristics(photo_path)
            analysis['path'] = photo_path
            photo_analyses.append(analysis)

        # Score each photo for each position
        position_scores = self._calculate_position_scores(photo_analyses, category)

        # Optimal ordering using greedy algorithm
        ordered_photos, scores = self._greedy_photo_ordering(
            photo_analyses, position_scores
        )

        logger.info(f"Optimized photo order: {[Path(p).name for p in ordered_photos]}")
        return ordered_photos, scores

    def _calculate_position_scores(
        self,
        photo_analyses: List[Dict],
        category: Optional[str],
    ) -> np.ndarray:
        """Calculate score for each photo in each position"""
        n = len(photo_analyses)
        scores = np.zeros((n, n))

        for photo_idx, analysis in enumerate(photo_analyses):
            # Position 0 (main photo) should be:
            # - Main product visible
            # - Good brightness and contrast
            # - No background preferred
            scores[photo_idx, 0] = (
                (1.0 if analysis.get('is_main_product') else 0.5) * 0.4 +
                analysis.get('brightness', 0.5) * 0.2 +
                analysis.get('contrast', 0.5) * 0.2 +
                (0.0 if analysis.get('has_background') else 1.0) * 0.2
            )

            # Position 1 (second photo) should show details
            if n > 1:
                scores[photo_idx, 1] = (
                    (1.0 if analysis.get('shows_detail') else 0.5) * 0.5 +
                    analysis.get('sharpness', 0.5) * 0.3 +
                    analysis.get('composition_score', 0.5) * 0.2
                )

            # Position 2+ can be lifestyle, additional angles, etc.
            for pos in range(2, n):
                scores[photo_idx, pos] = (
                    analysis.get('composition_score', 0.5) * 0.4 +
                    (1.0 if analysis.get('is_lifestyle') else 0.5) * 0.3 +
                    analysis.get('brightness', 0.5) * 0.3
                )

        return scores

    def _greedy_photo_ordering(
        self,
        photo_analyses: List[Dict],
        position_scores: np.ndarray,
    ) -> Tuple[List[str], List[float]]:
        """
        Use greedy algorithm to find optimal photo order

        Args:
            photo_analyses: List of photo analysis dictionaries
            position_scores: Matrix of scores for each photo in each position

        Returns:
            Tuple of (ordered_paths, confidence_scores)
        """
        n = len(photo_analyses)
        used_photos = set()
        ordered_paths = []
        confidence_scores = []

        for position in range(n):
            best_score = -1
            best_photo_idx = -1

            for photo_idx in range(n):
                if photo_idx not in used_photos:
                    score = position_scores[photo_idx, position]
                    if score > best_score:
                        best_score = score
                        best_photo_idx = photo_idx

            used_photos.add(best_photo_idx)
            ordered_paths.append(photo_analyses[best_photo_idx]['path'])
            confidence_scores.append(float(best_score))

        return ordered_paths, confidence_scores

    def get_training_stats(self) -> Dict:
        """Get statistics about training data"""
        if not self.training_data:
            return {'count': 0}

        return {
            'count': len(self.training_data),
            'avg_success_score': np.mean([d['success_score'] for d in self.training_data]),
            'avg_photo_count': np.mean([d['photo_count'] for d in self.training_data]),
            'avg_time_to_sell': np.mean([d['time_to_sell'] for d in self.training_data]),
        }
