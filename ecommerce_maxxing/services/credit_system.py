import logging
from typing import Dict, Optional
from datetime import datetime
from pathlib import Path
import json

logger = logging.getLogger(__name__)


class CreditSystem:
    """
    System for managing user credits awarded for providing training data
    When AI fails to identify an item, users can provide the correct match
    and earn credits for improving the system
    """

    def __init__(self, credits_file: str = "user_credits.json"):
        """
        Initialize the credit system

        Args:
            credits_file: Path to file storing user credits
        """
        self.credits_file = Path(credits_file)
        self.credits = self._load_credits()

    def _load_credits(self) -> Dict:
        """Load user credits from file"""
        if self.credits_file.exists():
            try:
                with open(self.credits_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                logger.error(f"Error loading credits: {e}")
                return {}
        return {}

    def _save_credits(self):
        """Save credits to file"""
        try:
            self.credits_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.credits_file, 'w') as f:
                json.dump(self.credits, f, indent=2, default=str)
            logger.info("Credits saved successfully")
        except Exception as e:
            logger.error(f"Error saving credits: {e}")

    def get_user_credits(self, user_id: str) -> int:
        """
        Get credits for a user

        Args:
            user_id: User identifier

        Returns:
            Number of credits
        """
        return self.credits.get(user_id, {}).get('total_credits', 0)

    def award_credits(
        self,
        user_id: str,
        amount: int,
        reason: str,
        product_id: Optional[str] = None,
    ) -> Dict:
        """
        Award credits to a user

        Args:
            user_id: User identifier
            amount: Number of credits to award
            reason: Reason for awarding credits
            product_id: Optional product ID associated with the credit

        Returns:
            Updated user credit info
        """
        if user_id not in self.credits:
            self.credits[user_id] = {
                'total_credits': 0,
                'lifetime_earned': 0,
                'history': [],
            }

        # Add credits
        self.credits[user_id]['total_credits'] += amount
        self.credits[user_id]['lifetime_earned'] += amount

        # Record transaction
        transaction = {
            'amount': amount,
            'reason': reason,
            'product_id': product_id,
            'timestamp': datetime.now().isoformat(),
        }
        self.credits[user_id]['history'].append(transaction)

        # Save
        self._save_credits()

        logger.info(f"Awarded {amount} credits to {user_id} for: {reason}")

        return {
            'success': True,
            'new_balance': self.credits[user_id]['total_credits'],
            'amount_awarded': amount,
            'reason': reason,
        }

    def deduct_credits(
        self,
        user_id: str,
        amount: int,
        reason: str,
    ) -> Dict:
        """
        Deduct credits from a user

        Args:
            user_id: User identifier
            amount: Number of credits to deduct
            reason: Reason for deduction

        Returns:
            Result of deduction
        """
        current_credits = self.get_user_credits(user_id)

        if current_credits < amount:
            return {
                'success': False,
                'reason': 'Insufficient credits',
                'current_balance': current_credits,
                'amount_needed': amount,
            }

        # Deduct credits
        self.credits[user_id]['total_credits'] -= amount

        # Record transaction
        transaction = {
            'amount': -amount,
            'reason': reason,
            'timestamp': datetime.now().isoformat(),
        }
        self.credits[user_id]['history'].append(transaction)

        # Save
        self._save_credits()

        logger.info(f"Deducted {amount} credits from {user_id} for: {reason}")

        return {
            'success': True,
            'new_balance': self.credits[user_id]['total_credits'],
            'amount_deducted': amount,
            'reason': reason,
        }

    def award_for_training_contribution(
        self,
        user_id: str,
        product_id: str,
        contribution_type: str,
    ) -> Dict:
        """
        Award credits for contributing training data

        Args:
            user_id: User identifier
            product_id: Product they provided data for
            contribution_type: Type of contribution

        Returns:
            Award result
        """
        # Credit amounts based on contribution type
        credit_amounts = {
            'correct_product_match': 10,
            'pricing_feedback': 5,
            'photo_ordering_feedback': 5,
            'condition_feedback': 3,
            'category_correction': 7,
        }

        amount = credit_amounts.get(contribution_type, 5)

        return self.award_credits(
            user_id,
            amount,
            f"Training contribution: {contribution_type}",
            product_id,
        )

    def get_user_stats(self, user_id: str) -> Dict:
        """
        Get detailed statistics for a user

        Args:
            user_id: User identifier

        Returns:
            User statistics
        """
        if user_id not in self.credits:
            return {
                'total_credits': 0,
                'lifetime_earned': 0,
                'contributions': 0,
            }

        user_data = self.credits[user_id]
        history = user_data.get('history', [])

        # Count contributions (positive transactions)
        contributions = sum(1 for t in history if t['amount'] > 0)

        return {
            'total_credits': user_data['total_credits'],
            'lifetime_earned': user_data['lifetime_earned'],
            'contributions': contributions,
            'recent_activity': history[-10:],  # Last 10 transactions
        }

    def get_leaderboard(self, limit: int = 10) -> List[Dict]:
        """
        Get top users by lifetime earned credits

        Args:
            limit: Number of users to return

        Returns:
            List of top users
        """
        users = [
            {
                'user_id': user_id,
                'lifetime_earned': data['lifetime_earned'],
                'current_balance': data['total_credits'],
            }
            for user_id, data in self.credits.items()
        ]

        users.sort(key=lambda x: x['lifetime_earned'], reverse=True)

        return users[:limit]
