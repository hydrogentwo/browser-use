import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime, timedelta
import numpy as np
from statistics import mean, median, stdev
from collections import defaultdict

logger = logging.getLogger(__name__)


class PricingEngine:
    """
    Engine for analyzing sold listings and recommending optimal pricing
    Uses data from comparable sold items across platforms
    """

    def __init__(self):
        """Initialize the pricing engine"""
        self.sold_listings_cache = []

    async def analyze_comparable_listings(
        self,
        product_name: str,
        condition: str,
        platform: str,
        sold_listings: List[Dict],
    ) -> Dict:
        """
        Analyze comparable sold listings to determine optimal pricing

        Args:
            product_name: Name/title of the product
            condition: Product condition
            platform: Target platform for listing
            sold_listings: List of sold comparable listings

        Returns:
            Dictionary with pricing recommendations and analysis
        """
        if not sold_listings:
            return {
                'success': False,
                'reason': 'No comparable listings found',
                'suggested_price': None,
            }

        try:
            # Filter relevant listings
            relevant = self._filter_relevant_listings(
                sold_listings, condition, days_back=90
            )

            if len(relevant) < 3:
                return {
                    'success': False,
                    'reason': f'Not enough data (found {len(relevant)} comparables)',
                    'suggested_price': None,
                    'comparables': relevant,
                }

            # Extract prices
            prices = [listing['price'] for listing in relevant if 'price' in listing]

            if not prices:
                return {
                    'success': False,
                    'reason': 'No price information in comparables',
                    'suggested_price': None,
                }

            # Calculate statistics
            stats = self._calculate_price_statistics(prices)

            # Determine optimal pricing strategy
            pricing_strategy = self._determine_pricing_strategy(
                relevant, platform, condition
            )

            # Calculate suggested price range
            suggested_price, price_range = self._calculate_suggested_price(
                stats, pricing_strategy, platform
            )

            # Calculate confidence score
            confidence = self._calculate_confidence(relevant, prices)

            return {
                'success': True,
                'suggested_price': suggested_price,
                'price_range': price_range,
                'confidence': confidence,
                'statistics': stats,
                'strategy': pricing_strategy,
                'comparable_count': len(relevant),
                'comparables': relevant[:10],  # Top 10 most relevant
                'market_insights': self._generate_market_insights(relevant),
            }

        except Exception as e:
            logger.error(f"Error analyzing comparable listings: {e}")
            return {
                'success': False,
                'reason': str(e),
                'suggested_price': None,
            }

    def _filter_relevant_listings(
        self,
        listings: List[Dict],
        condition: str,
        days_back: int = 90,
    ) -> List[Dict]:
        """
        Filter listings to only include relevant comparables

        Args:
            listings: All sold listings
            condition: Product condition to match
            days_back: Only consider listings from this many days back

        Returns:
            Filtered list of relevant listings
        """
        cutoff_date = datetime.now() - timedelta(days=days_back)
        relevant = []

        for listing in listings:
            # Check date
            sold_date = listing.get('sold_date')
            if sold_date:
                if isinstance(sold_date, str):
                    sold_date = datetime.fromisoformat(sold_date.replace('Z', '+00:00'))
                if sold_date < cutoff_date:
                    continue

            # Check condition match (if available)
            listing_condition = listing.get('condition', '').lower()
            if listing_condition and condition:
                if not self._conditions_similar(condition, listing_condition):
                    continue

            # Check price is reasonable (not outlier)
            price = listing.get('price')
            if price and (price < 1 or price > 100000):
                continue

            relevant.append(listing)

        # Sort by relevance (most recent first)
        relevant.sort(
            key=lambda x: x.get('sold_date', datetime.min),
            reverse=True,
        )

        return relevant

    def _conditions_similar(self, cond1: str, cond2: str) -> bool:
        """Check if two condition strings are similar"""
        cond1 = cond1.lower()
        cond2 = cond2.lower()

        # Exact match
        if cond1 == cond2:
            return True

        # Map to standard conditions
        condition_map = {
            'new': ['new', 'nwt', 'nib', 'brand new'],
            'like_new': ['like new', 'excellent', 'mint'],
            'good': ['good', 'used', 'pre-owned'],
            'fair': ['fair', 'worn'],
        }

        cond1_standard = None
        cond2_standard = None

        for standard, variations in condition_map.items():
            if any(v in cond1 for v in variations):
                cond1_standard = standard
            if any(v in cond2 for v in variations):
                cond2_standard = standard

        return cond1_standard == cond2_standard

    def _calculate_price_statistics(self, prices: List[float]) -> Dict:
        """Calculate statistical measures for prices"""
        prices_array = np.array(prices)

        stats = {
            'mean': float(np.mean(prices_array)),
            'median': float(np.median(prices_array)),
            'std_dev': float(np.std(prices_array)),
            'min': float(np.min(prices_array)),
            'max': float(np.max(prices_array)),
            'q25': float(np.percentile(prices_array, 25)),
            'q75': float(np.percentile(prices_array, 75)),
            'count': len(prices),
        }

        return stats

    def _determine_pricing_strategy(
        self,
        listings: List[Dict],
        platform: str,
        condition: str,
    ) -> Dict:
        """
        Determine optimal pricing strategy based on market analysis

        Args:
            listings: Relevant sold listings
            platform: Target platform
            condition: Product condition

        Returns:
            Dictionary describing pricing strategy
        """
        # Analyze sale velocity
        recent_sales = [
            l for l in listings
            if l.get('sold_date', datetime.min) > datetime.now() - timedelta(days=30)
        ]

        velocity = len(recent_sales) / 30  # Sales per day

        # Analyze competitive factors
        avg_time_to_sell = self._calculate_avg_time_to_sell(listings)

        # Determine strategy
        if velocity > 1.0 and avg_time_to_sell < 7:
            # High demand - can price higher
            strategy = {
                'name': 'competitive_high',
                'description': 'High demand market - price at upper range',
                'price_adjustment': 1.1,  # 10% above median
                'reasoning': f'Fast moving market ({velocity:.1f} sales/day)',
            }
        elif velocity > 0.5 and avg_time_to_sell < 14:
            # Moderate demand - price at median
            strategy = {
                'name': 'competitive_median',
                'description': 'Healthy market - price at median',
                'price_adjustment': 1.0,  # At median
                'reasoning': 'Balanced supply and demand',
            }
        else:
            # Lower demand - price competitively
            strategy = {
                'name': 'competitive_low',
                'description': 'Slower market - price below median for faster sale',
                'price_adjustment': 0.9,  # 10% below median
                'reasoning': f'Slower market ({velocity:.1f} sales/day)',
            }

        # Platform adjustments
        platform_fees = {
            'ebay': 0.129,  # ~13% fees
            'mercari': 0.10,  # 10% fees
            'poshmark': 0.20,  # 20% fees
            'depop': 0.10,  # 10% fees
        }

        fee = platform_fees.get(platform.lower(), 0.10)
        strategy['platform_fee'] = fee
        strategy['recommended_margin'] = 0.3  # 30% margin target

        return strategy

    def _calculate_avg_time_to_sell(self, listings: List[Dict]) -> float:
        """Calculate average time to sell in days"""
        times = []

        for listing in listings:
            listed_date = listing.get('listed_date')
            sold_date = listing.get('sold_date')

            if listed_date and sold_date:
                if isinstance(listed_date, str):
                    listed_date = datetime.fromisoformat(listed_date.replace('Z', '+00:00'))
                if isinstance(sold_date, str):
                    sold_date = datetime.fromisoformat(sold_date.replace('Z', '+00:00'))

                days = (sold_date - listed_date).days
                if 0 < days < 365:  # Sanity check
                    times.append(days)

        return mean(times) if times else 14  # Default to 14 days

    def _calculate_suggested_price(
        self,
        stats: Dict,
        strategy: Dict,
        platform: str,
    ) -> Tuple[float, Dict]:
        """
        Calculate suggested price and range

        Args:
            stats: Price statistics
            strategy: Pricing strategy
            platform: Target platform

        Returns:
            Tuple of (suggested_price, price_range)
        """
        # Base price on median (more robust than mean)
        base_price = stats['median']

        # Apply strategy adjustment
        suggested = base_price * strategy['price_adjustment']

        # Calculate price range (80th to 95th percentile of suggested)
        price_range = {
            'min': round(suggested * 0.85, 2),  # 15% below
            'suggested': round(suggested, 2),
            'max': round(suggested * 1.15, 2),  # 15% above
        }

        # Consider platform fees for seller profit
        fee = strategy['platform_fee']
        price_range['after_fees'] = round(suggested * (1 - fee), 2)

        return round(suggested, 2), price_range

    def _calculate_confidence(
        self,
        listings: List[Dict],
        prices: List[float],
    ) -> float:
        """
        Calculate confidence score for pricing recommendation

        Args:
            listings: Comparable listings
            prices: List of prices

        Returns:
            Confidence score (0-1)
        """
        confidence = 0.0

        # More comparables = higher confidence
        count_score = min(len(listings) / 20, 1.0) * 0.4

        # Lower variance = higher confidence
        if len(prices) > 1:
            cv = np.std(prices) / np.mean(prices)  # Coefficient of variation
            variance_score = max(0, 1 - cv) * 0.3
        else:
            variance_score = 0.0

        # Recent data = higher confidence
        recent_count = sum(
            1 for l in listings
            if l.get('sold_date', datetime.min) > datetime.now() - timedelta(days=30)
        )
        recency_score = min(recent_count / 10, 1.0) * 0.3

        confidence = count_score + variance_score + recency_score

        return round(confidence, 2)

    def _generate_market_insights(self, listings: List[Dict]) -> Dict:
        """Generate insights about the market"""
        prices = [l['price'] for l in listings if 'price' in l]

        insights = {
            'total_comparables': len(listings),
            'price_trend': self._analyze_price_trend(listings),
            'popular_price_range': self._find_popular_price_range(prices),
            'best_selling_features': self._identify_best_features(listings),
        }

        return insights

    def _analyze_price_trend(self, listings: List[Dict]) -> str:
        """Analyze if prices are trending up, down, or stable"""
        # Sort by date
        sorted_listings = sorted(
            [l for l in listings if 'sold_date' in l and 'price' in l],
            key=lambda x: x['sold_date'],
        )

        if len(sorted_listings) < 5:
            return "insufficient_data"

        # Compare recent prices to older prices
        cutoff = len(sorted_listings) // 2
        older_prices = [l['price'] for l in sorted_listings[:cutoff]]
        recent_prices = [l['price'] for l in sorted_listings[cutoff:]]

        older_avg = mean(older_prices)
        recent_avg = mean(recent_prices)

        change = (recent_avg - older_avg) / older_avg

        if change > 0.1:
            return "increasing"
        elif change < -0.1:
            return "decreasing"
        else:
            return "stable"

    def _find_popular_price_range(self, prices: List[float]) -> Dict:
        """Find the most popular price range where items sell"""
        if not prices:
            return {}

        # Create price bins
        min_price = min(prices)
        max_price = max(prices)
        bin_size = (max_price - min_price) / 5

        bins = defaultdict(int)
        for price in prices:
            bin_idx = int((price - min_price) / bin_size) if bin_size > 0 else 0
            bin_idx = min(bin_idx, 4)  # Cap at 4
            bins[bin_idx] += 1

        # Find most popular bin
        popular_bin = max(bins.items(), key=lambda x: x[1])[0]

        popular_range = {
            'min': round(min_price + popular_bin * bin_size, 2),
            'max': round(min_price + (popular_bin + 1) * bin_size, 2),
            'count': bins[popular_bin],
        }

        return popular_range

    def _identify_best_features(self, listings: List[Dict]) -> List[str]:
        """Identify features common in top-selling items"""
        # This would analyze titles, descriptions for common keywords
        # Placeholder for now
        return ["authentic", "new condition", "fast shipping"]

    async def compare_across_platforms(
        self,
        product_name: str,
        platform_listings: Dict[str, List[Dict]],
    ) -> Dict:
        """
        Compare pricing across multiple platforms

        Args:
            product_name: Product name
            platform_listings: Dict mapping platform names to sold listings

        Returns:
            Cross-platform pricing analysis
        """
        comparison = {}

        for platform, listings in platform_listings.items():
            if listings:
                prices = [l['price'] for l in listings if 'price' in l]
                if prices:
                    comparison[platform] = {
                        'avg_price': round(mean(prices), 2),
                        'median_price': round(median(prices), 2),
                        'min_price': round(min(prices), 2),
                        'max_price': round(max(prices), 2),
                        'listing_count': len(listings),
                    }

        # Recommend best platform
        if comparison:
            best_platform = max(
                comparison.items(),
                key=lambda x: x[1]['median_price'],
            )

            comparison['recommendation'] = {
                'platform': best_platform[0],
                'reason': f"Highest median price (${best_platform[1]['median_price']})",
            }

        return comparison
