import logging
from typing import Dict, List, Optional
from datetime import datetime
from pathlib import Path
import json
import hashlib

logger = logging.getLogger(__name__)


class TrainingDataManager:
    """
    Manages collection and storage of training data from user feedback
    This data is used to improve:
    - Product identification accuracy
    - Photo ordering optimization
    - Pricing recommendations
    """

    def __init__(self, data_dir: str = "training_data"):
        """
        Initialize the training data manager

        Args:
            data_dir: Directory to store training data
        """
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)

        # Separate files for different types of training data
        self.product_matches_file = self.data_dir / "product_matches.jsonl"
        self.photo_orderings_file = self.data_dir / "photo_orderings.jsonl"
        self.pricing_feedback_file = self.data_dir / "pricing_feedback.jsonl"

    def _append_to_file(self, file_path: Path, data: Dict):
        """Append data as JSON line to file"""
        try:
            with open(file_path, 'a') as f:
                f.write(json.dumps(data, default=str) + '\n')
        except Exception as e:
            logger.error(f"Error writing to {file_path}: {e}")

    def _read_jsonl(self, file_path: Path) -> List[Dict]:
        """Read all records from a JSONL file"""
        if not file_path.exists():
            return []

        records = []
        try:
            with open(file_path, 'r') as f:
                for line in f:
                    if line.strip():
                        records.append(json.loads(line))
        except Exception as e:
            logger.error(f"Error reading {file_path}: {e}")

        return records

    def record_product_match(
        self,
        product_id: str,
        user_id: str,
        image_hashes: List[str],
        ocr_text: List[str],
        ai_prediction: Optional[Dict],
        user_provided_match: Dict,
    ):
        """
        Record a user-confirmed product match for training

        Args:
            product_id: Product identifier
            user_id: User who provided the match
            image_hashes: Hashes of product images
            ocr_text: Text extracted from images
            ai_prediction: What the AI predicted (if anything)
            user_provided_match: Correct match provided by user
        """
        training_sample = {
            'type': 'product_match',
            'product_id': product_id,
            'user_id': user_id,
            'timestamp': datetime.now().isoformat(),
            'image_hashes': image_hashes,
            'ocr_text': ocr_text,
            'ai_prediction': ai_prediction,
            'user_match': user_provided_match,
            'was_ai_correct': self._check_if_ai_correct(
                ai_prediction, user_provided_match
            ),
        }

        self._append_to_file(self.product_matches_file, training_sample)
        logger.info(f"Recorded product match for {product_id}")

    def _check_if_ai_correct(
        self,
        ai_prediction: Optional[Dict],
        user_match: Dict,
    ) -> bool:
        """Check if AI prediction matches user-provided answer"""
        if not ai_prediction or not ai_prediction.get('identified'):
            return False

        ai_name = ai_prediction.get('product_name', '').lower()
        user_name = user_match.get('product_name', '').lower()

        # Simple similarity check
        return ai_name in user_name or user_name in ai_name

    def record_photo_ordering(
        self,
        product_id: str,
        user_id: str,
        ai_suggested_order: List[str],
        user_final_order: List[str],
        sale_outcome: Optional[Dict] = None,
    ):
        """
        Record photo ordering feedback

        Args:
            product_id: Product identifier
            user_id: User identifier
            ai_suggested_order: Order suggested by AI
            user_final_order: Order chosen by user
            sale_outcome: Information about sale (price, time to sell, etc.)
        """
        training_sample = {
            'type': 'photo_ordering',
            'product_id': product_id,
            'user_id': user_id,
            'timestamp': datetime.now().isoformat(),
            'ai_suggested': ai_suggested_order,
            'user_chosen': user_final_order,
            'user_kept_ai_order': ai_suggested_order == user_final_order,
            'sale_outcome': sale_outcome,
        }

        self._append_to_file(self.photo_orderings_file, training_sample)
        logger.info(f"Recorded photo ordering for {product_id}")

    def record_pricing_feedback(
        self,
        product_id: str,
        user_id: str,
        ai_suggested_price: float,
        user_listed_price: float,
        actual_sold_price: Optional[float],
        time_to_sell_days: Optional[int],
        platform: str,
    ):
        """
        Record pricing feedback for training

        Args:
            product_id: Product identifier
            user_id: User identifier
            ai_suggested_price: Price suggested by AI
            user_listed_price: Price user listed at
            actual_sold_price: Actual sale price (if sold)
            time_to_sell_days: Days to sell (if sold)
            platform: Platform where listed
        """
        training_sample = {
            'type': 'pricing_feedback',
            'product_id': product_id,
            'user_id': user_id,
            'timestamp': datetime.now().isoformat(),
            'ai_suggested_price': ai_suggested_price,
            'user_listed_price': user_listed_price,
            'actual_sold_price': actual_sold_price,
            'time_to_sell_days': time_to_sell_days,
            'platform': platform,
            'user_followed_suggestion': abs(
                ai_suggested_price - user_listed_price
            ) < 1.0,
            'sold': actual_sold_price is not None,
        }

        self._append_to_file(self.pricing_feedback_file, training_sample)
        logger.info(f"Recorded pricing feedback for {product_id}")

    def get_training_stats(self) -> Dict:
        """Get statistics about collected training data"""
        product_matches = self._read_jsonl(self.product_matches_file)
        photo_orderings = self._read_jsonl(self.photo_orderings_file)
        pricing_feedback = self._read_jsonl(self.pricing_feedback_file)

        stats = {
            'total_samples': (
                len(product_matches) +
                len(photo_orderings) +
                len(pricing_feedback)
            ),
            'product_matches': {
                'total': len(product_matches),
                'ai_correct': sum(
                    1 for m in product_matches if m.get('was_ai_correct')
                ),
                'ai_accuracy': self._calculate_accuracy(product_matches),
            },
            'photo_orderings': {
                'total': len(photo_orderings),
                'user_kept_ai_order': sum(
                    1 for o in photo_orderings if o.get('user_kept_ai_order')
                ),
            },
            'pricing_feedback': {
                'total': len(pricing_feedback),
                'followed_suggestion': sum(
                    1 for p in pricing_feedback if p.get('user_followed_suggestion')
                ),
                'items_sold': sum(
                    1 for p in pricing_feedback if p.get('sold')
                ),
            },
        }

        return stats

    def _calculate_accuracy(self, samples: List[Dict]) -> float:
        """Calculate accuracy percentage"""
        if not samples:
            return 0.0

        correct = sum(1 for s in samples if s.get('was_ai_correct'))
        return round(correct / len(samples) * 100, 2)

    def get_top_contributors(self, limit: int = 10) -> List[Dict]:
        """Get users who have contributed most training data"""
        all_samples = (
            self._read_jsonl(self.product_matches_file) +
            self._read_jsonl(self.photo_orderings_file) +
            self._read_jsonl(self.pricing_feedback_file)
        )

        # Count contributions by user
        user_contributions = {}
        for sample in all_samples:
            user_id = sample.get('user_id')
            if user_id:
                user_contributions[user_id] = user_contributions.get(user_id, 0) + 1

        # Sort and format
        top_users = [
            {'user_id': user_id, 'contributions': count}
            for user_id, count in user_contributions.items()
        ]
        top_users.sort(key=lambda x: x['contributions'], reverse=True)

        return top_users[:limit]

    def export_training_dataset(
        self,
        output_file: str,
        data_type: Optional[str] = None,
    ) -> Dict:
        """
        Export training data to a single file for model training

        Args:
            output_file: Path to output file
            data_type: Optional filter for specific data type

        Returns:
            Export statistics
        """
        # Collect all relevant data
        data = []

        if data_type is None or data_type == 'product_match':
            data.extend(self._read_jsonl(self.product_matches_file))

        if data_type is None or data_type == 'photo_ordering':
            data.extend(self._read_jsonl(self.photo_orderings_file))

        if data_type is None or data_type == 'pricing':
            data.extend(self._read_jsonl(self.pricing_feedback_file))

        # Write to output file
        try:
            with open(output_file, 'w') as f:
                json.dump(data, f, indent=2, default=str)

            logger.info(f"Exported {len(data)} training samples to {output_file}")

            return {
                'success': True,
                'samples_exported': len(data),
                'output_file': output_file,
            }

        except Exception as e:
            logger.error(f"Error exporting training data: {e}")
            return {
                'success': False,
                'error': str(e),
            }

    def get_recent_feedback(
        self,
        data_type: Optional[str] = None,
        limit: int = 50,
    ) -> List[Dict]:
        """
        Get recent feedback samples

        Args:
            data_type: Optional filter for specific data type
            limit: Maximum number of samples to return

        Returns:
            List of recent feedback samples
        """
        samples = []

        if data_type is None or data_type == 'product_match':
            samples.extend(self._read_jsonl(self.product_matches_file))

        if data_type is None or data_type == 'photo_ordering':
            samples.extend(self._read_jsonl(self.photo_orderings_file))

        if data_type is None or data_type == 'pricing':
            samples.extend(self._read_jsonl(self.pricing_feedback_file))

        # Sort by timestamp (most recent first)
        samples.sort(
            key=lambda x: x.get('timestamp', ''),
            reverse=True,
        )

        return samples[:limit]
