import os
from pathlib import Path
from typing import Optional
from PIL import Image
import logging

logger = logging.getLogger(__name__)


class BackgroundRemovalService:
    """Service for removing backgrounds from product photos"""

    def __init__(self, output_dir: str = "processed_photos"):
        """
        Initialize the background removal service

        Args:
            output_dir: Directory to save processed photos
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._rembg = None

    def _get_rembg(self):
        """Lazy load rembg to avoid import errors if not installed"""
        if self._rembg is None:
            try:
                from rembg import remove
                self._rembg = remove
            except ImportError:
                raise ImportError(
                    "rembg is required for background removal. "
                    "Install it with: pip install rembg"
                )
        return self._rembg

    async def remove_background(
        self,
        input_path: str,
        output_filename: Optional[str] = None,
        add_white_background: bool = False,
    ) -> str:
        """
        Remove background from a product photo

        Args:
            input_path: Path to the input image
            output_filename: Optional custom output filename
            add_white_background: If True, add white background instead of transparent

        Returns:
            Path to the processed image
        """
        try:
            remove = self._get_rembg()

            # Load input image
            input_image = Image.open(input_path)

            # Remove background
            logger.info(f"Removing background from {input_path}")
            output_image = remove(input_image)

            # Add white background if requested
            if add_white_background:
                # Create white background
                white_bg = Image.new("RGB", output_image.size, (255, 255, 255))
                # Paste image with transparency
                white_bg.paste(output_image, mask=output_image.split()[3] if output_image.mode == 'RGBA' else None)
                output_image = white_bg

            # Generate output filename
            if output_filename is None:
                input_filename = Path(input_path).stem
                ext = "png" if not add_white_background else "jpg"
                output_filename = f"{input_filename}_nobg.{ext}"

            output_path = self.output_dir / output_filename
            output_image.save(output_path)

            logger.info(f"Background removed successfully: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error removing background from {input_path}: {e}")
            raise

    async def batch_remove_backgrounds(
        self,
        input_paths: list[str],
        add_white_background: bool = False,
    ) -> list[str]:
        """
        Remove backgrounds from multiple photos

        Args:
            input_paths: List of input image paths
            add_white_background: If True, add white background instead of transparent

        Returns:
            List of paths to processed images
        """
        output_paths = []
        for input_path in input_paths:
            try:
                output_path = await self.remove_background(
                    input_path,
                    add_white_background=add_white_background,
                )
                output_paths.append(output_path)
            except Exception as e:
                logger.error(f"Failed to process {input_path}: {e}")
                output_paths.append(None)

        return output_paths

    def clean_background_aggressive(
        self,
        input_path: str,
        output_filename: Optional[str] = None,
    ) -> str:
        """
        More aggressive background removal for difficult images

        Args:
            input_path: Path to the input image
            output_filename: Optional custom output filename

        Returns:
            Path to the processed image
        """
        try:
            from rembg import remove, new_session

            # Use u2net model for more aggressive removal
            session = new_session("u2net")

            input_image = Image.open(input_path)
            output_image = remove(input_image, session=session)

            if output_filename is None:
                input_filename = Path(input_path).stem
                output_filename = f"{input_filename}_nobg_aggressive.png"

            output_path = self.output_dir / output_filename
            output_image.save(output_path)

            logger.info(f"Aggressive background removal completed: {output_path}")
            return str(output_path)

        except Exception as e:
            logger.error(f"Error in aggressive background removal: {e}")
            raise
