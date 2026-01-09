from .base_platform import BasePlatform, PlatformConfig
from .ebay import EBayPlatform
from .mercari import MercariPlatform
from .poshmark import PoshmarkPlatform
from .depop import DepopPlatform

__all__ = [
    'BasePlatform',
    'PlatformConfig',
    'EBayPlatform',
    'MercariPlatform',
    'PoshmarkPlatform',
    'DepopPlatform',
]


def get_platform(platform_name: str, config: PlatformConfig):
    """Factory function to get platform instance"""
    platforms = {
        'ebay': EBayPlatform,
        'mercari': MercariPlatform,
        'poshmark': PoshmarkPlatform,
        'depop': DepopPlatform,
    }

    platform_class = platforms.get(platform_name.lower())
    if not platform_class:
        raise ValueError(f"Unknown platform: {platform_name}")

    return platform_class(config)
